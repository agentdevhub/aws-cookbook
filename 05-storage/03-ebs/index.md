---
title: Amazon EBS（弹性块存储）
weight: 30
---

## 基础概念与核心机制

- **官方文档**：[EBS 主页](https://aws.amazon.com/ebs/) ∙ [用户指南](https://docs.aws.amazon.com/ebs/latest/userguide/what-is-ebs.html) ∙ [卷类型规格对比](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-volume-types.html) ∙ [EBS 性能与 I/O 特征](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-io-characteristics.html) ∙ [FAQ](https://aws.amazon.com/ebs/faqs/) ∙ [定价说明](https://aws.amazon.com/ebs/pricing/)
- **Amazon EBS（Elastic Block Store）** 是面向 Amazon EC2 实例提供的持久化、低延迟网络块级存储卷。它在操作系统内呈现为标准原始块设备（在 Nitro 实例上呈现为 NVMe 设备），可像本地硬盘一样格式化为 `ext4`、`xfs` 或 NTFS 文件系统并支持随机字节级读写。
- **可用区绑定（AZ-Bound）与挂载约束**：EBS 卷严格绑定在**单个可用区（AZ）** 内（底层在同 AZ 多台存储服务器间自动做数据复制，但不能跨 AZ 直接挂载）。绝大多数情况下一个 EBS 卷同一时刻只能挂载给**一台 EC2 实例**（对比多节点共享场景见 [EFS vs EBS vs S3 讨论](https://stackoverflow.com/questions/29575877/aws-efs-vs-ebs-vs-s3-differences-when-to-use)）；唯一的例外是 **EBS Multi-Attach**，允许同一可用区内的单个 `io1`/`io2` 卷同时挂载给最多 16 台 Nitro 实例（必须配合集群感知文件系统如 GFS2/OCFS2，否则普通 `ext4`/`xfs` 多写必毁文件系统）。

### EBS 全量卷类型规格演进（`gp3` 全面取代 `gp2`）

{{< callout important "默认无脑首选 `gp3`：容量与性能解耦、比 `gp2` 便宜 20% 且告别突发积分耗尽" >}}
早期实践中常见「`gp2` 卷容量越大 IOPS 越高（每 GB 仅 3 IOPS），有时为了买高 IOPS 不得不把小卷强行扩容到数 TB」。如今 **`gp3` 已全面取代 `gp2` 成为通用 SSD 绝对主力**：
- **价格低 20%**：`us-east-1` 仅 \$0.08/GB-月（`gp2` 为 \$0.10/GB-月）。
- **无条件基线性能**：无论卷是 10 GB 还是 10 TB，免费自带 **3,000 IOPS** 与 **125 MiB/s** 稳定基线吞吐，**无 Burst Credit 突发积分机制**，彻底杜绝高负载时积分耗尽导致磁盘突然卡死的线上故障。
- **2025 年 9 月重大规格升级**：单块 `gp3` 卷上限已从 16 TiB / 16,000 IOPS / 1,000 MiB/s 大幅跃升至 **64 TiB / 80,000 IOPS / 2,000 MiB/s**，且容量、IOPS 与吞吐完全独立按需调配（超出基线部分按 \$0.005/预置 IOPS-月 与 \$0.04/MiB/s-月 计费），支持在线不停机（Elastic Volumes）从 `gp2` 原地无损切换为 `gp3`。
{{< /callout >}}

{{< table title="Amazon EBS 主流卷类型核心规格与美东参考价格对比" >}}
| 卷类型 | 介质与定位 | 单卷容量上限 | 单卷最大 IOPS / 吞吐 | 设计持久性（年故障率 AFR） | 存储参考价（美东） | 适用场景 |
|---|---|---|---|---|---|---|
| **`gp3`（首选）**| 通用型 SSD | 64 TiB |**80,000 IOPS**/ 2,000 MiB/s | 99.8%–99.9%（0.1%–0.2% AFR） |**\$0.08/GB-月** | 系统盘、常规数据库、容器节点盘、几乎所有通用业务 |
| `gp2`（上一代） | 通用型 SSD（按容量给 IOPS） | 16 TiB | 16,000 IOPS / 250 MiB/s | 99.8%–99.9%（0.1%–0.2% AFR） | \$0.10/GB-月 | 仅存量遗留卷，建议直接在线转 `gp3` |
| **`io2 Block Express`**| 极速预置 IOPS SSD | 64 TiB |**256,000 IOPS**/ 4,000 MiB/s |**99.999%**（0.001% AFR） | \$0.125/GB-月 + IOPS 阶梯费 | 亚毫秒延迟核心交易库（Oracle/SAP HANA/高负载 MySQL）、Multi-Attach |
| `io1`（上一代） | 预置 IOPS SSD | 16 TiB | 64,000 IOPS / 1,000 MiB/s | 99.8%–99.9% | \$0.125/GB-月 + \$0.065/IOPS | 已被同价但持久性高 100 倍的 `io2` 取代 |
| `st1` | 吞吐优化型 HDD（机械盘） | 16 TiB | 500 IOPS / 500 MiB/s | 99.8%–99.9% | \$0.045/GB-月 | 大块顺序吞吐（Kafka、Hadoop HDFS、日志流），**不能作启动盘** |
| `sc1` | 冷 HDD（低频机械盘） | 16 TiB | 250 IOPS / 250 MiB/s | 99.8%–99.9% | \$0.015/GB-月 | 极低频顺序访问冷数据，**不能作启动盘** |
{{< /table >}}

### 快照、加密与恢复加速机制

- **EBS Snapshots**：将 EBS 卷按块级**增量方式**异步备份至 Amazon S3（计费约 \$0.05/GB-月，按实际变更数据量存储），可跨可用区快速拉起新卷或跨 Region 异地复制实现容灾。长期合规归档快照可转入 **EBS Snapshots Archive**（便宜最高 75%，最短保留 90 天）；开启 **Recycle Bin（回收站）** 可防止运维人员误删关键快照。
- **区域级默认 KMS 加密**：可在 Region 级一键开启 **EBS Encryption by Default**，使该区域内所有新建 EBS 卷与快照自动启用 AWS KMS 加密（对性能几乎零损耗），无需依赖人工记忆勾选。

## 选型替代与锁定风险

- **EBS vs Instance Store（本地 NVMe 临时盘）**：EBS 独立于 EC2 生命周期持久化存在且随时可做快照，适合状态持久化；EC2 本地 NVMe 临时盘（如 `i4i`、`c6id`、`m6id` 实例自带）提供极低延迟和极高免费 IOPS，但宿主机故障或实例 `Stop` 后数据立即彻底丢失，仅适用于自带多节点副本同步的分布式系统（Elasticsearch、Kafka、Cassandra）或可丢弃缓存。
- **EBS vs EFS / S3**：需要单机低延迟随机块 I/O（如自建数据库）选 **EBS**；需要多机跨 AZ 共享 POSIX 目录选 **EFS**；面向 HTTP 存取的非结构化大文件与海量静态数据选 **S3**。
- **锁定评估**：操作系统层看到的是标准块设备与标准 Linux/Windows 文件系统，业务代码本身与 EBS 零耦合；跨云迁移时只需在数据层做文件系统同步或数据库逻辑复制，无需改动应用。

## 实战技巧与最佳实践

- **在线零停机将历史 `gp2` 批量迁移至 `gp3`**：通过 `aws ec2 modify-volume --volume-type gp3` 可在不卸载卷、不重启实例的前提下将 `gp2` 原地转换为 `gp3`，立即降本 20% 并解除突发积分枷锁（注意每个卷每 6 小时仅允许修改一次规格）。
- **善用 RAID 0 突破单卷瓶颈与高吞吐调优**：在需要超高顺序带宽或早期受单卷 16,000 IOPS 上限约束时，可通过软件 [RAID 0 条带化](https://docs.aws.amazon.com/ebs/latest/userguide/raid-config.html) 将多块 EBS 卷聚合以线性叠加 IOPS 与吞吐（切勿在 EBS 上做 RAID 5/6，写放大极其严重；现代场景由于单块 `gp3` 已支持 80,000 IOPS、`io2 Block Express` 支持 256,000 IOPS，单卷往往已足够，务必同时确认所选 **EC2 实例自身的 EBS 专用带宽上限** 是否匹配！）。深入理解 I/O 合并机制与队列深度请必读官方 [EBS I/O 特征指南](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-io-characteristics.html) 与 [性能优化指南](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-optimized.html)（EBS SSD 对随机小 I/O 按 16 KiB 块特征表现，现代计费与合并 I/O 最大单位为 256 KiB）。
- **配齐 EBS-Optimized 实例**：现代 Nitro 实例全部默认免费开启 **EBS-Optimized**（为存储流量分配独立专用网络通道，避免与业务网卡争抢带宽）；若维护老旧代际实例，务必检查该开关是否开启。
- **消除快照恢复后的首次读取冷延迟**：从 S3 快照创建的新 EBS 卷采用**按需懒加载（Lazy Loading）**，首次访问未拉取的数据块时必须实时从 S3 同步，导致刚恢复的数据库 I/O 延迟飙升。两种标准解法：
  1. **传统免费预热法**：上线接流前使用 `fio` 或 `dd` 顺序全盘读一遍强制把块拉回本地（详见 [初始化 EBS 卷文档](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-initialize.html)）；
  2. **现代瞬时就绪法**：对需要秒级扩容或快速灾备拉起的关键快照开启 **Fast Snapshot Restore（FSR）**，恢复出的卷立刻具备 100% 满血 IOPS（但 FSR 按「每个开启的快照 × 每个 AZ × \$0.75/小时」收费，约 \$547/月/AZ，务必只开在核心高频启动快照上，用完即关）。
- **用 Amazon Data Lifecycle Manager（DLM）自动化快照策略**：通过给 EBS 卷打标签（如 `Backup=Daily`），交由 DLM 自动定时打快照、跨 Region 复制并按保留天数清理过期快照，避免手写 Cron 脚本失控。

## 常见坑点、配额与计费限制

{{< callout caution "EBS 单卷年故障率远高于 S3：绝不可裸奔无备份！" >}}
通用型 EBS（`gp3`/`gp2`）与 HDD 卷的设计年故障率（AFR）为 **0.1%–0.2%**（约 99.8%–99.9% 持久性），比普通企业级机械硬盘略好，但与 Amazon S3 的 11 个 9（99.999999999%）相差八个数量级！只要集群有几百块 EBS 卷，每年出现一两块卷彻底损坏属于必然统计事件（EBS 的 **99.99% SLA** 保障的是服务可用性，不是免备份承诺）。**凡是珍贵数据，必须定时做 EBS Snapshot 备份到 S3，或依赖数据库层多副本同步！** 需要极高单卷持久性时改用 `io2`（99.999%）。
{{< /callout >}}

- **误选机械盘（`st1` / `sc1` / 遗留 `standard`）引发随机 I/O 灾难**：`st1`、`sc1` 以及最古老的 `standard`（Magnetic）底层是传统旋转盘片机械硬盘，仅提供**数百 IOPS**，一旦误用于数据库、小文件编译或高并发随机读写，系统负载会立刻飙高卡死；它们仅适合大数据顺序读写，且 `st1`/`sc1` 不能作为启动根卷。
- **按分配容量而非实际使用量计费，且无法直接缩小卷**：申请了一块 2 TB 的 `gp3` 卷，哪怕里面只写了 10 GB 文件，依然严格按 2 TB 全额计费！并且 EBS 卷**只支持在线扩容，不支持直接缩小（Shrink）**；要缩小卷只能新建一块小卷、做文件系统级同步再挂载替换。此外，停止（Stop）EC2 实例后，挂载的 EBS 卷依然 100% 持续计费；若终止（Terminate）实例时未勾选 `DeleteOnTermination`，遗留的孤立（Available 状态）EBS 卷会一直默默扣费。
- **文件系统层需手动扩展**：通过 AWS API 扩大 EBS 卷容量后，操作系统内的分区表和文件系统不会自动变大，必须在实例内依次执行 `growpart` 与 `resize2fs`（ext4）或 `xfs_growfs`（XFS）才能看到新增空间。

## 应用示例：典型场景与落地配置

### 适用业务场景

运维团队需要为单可用区高负载 PostgreSQL 实例创建一块 KMS 加密的 **500 GB `gp3` 数据盘**（独立配置 10,000 IOPS 与 400 MiB/s 吞吐），并顺手审计当前 Region 内所有未挂载且处于 `available` 状态的孤立闲置卷以及遗留的 `gp2` 卷以便原地转换省钱。

### 最小可运行 AWS CLI 配置示例

```bash
export REGION="us-east-1"
export AZ="us-east-1a"
export KMS_KEY_ID="alias/prod-ebs-cmk"

# 1. 在指定 AZ 创建 500 GB 加密 gp3 卷（独立指定 10,000 IOPS 与 400 MiB/s 吞吐）
VOL_ID=$(aws ec2 create-volume \
  --region "$REGION" \
  --availability-zone "$AZ" \
  --volume-type gp3 \
  --size 500 \
  --iops 10000 \
  --throughput 400 \
  --encrypted \
  --kms-key-id "$KMS_KEY_ID" \
  --tag-specifications 'ResourceType=volume,Tags=[{Key=Name,Value=pg-prod-data},{Key=Backup,Value=Daily}]' \
  --query "VolumeId" --output text)

echo "Created gp3 volume: $VOL_ID"

# 2. 巡检所有未挂载的闲置 EBS 卷（消除僵尸存储账单）
aws ec2 describe-volumes \
  --region "$REGION" \
  --filters Name=status,Values=available \
  --query "Volumes[*].[VolumeId,VolumeType,Size,AvailabilityZone,CreateTime]" \
  --output table

# 3. 查找存量 gp2 卷并在线无损原地转换为 gp3（立即省 20% 费用）
aws ec2 describe-volumes \
  --region "$REGION" \
  --filters Name=volume-type,Values=gp2 \
  --query "Volumes[*].[VolumeId,Size,State]" \
  --output table

# 对指定存量 gp2 卷执行在线转换（不停机、不卸载）
# aws ec2 modify-volume --region "$REGION" --volume-id vol-0123456789abcdef0 --volume-type gp3
```
