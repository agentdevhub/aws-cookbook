---
title: Amazon EFS（弹性网络文件系统）
weight: 40
---

## 基础概念与核心机制

- **官方文档**：[EFS 主页](https://aws.amazon.com/efs/) ∙ [用户指南](https://docs.aws.amazon.com/efs/latest/ug/whatisefs.html) ∙ [性能与吞吐模式](https://docs.aws.amazon.com/efs/latest/ug/performance.html) ∙ [EFS Access Points 指南](https://docs.aws.amazon.com/efs/latest/ug/efs-access-points.html) ∙ [FAQ](https://aws.amazon.com/efs/faq/) ∙ [定价说明](https://aws.amazon.com/efs/pricing/)
- **Amazon EFS（Elastic File System）** 是 AWS 提供的全托管、无服务器、弹性伸缩的 POSIX 共享网络文件系统，对外暴露标准 **NFSv4.1（兼容 NFSv4.0）** 接口。无需预先规划容量，按实际写入字节数实时自动扩缩至 PB 级，并支持**数千个客户端（EC2、ECS、EKS、Fargate、AWS Lambda）同时并发挂载读写**。
- **跨可用区高可用架构**：EFS Standard（Regional）在底层将每个文件与目录元数据自动冗余复制到同一 Region 内的多个可用区（11 个 9 持久性、99.99% SLA），通过在 VPC 的各个可用区子网创建 **Mount Target（挂载目标）** 实现同 AZ 就近低延迟接入与跨 AZ 共享一致性。与 EBS 相比，EFS 可提供数 GB/s 级聚合吞吐和更高持久性，但单次小文件 I/O 延迟略高于本地挂载的 EBS 块盘。

### 现代存储类别与生命周期分层

EFS Standard 存储单价约 \$0.30/GB-月（约为 `gp2` 的 3 倍、`gp3` 的 3.75 倍），但搭配现代分层策略可大幅压缩综合成本：

{{< table title="Amazon EFS 存储类别与美东参考价格对比" >}}
| 存储类别 | 冗余范围 | 存储参考价（美东） | 访问/读取附加费 | 适用场景 |
|---|---|---|---|---|
| **EFS Standard** | 多可用区（Regional） | \$0.30/GB-月 | 无（按吞吐模式计） | 高频活跃共享文件、容器与 Lambda 热数据 |
| **EFS Standard-IA** | 多可用区（Regional） | \$0.016/GB-月 | 约 \$0.01/GB 读写费 | 7/14/30/60/90 天未访问的冷文件自动沉降（省 94%+） |
| **EFS Archive** | 多可用区（Regional） | \$0.008/GB-月 | 约 \$0.03/GB 读取费 | 长期少访问文件归档（最短 90 天计费、128 KiB 最小计费） |
| **EFS One Zone** | 单可用区（Single AZ） | \$0.16/GB-月 | 无 | 开发测试、CI/CD 构建缓存、次级备份（比 Standard 省 47%） |
| **EFS One Zone-IA** | 单可用区（Single AZ） | 约 \$0.0088–\$0.0133/GB-月 | 约 \$0.01/GB 读写费 | 单 AZ 低频冷数据 |
{{< /table >}}

### 吞吐模式与性能模式演进（Elastic Throughput 成为首选）

- **Elastic Throughput（弹性吞吐，现代官方推荐默认）**：无需预测流量或囤积假文件换取积分，吞吐量自动随业务脉冲瞬时弹性扩展至最高数 GB/s，仅按实际读写传输量计费（美东参考价：读约 \$0.03/GB、写约 \$0.06/GB），非常适合不可预测、突发性或中低吞吐的现代容器与 Lambda 工作负载。
- **Provisioned Throughput（预置吞吐）**：适合已知持续高吞吐（如稳定 500 MiB/s 以上持续读写）且存储容量本身较小的场景，按超出基线的预置 MiB/s 固定付费（约 \$6.00/MiB/s-月），在高持续利用率下比 Elastic 更省钱。
- **Bursting Throughput（突发积分模式，历史传统模式）**：早期 EFS 唯一模式，性能严格绑定已存储容量，按 **50 KiB/s 每 GiB** 累积积分：存储量低于 1 TiB 时可突发至 100 MiB/s，超过 1 TiB 后每增加 1 TiB 额外叠加 100 MiB/s 突发速率（例如存 5 TiB 可突发至 500 MiB/s，早期单台 EC2 吞吐受限于 250 MiB/s，现代挂载已提升至最高 500 MiB/s+）。必须盯紧 CloudWatch 指标 [`BurstCreditBalance`](https://docs.aws.amazon.com/efs/latest/ug/monitoring-cloudwatch.html#efs-metrics)，一旦积分归零性能将断崖暴跌（现代新文件系统应直接用 Elastic Throughput 彻底避免积分焦虑）。
- **性能模式（General Purpose vs Max I/O）**：创建文件系统时二选一且**创建后无法更改**（变更只能新建文件系统并迁移数据）。**General Purpose** 延迟最低，是默认首选（搭配 Elastic Throughput 时必须用 General Purpose）；**Max I/O** 牺牲了单操作延迟以换取更高聚合 IOPS 上限，历史上当 CloudWatch [`PercentIOLimit`](https://docs.aws.amazon.com/efs/latest/ug/monitoring-cloudwatch.html#efs-metrics) 长期逼近 100% 时才选用 Max I/O。

## 选型替代与锁定风险

- **EFS vs Amazon FSx 系列**：
  - 需要 Linux 通用弹性共享 NFS、无缝接入 **ECS / EKS / Fargate / Lambda** 选 **Amazon EFS**；
  - 需要 **Windows SMB 共享**（EFS 不支持 Windows）选 **Amazon FSx for Windows File Server**；
  - 需要高性能计算（HPC）、AI 训练或极低亚毫秒延迟并行文件系统选 **Amazon FSx for Lustre**；
  - 需要企业级 NetApp ONTAP / OpenZFS 高级快照、克隆、双协议（NFS+SMB）能力选 **Amazon FSx for NetApp ONTAP / OpenZFS**。
- **EFS vs 自建 NFS 服务器（EC2 + EBS）**：单台 EC2 跑 NFS 服务虽然存储单价便宜（`gp3` \$0.08/GB vs EFS Standard \$0.30/GB），但存在单 AZ 单点故障、手工扩容与补丁运维负担；如果搭配 EFS Lifecycle 将 80% 以上冷数据沉降至 `Standard-IA`（\$0.016/GB），EFS 的综合均价往往低于 \$0.08/GB，兼具全托管跨 AZ 高可用优势。
- **锁定评估**：标准 **NFSv4.1** 协议与 POSIX 文件语义可无缝迁往任意自建 NFS 服务器、GCP Filestore 或 Azure Files，业务代码零锁定；仅 IAM 挂载鉴权与 EFS Access Points 属于 AWS 专属控制面特性。

## 实战技巧与最佳实践

- **使用 `amazon-efs-utils` 挂载助手开启 TLS 传输加密与 IAM 鉴权**：不要裸用原始 `mount -t nfs4` 明文挂载。安装官方 **`amazon-efs-utils`** 后通过 `mount -t efs -o tls,iam` 挂载，可自动通过 stunnel/efs-proxy 建立端到端 TLS 加密通道、自动解析当前可用区最近的 Mount Target（避免跨 AZ 挂载流量费），并支持 IAM 身份级权限控制。
- **用 EFS Access Points 解决多应用共享同一文件系统的安全隐患**：
  - 多应用共用一个 EFS 文件系统存在明显利弊：在旧版 Bursting 模式下共用能靠大存储体量叠加共享积分，但既存在「一个应用把积分耗光拖垮全部邻居」的噪音邻居风险，更存在严峻的 [安全隔离缺陷](https://docs.aws.amazon.com/efs/latest/ug/security-considerations.html)（由于 EFS 历史上没有传统的 `no_root_squash` 细粒度隔离，任何一台拥有该 EFS 网络访问权限的客户端上的 `root` 用户，都能直接挂载根路径并读写整个文件系统里所有其他应用的目录，而不能仅靠 [常规子目录挂载](https://docs.aws.amazon.com/efs/latest/ug/accessing-fs-nfs-permissions.html) 如 `fs-12345678:/prog1` 与普通 POSIX UID/GID 防住 root 越权）。
  - **现代解法**：为每个微服务、ECS 任务或 Lambda 函数创建独立的 **EFS Access Point**，强制绑定专属的 **Root Directory**（如 `/app-a`）与固定 **POSIX UID/GID**，并在 EFS File System Policy 中通过 IAM 策略强制该应用角色只能经由其专属 Access Point 挂载。即使容器内进程以 root 身份运行，也会被强制映射为受限 POSIX 用户且无法越出指定子目录。
- **务必开启生命周期管理（Lifecycle Management）**：只要文件不是 100% 每天都在高频读写，创建 EFS 时就应开启「30 天未访问自动转 IA，90 天自动转 Archive，再次访问时自动迁回 Standard」的生命周期策略，通常可立即削减 60%–85% 的 EFS 账单。
- **避免跨可用区挂载 Mount Target**：每个使用 EFS 的可用区子网都应创建一个 Mount Target，并通过同 AZ DNS 名称或 `amazon-efs-utils` 自动解析到本 AZ 挂载点，防止平白产生跨 AZ \$0.01/GB 双向流量费并增加网络延迟。

## 常见坑点、配额与计费限制

{{< callout warning "元数据密集操作（`find`、`chown -R`、`git status`、大量小文件编译）的性能杀手" >}}
与 EBS 不同，在 EFS 上**每一次元数据操作（读取文件大小、属主、修改时间、`stat`、`readdir`）都属于网络 RPC 往返，且在 Bursting 模式下同样剧烈消耗突发积分**！在包含数十万小文件的目录上执行 `find`、`chown -R`、`rsync` 全量扫描或运行依赖数万个 `node_modules` 小文件的构建，会瞬间耗尽数百 MB 积分并导致延迟飙升至秒级。切忌将代码依赖树、高并发日志碎片或 SQLite/Git 仓库放在 EFS 上高频遍历。
{{< /callout >}}

- **不支持 Windows 客户端**：Amazon EFS 仅支持 Linux（及 macOS 测试环境）NFSv4 客户端，**不支持 Windows EC2 挂载**；Windows 共享存储必须使用 Amazon FSx for Windows File Server。
- **不支持的 NFSv4.1 特性与服务限额**：部分小众 NFSv4.1 协议扩展特性不受支持（详见 [不支持特性列表](https://docs.aws.amazon.com/efs/latest/ug/nfs4-unsupported-features.html) 与 [EFS 配额文档](https://docs.aws.amazon.com/efs/latest/ug/limits.html)，例如单文件最大 47.9 TiB、单文件系统可建 1,000 个 Access Points）。
- **静态加密必须在创建时启用**：EFS 自 2017 年 8 月起支持 KMS 静态加密，但**无法对已创建的未加密旧文件系统原地开启静态加密**，只能新建加密 EFS 并通过 AWS DataSync 迁移数据。
- **跨 VPC Peering / VPN / Direct Connect 挂载演进修正**：
  - 早期文档记载「EFS 支持通过 Direct Connect 从本地机房挂载（[FAQ](https://aws.amazon.com/efs/faq/#on-premises)），但**不支持**通过 VPC Peering 或 VPN 挂载（即便 VPN 跑在 Direct Connect 之上也不行）」。
  - **最新官方能力更新**：AWS 现已支持跨越 **VPC Peering**、**AWS Transit Gateway** 以及 **Site-to-Site VPN** 挂载 EFS（需在路由表双向打通网段、在 Mount Target 安全组放行源网段 `TCP 2049`）。由于默认 EFS DNS 无法直接跨 VPC 自动解析，跨网络挂载时需查询 Mount Target 的私有 IP 并通过 `-o tls,addr=<MOUNT_TARGET_IP>` 显式指定 IP 挂载（或借助 EFS Replication / 私有 DNS 转发）。
- **计费与用量统计存在数小时延迟**：向 EFS 写入或删除大批量文件后，控制台存储容量统计、账单计量以及 Bursting 模式下的积分累积速率可能需要**数小时**才会更新反映，不要指望刚删完文件立刻看到监控数值归零。

## 应用示例：典型场景与落地配置

### 适用业务场景

运行在多可用区 ECS/EKS 或 EC2 上的内容发布系统（CMS）需要跨 AZ 共享上传媒体目录，要求开启 KMS 静态加密、默认采用 **Elastic Throughput** 免去积分管理、开启 30 天转 IA 生命周期降本，并为应用创建强制目录隔离与 POSIX 身份锁定的 **EFS Access Point**，客户端通过 `amazon-efs-utils` 经 TLS 加密挂载。

### 最小可运行 AWS CLI 配置示例

```bash
export REGION="us-east-1"
export PRIV_SUBNET_A="subnet-0aaaa1111bbbb2222"
export PRIV_SUBNET_B="subnet-0cccc3333dddd4444"
export EFS_SG_ID="sg-0efs123456789abcd"

# 1. 创建启用 KMS 加密与 Elastic Throughput 的跨 AZ EFS 文件系统
FS_ID=$(aws efs create-file-system \
  --region "$REGION" \
  --encrypted \
  --throughput-mode elastic \
  --performance-mode generalPurpose \
  --tags Key=Name,Value=prod-shared-media \
  --query "FileSystemId" --output text)

# 2. 开启自动生命周期分层（30 天转 IA、90 天转 Archive，再次读取自动迁回 Standard）
aws efs put-lifecycle-configuration \
  --region "$REGION" \
  --file-system-id "$FS_ID" \
  --lifecycle-policies \
    TransitionToIA=AFTER_30_DAYS \
    TransitionToArchive=AFTER_90_DAYS \
    TransitionToPrimaryStorageClass=AFTER_1_ACCESS

# 3. 在两个可用区私有子网分别创建 Mount Target（安全组仅对应用安全组放行 TCP 2049）
aws efs create-mount-target --region "$REGION" --file-system-id "$FS_ID" --subnet-id "$PRIV_SUBNET_A" --security-groups "$EFS_SG_ID"
aws efs create-mount-target --region "$REGION" --file-system-id "$FS_ID" --subnet-id "$PRIV_SUBNET_B" --security-groups "$EFS_SG_ID"

# 4. 创建应用专属 Access Point：强制锁定在 /cms-uploads 目录并以 UID/GID 1000 运行
AP_ID=$(aws efs create-access-point \
  --region "$REGION" \
  --file-system-id "$FS_ID" \
  --posix-user Uid=1000,Gid=1000 \
  --root-directory 'Path=/cms-uploads,CreationInfo={OwnerUid=1000,OwnerGid=1000,Permissions=0750}' \
  --query "AccessPointId" --output text)

echo "EFS=${FS_ID}, AccessPoint=${AP_ID}"
```

在 Amazon Linux 2023 EC2 节点上安装 `amazon-efs-utils` 并以 TLS + Access Point 方式挂载：

```bash
sudo dnf install -y amazon-efs-utils
sudo mkdir -p /mnt/cms-uploads
sudo mount -t efs -o tls,accesspoint=EFS_ACCESS_POINT_ID fs-0123456789abcdef0:/ /mnt/cms-uploads
```
