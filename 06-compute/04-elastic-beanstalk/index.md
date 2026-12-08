---
title: AWS Elastic Beanstalk（托管 PaaS 应用部署）
weight: 40
---

## 基础概念与核心机制

- **官方资源**：[Elastic Beanstalk 主页](https://aws.amazon.com/elasticbeanstalk/) | [开发者指南](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/Welcome.html) | [常见问答 (FAQ)](https://aws.amazon.com/elasticbeanstalk/faqs/) | [定价说明](https://aws.amazon.com/elasticbeanstalk/pricing/)

**AWS Elastic Beanstalk (EB)** 是一种托管式 PaaS（Platform as a Service）服务，面向希望快速上线并扩展 Web 应用与后台 Worker 的开发团队。开发者只需上传应用代码包（ZIP/WAR/Docker 配置），Elastic Beanstalk 即可自动完成底层资源编排、部署发布、负载均衡（ALB/NLB）、Auto Scaling 伸缩、健康监控与日志收集。

- **底层透明可控**：与完全黑盒的 PaaS 不同，EB 通过 CloudFormation 在用户的 AWS 账号中创建真实的 EC2、ASG、ALB、S3 与安全组资源，用户保留对底层基础设施的完全访问与审计权限。
- **计费模型**：Elastic Beanstalk 本身**免费**，用户只需按标准费率支付其自动创建的底层 AWS 资源（EC2、EBS、ALB、S3、RDS 等）费用。
- **平台代际演进（Amazon Linux 2023）**：EB 预置了 Python、Node.js、Java、Go、.NET、Ruby、PHP、Docker 等主流运行时平台。当前所有新环境应优先选择基于 **Amazon Linux 2023 (AL2023)** 的平台分支（Amazon Linux 2 平台已进入维护后期，官方计划于 2026 年 6 月终止标准支持），以获得最新的系统内核、安全更新与原生 systemd/nginx 集成。

### 核心部署策略对比

{{< table title="Elastic Beanstalk 主流部署策略对比" >}}
| 部署策略 | 停机时间 | 额外实例成本 | 回滚速度与安全性 | 适用阶段 |
| --- | --- | --- | --- | --- |
| **All at once（一次性全量）** | 有短暂中断 | 无 | 需重新部署旧版本 | 开发测试环境快速迭代 |
| **Rolling（滚动更新）** | 无停机（短时容量下降） | 无 | 失败时需再次滚动回退 | 对瞬时容量轻微下降不敏感的普通服务 |
| **Rolling with additional batch（附加批次滚动）** | 无停机（容量不降） | 临时增加 1 批实例 | 失败时需回退已更新批次 | 生产环境标准发布 |
| **Immutable（不可变部署）** | 无停机（容量不降） | 临时翻倍实例 | **极快回滚**（新 ASG 失败直接销毁，旧实例零污染） | 高可靠生产环境首选 |
| **Traffic splitting（金丝雀分流）** | 无停机 | 临时双倍实例 | 按比例灰度引流（如 10% 观察 15 分钟），异常自动回切 | 核心业务渐进式发布 |
| **Blue/Green（蓝绿 CNAME 切换）** | 极短 DNS 切换 | 完整独立双环境 | 秒级反向切回旧环境 URL，适合大版本平台升级（如 AL2 升 AL2023） | 重大架构或运行时升级 |
{{< /table >}}

## 选型替代与锁定风险

Elastic Beanstalk 在早年（2011–2018）是 AWS 上最便捷的 Web 托管入口，但随着容器化与现代 PaaS 的演进，当前在 AWS 内部及外部均存在更清晰的替代选型：

- **AWS 内部现代替代方案（诚实选型建议）**：
  - **AWS App Runner**：如果业务已容器化（或使用标准语言构建），仅需托管 HTTPS API/Web 服务与按并发自动扩缩，**App Runner** 在冷启维护、零 EC2/OS 补丁管理与运维心智上远优于 Elastic Beanstalk，且免去了 EB 复杂的 `.platform`/`.ebextensions` 排错。
  - **Amazon ECS on AWS Fargate**：面向中大型微服务架构、需要精细 VPC 路由、多容器 Sidecar、Service Connect 与基础设施即代码（Terraform/CDK）统一治理的团队，ECS + Fargate（或配合 AWS Copilot CLI）是当前 AWS 生产级主力方案，可维护性与社区生态远超 EB。
  - **AWS Amplify Hosting**：纯前端 SPA、Next.js/Nuxt 等全栈 SSR 应用首选。
- **跨云与外部替代**：Heroku、Render、Fly.io、Google App Engine / Cloud Run、Azure App Service。
- **锁定评估**：应用代码本身几乎无锁定，但深度依赖 `.ebextensions`、`.platform` 钩子脚本以及 EB 专属环境变量管理后，迁移至 ECS/Kubernetes 时仍需重写部署配置与反向代理规则。对于尚未容器化、希望用极低学习成本管理传统单体 Web 应用（如遗留 Java WAR、.NET IIS 或 PHP）的小团队，EB 仍具实用价值；全新容器化项目则建议直接起步于 App Runner 或 ECS Fargate。

## 实战技巧与最佳实践

1. **区分 `.platform` 钩子与 `.ebextensions`**：
   - 在 Amazon Linux 2 / **Amazon Linux 2023** 平台上，系统层定制（自定义 Nginx 反向代理配置、环境变量注入、`prebuild`/`predeploy`/`postdeploy` 生命周期脚本）应优先放入代码包根目录下的 **`.platform/`** 目录（例如 `.platform/nginx/conf.d/` 和 `.platform/hooks/postdeploy/`），遵循官方标准目录结构，排错更清晰（[扩展 Linux 平台文档](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/platforms-linux-extend.html)）。
   - **`.ebextensions/*.config`**（YAML 格式，[ebextensions 文档](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/ebextensions.html)）仍用于声明 CloudFormation 附加资源（如 SQS、CloudWatch 告警）与 EB Option Settings，但应避免在其中混写大量脆弱的 `container_commands` 去硬改系统文件。
2. **开发环境加速部署**：在开发或上线前的联调阶段，可将部署策略临时设为 `All at once` 并简化健康检查，大幅缩短单次部署等待时间；生产环境则必须切回 `Immutable`、`Rolling with additional batch` 或 `Blue/Green`。
3. **复用环境配置模板**：使用 EB CLI 命令 `eb config save --cfg myEBConfig` 将当前已验证的环境配置保存至 S3，供其他环境或项目一键复用。
4. **开启托管平台更新（Managed Platform Updates）**：EB 默认**不开启**自动平台补丁更新。生产环境建议开启 [Managed Platform Updates](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/environment-platform-update-managed.html)，并指定低峰维护窗口与 Immutable 更新方式，确保操作系统安全补丁与小版本运行时自动保持最新。
5. **主动配置 CloudWatch 告警与独立数据库**：
   - EB 默认**不创建任何 CloudWatch 告警**，必须通过 `.ebextensions` 或外部 Terraform/CDK 为 `5XX` 错误率、ALB 延迟、健康主机数与磁盘使用率补充告警。
   - 切勿使用 EB 控制台内嵌的“绑定 RDS 数据库”功能管理生产数据库，因为删除 EB 环境时会连带销毁绑定的 RDS 实例；生产数据库应独立创建并通过安全组与环境变量连接。

## 常见坑点、配额与计费限制

{{< callout warning "严禁手工 SSH 修改实例上的 Nginx/Apache 配置" >}}
EB 实例上的 Web 服务器配置（Nginx/Apache）由平台自动化脚本管理，任何通过 SSH 手工修改的配置文件都会在**下一次应用部署或实例替换时被无情覆盖**。自定义反向代理参数（如超时、压缩、上传体积上限）必须通过 `.platform/nginx/conf.d/`（AL2023/AL2）或 `.ebextensions` 声明式注入。
{{< /callout >}}

- **默认文件上传大小上限过小**：绝大多数 EB 默认 Nginx 代理配置将客户端请求体限制在较小的阈值（早期默认 10 MB 或 Nginx 默认 `1m`），大文件上传会直接返回 `413 Request Entity Too Large`（参考 [调整 EB Nginx client_max_body_size 实践](https://stackoverflow.com/questions/18908426/increasing-client-max-body-size-in-nginx-conf-on-aws-elastic-beanstalk)）。必须通过 `.platform/nginx/conf.d/proxy.conf` 显式调大 `client_max_body_size`，或更优地改用 S3 预签名 URL 直传绕开应用服务器。
- **`Name` 标签创建后不可修改**：EB 环境创建完成后，无法直接修改其环境名称及自动生成的 `Name` 标签，命名需在初始化时规范规划。
- **实例被隔离（Quarantined）后仍会继续接收部署**：当某台实例多次出现部署异常时，EB 健康守护进程可能将其标记为隔离状态，但后续发布时 EB **仍会尝试向该实例下发部署**，从而反复拖慢甚至阻断发布流程。彻底解决需修复底层故障或直接终止该异常 EC2 实例让 ASG 重建。
- **`.elasticbeanstalk/saved_configs/` 与线上环境不同步**：本地修改 `.elasticbeanstalk/saved_configs/` 中的配置文件**不会自动同步**至线上 EB 环境，必须显式执行拉取（`eb config get`）与上传应用（`eb config put` / `eb deploy`）才能生效。
- **底层 CloudFormation 状态漂移风险**：若运维人员绕过 EB 控制台直接手工篡改 EB 托管的底层安全组、ALB 监听器或 ASG 参数，极易在下次 EB 平台更新时引发 CloudFormation 变更冲突甚至环境卡死在 `Updating` 状态。

## 应用示例：典型场景与落地配置

### 适用业务场景

在基于 **Amazon Linux 2023** 的 Elastic Beanstalk 生产环境中部署 Python/Node.js Web 应用，需要突破默认请求体上传限制（调高至 50 MB）、自定义上游超时时间，并在每次发布完成后自动执行数据库迁移脚本或预热探针，同时采用 `Immutable` 零停机发布。

### 最小可运行 `.platform` 与 `.ebextensions` 配置示例

在应用代码包根目录下放置以下文件：

```nginx
# .platform/nginx/conf.d/custom-proxy.conf
client_max_body_size 50M;
proxy_read_timeout 120s;
proxy_send_timeout 120s;
```

```bash
# .platform/hooks/postdeploy/01_verify_health.sh
# 注意：打包前需 chmod +x .platform/hooks/postdeploy/01_verify_health.sh
#!/usr/bin/env bash
set -euo pipefail
echo "[postdeploy] Verifying local application health endpoint..."
curl --fail --silent --retry 5 --retry-delay 2 http://127.0.0.1:8000/health > /dev/null
echo "[postdeploy] Health check passed."
```

```yaml
# .ebextensions/01-deployment-and-updates.config
option_settings:
  aws:elasticbeanstalk:command:
    DeploymentPolicy: Immutable
    Timeout: 600
  aws:elasticbeanstalk:managedactions:
    ManagedActionsEnabled: true
    PreferredStartTime: Sun:04:00
  aws:elasticbeanstalk:managedactions:platformupdate:
    UpdateLevel: minor
    InstanceRefreshEnabled: true
  aws:autoscaling:launchconfiguration:
    DisableIMDSv1: true
```

保存并发布更新（使用 EB CLI）：

```bash
# 保存当前环境配置以便多环境复用
eb config save --cfg prod-al2023-template

# 触发不可变零停机部署
eb deploy prod-web-env
```
