---
title: Amazon Machine Images（AMI 镜像）
weight: 20
---

## 基础概念与核心机制

- **官方资源**：[AMI 官方用户指南](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/AMIs.html) | [EC2 Image Builder 文档](https://docs.aws.amazon.com/imagebuilder/latest/userguide/what-is-image-builder.html) | [AWS Marketplace](https://aws.amazon.com/marketplace)

**Amazon Machine Image (AMI)** 是用于启动预配置 EC2 实例的不可变镜像模板，包含根卷快照（操作系统、应用程序与依赖库）、启动权限（Launch Permissions）以及块设备映射（Block Device Mapping）。AMI 分为私有镜像（由用户自行构建）、公共/社区免费镜像（如 [Ubuntu AMI Finder](https://cloud-images.ubuntu.com/locator/ec2/) 与 [Amazon Linux 官方镜像](https://aws.amazon.com/linux/)）以及按小时或年费授权的 AWS Marketplace 商业镜像。

### 镜像维度的核心属性

构建或选用 AMI 时，必须保证以下四个维度与目标 EC2 实例完全匹配：

1. **根设备存储类型**：EBS-backed（基于 EBS 快照）或 Instance Store-backed（基于 S3 镜像包）。[EBS-backed AMI](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ComponentsAMIs.html#storage-for-the-root-device) 无需在启动时从 S3 完整拉取镜像，采用按需延迟加载（Lazy Loading），启动速度快且支持实例 Stop/Start 保留状态，是现代架构的绝对主流。
2. **虚拟化类型**：**HVM（Hardware Virtual Machine）** 或历史遗留的 PV（Paravirtual，[虚拟化类型说明](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/virtualization_types.html)）。所有现代实例必须使用 HVM。
3. **CPU 架构**：`x86_64`（amd64）或 `arm64`（AWS Graviton）。32 位（`i386`）仅极少数古早机型支持，新项目不应选用。
4. **区域归属**：**AMI 属于区域级（Regional）资源**，每个区域的 AMI ID 均不相同。跨区域部署需在目标区域查询对应基础 AMI，或使用 [AMI Copy](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/CopyingAMIs.html)（最早于 [2013 年发布](https://aws.amazon.com/about-aws/whats-new/2013/03/12/announcing-ami-copy-for-amazon-ec2/)）将自建镜像复制至其他区域。

## 选型替代与锁定风险

AMI 是 AWS 特有的虚拟机镜像格式，其底层关联 EBS 快照与 EC2 元数据，无法直接原样导入其他公有云。

- **降低锁定的构建工具选型**：
  - **HashiCorp Packer**：多云通用的基础设施镜像构建工具（[Packer 官网](https://developer.hashicorp.com/packer)），同一套 HCL 模板与 Ansible/Shell Provisioner 可并行产出 AWS AMI、GCP Image、Azure Managed Image 与本地 Vagrant/Docker 镜像，适合多云战略团队。
  - **AWS EC2 Image Builder**：AWS 全托管镜像构建流水线（免费，仅收构建机与存储费），原生集成定时触发、CIS 安全基线加固、自动化测试组件、多区域分发以及跨账号共享，适合深度扎根 AWS、希望减少自建 CI  runner 维护成本的团队。
- **容器镜像替代方案**：对于无状态微服务，采用 OCI/Docker 容器镜像（配合 ECS/EKS）可进一步将应用打包与底层操作系统解耦，节点只需维护极简通用宿主 AMI（如 Bottlerocket 或 EKS Optimized AMI）。

## 实战技巧与最佳实践

### Golden AMI 烘焙深度与启动时引导的权衡

构建自有 AMI 时，核心工程权衡在于决定将多少安装与配置工作“烘焙（Bake）”进镜像，还是推迟到实例启动（Bootstrap via User Data / Ansible / Chef）阶段（参考 Netflix 经典的 [Aminator 镜像烘焙架构思路](https://netflixtechblog.com/ami-creation-with-aminator-98d627ca37b0)）：

{{< table title="AMI 烘焙策略三分法对比" >}}
| 烘焙策略 | 镜像内容 | 优势 | 代价与风险 |
| --- | --- | --- | --- |
| **轻烘焙（Thin AMI）** | 仅含基础 OS 与配置管理代理，启动时拉取并安装软件 | 镜像种类少、无需频繁重建 AMI、构建流水线维护成本低 | 扩容启动耗时长（常达 5–15 分钟）；扩容瞬间若外部软件源或依赖包故障，直接导致扩容失败 |
| **混合烘焙（Hybrid AMI）** | 预装系统补丁、运行时、公共组件与监控代理，启动时仅注入环境配置与密钥 | 兼顾启动速度（1–2 分钟）与环境灵活性，降低启动期网络依赖失败率 | 需维护稳定的基础 AMI 定期重建流水线 |
| **全烘焙（Golden / Immutable AMI）** | 预装全部应用代码与静态依赖，仅通过环境变量或 SSM 区分环境 | 扩容速度最快、运行态确定性最高、极低启动失败概率 | 应用每次发版均需触发 AMI 构建，对流水线自动化与镜像清理机制要求高 |
{{< /table >}}

- **快速弹性伸缩优先重烘焙**：对流量突发敏感的 Auto Scaling 服务应优先采用 **EBS-backed + 重烘焙 Golden AMI**，缩短新节点就绪时间，从而降低日常预留冗余容量成本。
- **多层镜像流水线**：中大型团队通常采用两级构建架构：底层由平台安全团队按周/按 CVE 定期构建少量通用的 **Base Golden AMI**（含内核补丁、SSM Agent、CloudWatch Agent、安全基线）；上层由各业务线在 Base AMI 之上快速增量构建各自的 **Service AMI**。

### 自动化创建、标签治理与生命周期管理

- **杜绝手工打快照**：虽然可以通过对运行中实例[手动创建 EBS 快照生成 AMI](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/creating-an-ami-ebs.html)，但生产环境必须通过 **EC2 Image Builder** 或 **Packer** 声明式自动化构建，保证每次产出可追溯、可复现。
- **版本化标签体系**：务必使用 [EC2 标签](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Using_Tags.html) 标注 `Service`、`GitCommit`、`BuildDate`、`OSVersion` 与 `Status=golden|deprecated`，并将最新通过验证的 AMI ID 写入 SSM Parameter Store 供 Launch Template 引用。
- **AMI 弃用（Deprecation）与回收站（Recycle Bin）**：对旧版本镜像配置 `enable-image-deprecation` 设置自动过期时间，阻止新部署误选含漏洞的旧镜像；同时在 **AWS Recycle Bin** 为关键生产 AMI 配置保留规则，防止清理脚本误注销后无法回滚。

### RHEL 企业订阅复用（Red Hat Cloud Access）

若企业本地已采购 Red Hat Enterprise Linux (RHEL) 订阅，可通过 [Red Hat Cloud Access 计划](https://www.redhat.com/en/technologies/cloud-computing/cloud-access) 将部分现有许可迁移至 AWS，避免按小时重复支付 AWS 按需 RHEL 许可费。加入计划后，既可使用自建 RHEL AMI，也可直接使用 Red Hat 推送至账号私有的官方 [Red Hat Gold Images](https://access.redhat.com/articles/2962171)。

## 常见坑点、配额与计费限制

{{< callout warning "注销 AMI 不等于删除底层 EBS 快照（隐性存储账单）" >}}
AMI 本身不收费，但背后的 EBS 快照按增量存储容量持续计费（约 \$0.05/GB-月）。历史上执行 `deregister-image` 仅注销镜像元数据，**不会自动删除关联的 EBS 快照**，长期积累数百个废弃 CI 镜像快照会造成严重的存储浪费。当前 AWS CLI 已支持 `aws ec2 deregister-image --image-id ami-xxx --delete-associated-snapshots` 一步清理，或在 EC2 Image Builder 生命周期策略中配置自动过期删除。
{{< /callout >}}

- **Amazon Linux 软件包版本锁定机制演进**：
  - 在早期 Amazon Linux 1/2 中，默认配置指向官方软件仓库的最新滚动版本（[Amazon Linux 仓库锁定 FAQ](https://aws.amazon.com/amazon-linux-ami/faqs/#lock)），运行期执行更新可能意外拉入破坏性变更；通常需启用 `lock on launch` 锁定大版本仓库，或在 AMI 烘焙阶段完成所有更新以提前暴露不兼容问题。
  - 最新的 **Amazon Linux 2023 (AL2023)** 已彻底改为**确定性版本化仓库（Deterministic Updates via Versioned Repositories）**，默认锁定到镜像构建时的特定 `releasever` 快照，除非显式执行 `dnf upgrade --releasever=<new-version>`，否则不会发生意外包版本漂移。
- **Cloud-Init 默认配置覆盖手工修改**：许多团队通过 Packer 或 Ansible 定制 AMI 内的系统配置（如 `/etc/ssh/sshd_config`、主机名、镜像源或网络脚本），但在基于新 AMI 启动实例后发现修改全部失效。原因在于 `cloud-init` 在实例首次启动阶段会读取 `/etc/cloud/cloud.cfg` 及 `/etc/cloud/cloud.cfg.d/` 下的默认模块并重写系统文件（详见 [cloud-init 官方文档](https://cloudinit.readthedocs.io/en/latest/)）。定制此类系统文件时，必须同步在 `/etc/cloud/` 中禁用或覆写对应 cloud-init 模块，并在沙箱环境充分验证后再上线。
- **跨账号共享加密 AMI 的 KMS 密钥坑**：如果 AMI 关联的 EBS 快照使用默认 AWS 托管密钥（`aws/ebs`）加密，则**无法跨账号共享**；跨账号分发加密 Golden AMI 必须使用客户自主管理的 **KMS CMK**，并在密钥策略中授予目标账号解密权限。
- **EBS 快照冷启动延迟与 Fast Snapshot Restore (FSR)**：新启动的 EBS-backed 实例首次读取尚未加载到本地缓存的磁盘块时会出现微秒至毫秒级延迟飙升。对极致冷启动敏感的服务，可通过启动脚本预读热点文件，或为关键 AMI 快照开启按 AZ 计费的 **EBS Fast Snapshot Restore**（成本较高，每快照每 AZ 约 \$0.75/小时，仅建议用于核心突发扩缩容镜像）。

## 应用示例：典型场景与落地配置

### 适用业务场景

使用 **HashiCorp Packer** 自动化构建面向 AWS Graviton4 的 Golden AMI：自动查询最新 Amazon Linux 2023 ARM64 基础镜像，预装 Nginx 与安全更新，配置 `cloud-init` 防止覆盖自定义配置，并输出带 Git 版本标签的私有加密 AMI。

### 最小可运行 Packer HCL 与清理脚本示例

```hcl
# golden-al2023-arm64.pkr.hcl
packer {
  required_plugins {
    amazon = {
      version = ">= 1.3.0"
      source  = "github.com/hashicorp/amazon"
    }
  }
}

source "amazon-ebs" "al2023_arm64" {
  region                      = "us-east-1"
  instance_type               = "c8g.medium"
  ssh_username                = "ec2-user"
  ami_name                    = "golden-web-al2023-arm64-{{timestamp}}"
  encrypt_boot                = true
  imds_support                = "v2.0"

  source_ami_filter {
    filters = {
      name                = "al2023-ami-2023.*-arm64"
      root-device-type    = "ebs"
      virtualization-type = "hvm"
    }
    most_recent = true
    owners      = ["amazon"]
  }

  tags = {
    Service   = "web-frontend"
    Arch      = "arm64"
    BuiltBy   = "packer"
  }
}

build {
  sources = ["source.amazon-ebs.al2023_arm64"]

  provisioner "shell" {
    inline = [
      "sudo dnf upgrade -y --releasever=latest",
      "sudo dnf install -y nginx amazon-cloudwatch-agent",
      "sudo systemctl enable nginx",
      # 防止 cloud-init 重写自定义 SSH 配置
      "echo 'ssh_pwauth: false' | sudo tee /etc/cloud/cloud.cfg.d/99-disable-pwauth.cfg"
    ]
  }
}
```

镜像迭代后，可通过以下 AWS CLI 命令安全弃用旧 AMI 并连同底层 EBS 快照一并清理：

```bash
# 1. 为即将淘汰的旧镜像设置弃用时间（防止新 Launch Template 引用）
aws ec2 enable-image-deprecation \
  --image-id ami-0123456789abcdef0 \
  --deprecate-at 2026-06-01T00:00:00Z

# 2. 确认无活跃 ASG 引用后，注销旧 AMI 并自动删除关联 EBS 快照释放费用
aws ec2 deregister-image \
  --image-id ami-0123456789abcdef0 \
  --delete-associated-snapshots
```
