---
title: AWS OpsWorks（已退役 · 迁移至 Systems Manager）
weight: 30
---

## 基础概念与核心机制

- **官方文档**：[AWS Systems Manager 文档（推荐替代）](https://docs.aws.amazon.com/systems-manager/latest/userguide/what-is-systems-manager.html) ∙ [SSM State Manager 指南](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-state.html) ∙ [SSM Automation 指南](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-automation.html) ∙ [AWS OpsWorks 迁移博客指南](https://aws.amazon.com/blogs/mt/migrating-from-aws-opsworks-stacks-to-aws-systems-manager/)

{{< callout warning "服务全面退役公告（2024 年 3 月至 5 月 End of Life）" >}}
**AWS OpsWorks 旗下全部三项子服务均已正式终止生命周期（EOL）并永久关闭**，其控制台、API、CLI 命令与 CloudFormation 资源类型已全面停用：

- **AWS OpsWorks for Puppet Enterprise**：已于 **2024 年 3 月 31 日** 终止服务。
- **AWS OpsWorks for Chef Automate**：已于 **2024 年 5 月 5 日** 终止服务。
- **AWS OpsWorks Stacks**：已于 **2024 年 5 月 26 日** 终止服务。

新项目**绝对不要**围绕 OpsWorks 设计架构；仍在维护历史遗留系统的团队，应全面迁移至 **AWS Systems Manager（SSM）** 搭配 **AWS CloudFormation + EC2 Auto Scaling**，或借机推进容器化（ECS / EKS）与不可变镜像（EC2 Image Builder / Packer）改造。本节保留 OpsWorks 的核心架构脉络与经典配置管理经验，并给出完整的现代 Systems Manager 迁移落地路径。
{{< /callout >}}

### 历史架构回顾：三项子服务的定位差异

在容器编排与无服务器尚未普及的年代，**AWS OpsWorks** 是基于开源配置管理工具 **[Chef](https://www.chef.io/)** 与 **[Puppet](https://www.puppet.com/)** 构建的托管配置管理服务，历史上细分为三个独立子服务：

1. **AWS OpsWorks Stacks**：面向应用架构的托管编排服务，允许将应用拆分为多个 Layer（如应用层、负载均衡层、数据库层），既能编排底层 EC2 实例的启停与伸缩，又能利用 Chef Cookbooks 在实例生命周期事件（Setup、Configure、Deploy、Undeploy、Shutdown）触发时自动完成环境配置与应用发布，也可通过 `Execute Cookbooks` 手动执行。
2. **AWS OpsWorks for Chef Automate**：在用户账号内启动一台专属托管的 Chef Automate Server，由 AWS 负责底层服务器的自动打补丁、备份、操作系统更新与 Chef 小版本升级；用户通过 `opsworks-cm:AssociateNode` API 关联节点、上传 Cookbook 代码，并通过 `chef-client` Cookbook 周期性收敛主机配置。
3. **AWS OpsWorks for Puppet Enterprise**：在用户账号内托管专属 Puppet Master 服务器，同样由 AWS 自动处理补丁与备份维护，关联节点上的 Puppet Agent 默认每隔 **30 分钟**自动拉取并应用 Manifest 配置。

与 OpsWorks Stacks 不同，**Chef Automate** 与 **Puppet Enterprise** 两个子服务严格专注于**配置管理本身**，不会主动替你编排除主控服务器之外的其他 AWS 基础设施。三项服务历史上均同时支持管理 Amazon EC2 实例与本地机房（On-premises）服务器，但接入方式不同：OpsWorks Stacks 需在目标主机注册并安装 OpsWorks Agent；而 Chef Automate / Puppet Enterprise 则通过 `opsworks-cm:AssociateNode` API 或 Chef/Puppet 厂商标准引导流程注册节点。

### 现代继承者：AWS Systems Manager（SSM）核心映射

AWS 官方明确推荐将原有 OpsWorks 能力拆解并迁移至更轻量化、按需计费的原生服务组合：

{{< table title="AWS OpsWorks 能力向现代原生 AWS 服务迁移对照表" >}}
| 原 OpsWorks 能力 | 现代 AWS 原生替代方案 | 核心优势 |
|---|---|---|
| Stack 与 Layer 基础设施定义 | **AWS CloudFormation / AWS CDK** | 完整支持全部 AWS 资源、Change Set 预览与漂移检测 |
| 实例规格、AMI 与 EBS 挂载配置 | **Amazon EC2 Launch Templates** | 标准化版本管理，原生对接 ASG 与 Spot 混合部署 |
| 负载驱动 / 定时弹性扩缩容 | **Amazon EC2 Auto Scaling Groups（ASG）** | 跨多 AZ 健康检查、预测式伸缩、生命周期钩子 |
| Chef Recipes / Puppet Manifests 周期收敛 | **SSM State Manager** + `AWS-ApplyAnsiblePlaybooks` / `AWS-ApplyChefRecipes` | 零主控服务器费用，免开 SSH，原生 IAM 鉴权 |
| 自定义 Stack JSON 属性与机密参数 | **SSM Parameter Store** / **Secrets Manager** | 细粒度 IAM 权限隔离、KMS 加密与版本审计 |
| 生命周期脚本与运维编排 | **SSM Automation Runbooks** + **EventBridge** | 声明式步骤审批、跨账号多区域安全分批执行 |
| Chef 运行日志采集 | **Amazon CloudWatch Logs** / **Amazon S3** | 统一日志检索、按需设定保留期 |
{{< /table >}}

## 选型替代与锁定风险

- **传统配置管理工具生态**：在配置管理领域，主流开源/商业竞争方案包括 **[Ansible](https://www.ansible.com/)**（无客户端代理、基于 YAML Playbook，现已成为运维自动化中最流行的轻量工具）、**[Chef](https://www.chef.io/)** 与 **[Puppet](https://www.puppet.com/)**。历史上也有大量团队选择在 EC2 上自建开源 Chef Server 以规避托管服务限制。
- **架构范式转移：从“可变主机配置管理”转向“不可变基础设施”**：OpsWorks 走向退役的根本行业原因，在于现代云原生架构已大幅减少对“长期存活的 EC2 主机反复在线打补丁、跑 Chef/Puppet 收敛脚本”的依赖。更稳健且低锁定的现代替代路径包括：
  1. **容器化交付**：直接将应用及全部运行依赖打包为 OCI Docker 镜像，运行在 **Amazon ECS / Fargate** 或 **Amazon EKS** 上，彻底消灭主机级配置漂移。
  2. **不可变镜像（Immutable AMI）**：通过 **HashiCorp Packer** 或 **EC2 Image Builder** 在 CI/CD 流水线中预烘烤包含全部系统依赖与安全基线的黄金 AMI，发布新版本时由 Auto Scaling Group 滚动替换实例，而非在老实例上原位变更。
  3. **轻量化无代理主机治理**：对于确实必须长期运行的有状态 EC2 或混合云物理机，使用 **AWS Systems Manager（SSM Agent）** 配合 **Ansible Playbooks** 完成最小化配置管理。

## 实战技巧与最佳实践

- **遗留系统的两条标准迁移策略**：
  1. **蓝绿重建迁移（推荐）**：不要把陈旧的服务器状态原封不动搬走。梳理原有 OpsWorks Stack 的配置与依赖，用 CloudFormation / Terraform + EC2 Auto Scaling Group + SSM State Manager 重新构建一套干净的新环境，通过 ALB / Route 53 权重切流平滑过渡。
  2. **存量实例解绑（Detach）与纳管过渡**：在退役过渡期内，AWS 曾提供将现有 EC2 实例从 OpsWorks Stack 解绑（Detach）的机制，使运行中的 EC2 实例保持在线并交由原生 EC2 与 AWS Systems Manager 接管。若你接手了仍在运行旧 Chef 脚本的存量 EC2，可先通过 SSM 托管文档 `AWS-ApplyChefRecipes`（或改写为 `AWS-ApplyAnsiblePlaybooks`）平稳承接配置收敛，再逐步容器化重构。
- **善用 SSM Session Manager 彻底关闭 SSH 22 端口**：迁移至 AWS Systems Manager 后，无需再像旧时代那样维护堡垒机或为每台 EC2 分配公网 IP 与 SSH 密钥；通过 IAM 权限控制即可直接使用 `aws ssm start-session` 进入交互式终端，且全部操作记录可自动审计归档至 CloudWatch Logs 与 S3。
- **保留历史 Chef/Puppet 学习参考**：在重构遗留 Chef Cookbooks 或 Puppet Manifests 时，理解其原始幂等语义与依赖解析机制（如早期 Chef 11.10+ 依赖管理工具 Berkshelf，在 Chef 12.x 栈中需管理员自行安装）有助于准确翻译为 Ansible Playbook 或 Dockerfile；相关语法与概念仍可查阅 [Chef 官方文档与学习路径](https://docs.chef.io/) 与 [Puppet 官方文档](https://www.puppet.com/docs)。

## 常见坑点、配额与计费限制

{{< callout caution "切勿试图依赖第三方托管黑盒替代代码所有权" >}}
OpsWorks 历史上的一项典型运维痛点在现代 SSM 迁移中同样适用：**虽然平台提供了托管执行框架，但自定义的 Chef Recipes、Puppet Modules 或 Ansible Playbooks 业务代码本身不在 AWS Support 技术支持范围内**。团队必须确保对配置脚本拥有完全的源码掌控与本地测试能力，避免写出无人敢动的“祖传配置脚本”。
{{< /callout >}}

- **历史版本碎片化与区域覆盖盲区（经验教训）**：回顾 OpsWorks 的演进历程，其失败很大程度源于沉重的定制维护包袱。例如早期 OpsWorks Stacks 长期停留在老旧的 Chef 版本（如 `0.9.15.5`、`11.4.4`、`11.10.4`、`12`），Chef Automate 依赖固定 Chef Server 版本（如 `12.11.1`），且区域覆盖长期残缺（OpsWorks Stacks 曾长期缺席蒙特利尔、GovCloud 与北京区域；Chef Automate / Puppet Enterprise 更一度缺席蒙特利尔、圣保罗、GovCloud、伦敦、巴黎、首尔与孟买等大量区域）。这也提醒架构师在选型任何重型第三方托管封装服务时，务必审视其版本迭代速度与全球区域覆盖度。
- **迁移至 SSM 的前提条件与计费边界**：
  - **IAM 权限与网络连通性**：目标 EC2 实例必须安装最新版 **SSM Agent**（Amazon Linux 2023 与 Ubuntu 官方 AMI 默认预装），附加包含 `AmazonSSMManagedInstanceCore` 策略的 Instance Profile，并且具备出向 HTTPS（443）连通性（私有无公网子网需配置 `ssm`、`ssmmessages`、`ec2messages` 三个 VPC Interface Endpoint，避免走 NAT Gateway 产生额外流量费）。
  - **SSM 计费陷阱**：标准层（Standard Instances）的 SSM State Manager、Run Command 与 Session Manager 均免费使用；但若管理超过 1,000 台混合云/本地服务器开启 **Advanced Instances** 层级，或大量使用 **SSM Parameter Store Advanced Parameters**（单个参数超 4 KB 或启用策略），以及高频调用 **SSM Automation** 超出每月免费步数额度，均会产生相应计费。

## 应用示例：典型场景与落地配置

**适用业务场景**：将原有依赖 OpsWorks Stacks Chef Cookbook 定期配置 Nginx、应用配置文件与系统安全基线的 EC2 集群，平滑迁移至 **AWS Systems Manager（SSM）State Manager + SSM Parameter Store**。每当 Auto Scaling Group 扩容出带有标签 `Role=web-prod` 的新 EC2 实例时，SSM State Manager 自动执行托管在 S3/Git 中的 Ansible Playbook（或过渡期直接复用原 Chef Recipes），并每 30 分钟巡检一次防止配置漂移。

### 将原 OpsWorks 自定义 JSON 属性迁移至 SSM Parameter Store

```bash
# 安全存储非敏感配置与 KMS 加密敏感参数
aws ssm put-parameter \
  --name "/prod/web/nginx-worker-connections" \
  --type String \
  --value "4096" \
  --overwrite

aws ssm put-parameter \
  --name "/prod/web/db-password" \
  --type SecureString \
  --value "ReplaceWithSecretsManagerOrKmsValue" \
  --overwrite
```

### 使用 AWS CLI 创建 SSM State Manager Association 自动收敛节点配置

以下命令替代了原 OpsWorks Layer 的 Configure/Deploy 生命周期与定时收敛机制，按 `Role=web-prod` 标签自动作用于所有存量及 ASG 新扩容实例，且支持灰度控制（`MaxConcurrency` / `MaxErrors`）：

```bash
# 方案 A（推荐现代路径）：使用 State Manager 定期应用 S3 中的 Ansible Playbook
aws ssm create-association \
  --name "AWS-ApplyAnsiblePlaybooks" \
  --association-name "web-prod-baseline-convergence" \
  --targets '[{"Key":"tag:Role","Values":["web-prod"]}]' \
  --schedule-expression "rate(30 minutes)" \
  --max-concurrency "25%" \
  --max-errors "1" \
  --parameters '{
    "SourceType": ["S3"],
    "SourceInfo": ["{\"path\":\"https://s3.us-east-1.amazonaws.com/corp-ops-artifacts/ansible/web-baseline.zip\"}"],
    "InstallDependencies": ["True"],
    "PlaybookFile": ["site.yml"],
    "ExtraVariables": ["SSM=True env=prod"]
  }' \
  --output-location '{
    "S3Location": {
      "OutputS3BucketName": "corp-ops-logs",
      "OutputS3KeyPrefix": "ssm-state-manager/web-prod/"
    }
  }'

# 方案 B（遗留 Cookbook 过渡路径）：若尚未改写 Chef 脚本，可先使用 AWS-ApplyChefRecipes 平滑过渡
aws ssm send-command \
  --document-name "AWS-ApplyChefRecipes" \
  --targets '[{"Key":"tag:Role","Values":["web-prod"]}]' \
  --parameters '{
    "SourceType": ["S3"],
    "SourceInfo": ["{\"path\":\"https://s3.us-east-1.amazonaws.com/corp-ops-artifacts/chef/legacy-cookbooks.tar.gz\"}"],
    "RunList": ["recipe[webapp::configure]"],
    "ChefClientVersion": ["18"]
  }'
```
