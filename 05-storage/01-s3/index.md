---
title: Amazon S3（对象存储服务）
weight: 10
---

## 基础概念与核心机制

- **官方文档**：[S3 主页](https://aws.amazon.com/s3/) ∙ [用户指南](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) ∙ [FAQ](https://aws.amazon.com/s3/faqs/) ∙ [定价说明](https://aws.amazon.com/s3/pricing/) ∙ [存储类别总览](https://aws.amazon.com/s3/storage-classes/) ∙ [一致性模型](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel) ∙ [S3 SLA](https://aws.amazon.com/s3/sla/)
- **Amazon S3（Simple Storage Service）** 是 AWS 最基础、覆盖面最广的对象存储服务。它以扁平键值结构存放任意数量的对象（Opaque Blob），单个对象大小范围为 **0 字节至 5 TB**（2011 年前上限为 5 GB；大对象通过 [Multipart Upload 分段上传](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html) 写入，单段最小 5 MB，单次 `PUT` 请求上限 5 GB）。
- **核心数据模型**：
  - **Bucket（存储桶）**、**Key（对象键）** 与 **Value（对象内容）**：对象归属于存储桶，通常以 URI 形式 `s3://bucket-name/path/to/key` 表示（其中 `path/to/key` 是完整 Key，S3 底层并无真实目录树，控制台仅按 `/` 视觉分组；在 Hadoop/Spark 生态中还常见 `s3n://` 和现代主力 `s3a://` 前缀，见 [Hadoop S3 文档](https://hadoop.apache.org/docs/stable/hadoop-aws/tools/hadoop-aws/index.html)）。
  - **原子整体覆写与 Metadata**：S3 对象支持流式读取，但**不支持原地局部修改或追加（Append）**，修改对象必须整体重写。每个对象携带系统级与自定义键值对 [Metadata](https://docs.aws.amazon.com/AmazonS3/latest/userguide/UsingMetadata.html)（行为类似 HTTP 头，可控制 `Content-Type`、`Cache-Control` 等）。早期提供的局部查询特性 **S3 Select** 已于 2024 年 7 月对新客户关闭，现代大对象列式子集查询应采用 **Amazon Athena** 配合 Apache Parquet / Iceberg 格式。
  - **默认加密与安全基线**：自 2023 年 1 月起，S3 对所有新上传对象默认自动启用 **SSE-S3（AES-256）** 服务端加密（免费），合规场景可切换为 **SSE-KMS** 并开启 **S3 Bucket Keys** 降低最高 99% 的 KMS 调用费。自 2023 年 4 月起，所有新建存储桶默认开启 **S3 Block Public Access** 且默认关闭 ACL（Object Ownership = `BucketOwnerEnforced`）。

### 强读后写一致性（关键历史演进修正）

{{< callout important "自 2020 年 12 月起：Amazon S3 全面提供强读后写一致性（Strong Read-After-Write）" >}}
2020 年前的旧资料中常花费大量篇幅提醒「S3 覆盖写（Overwrite PUT）、删除（DELETE）、先查后写以及 `LIST` 操作仅保证最终一致性（Eventual Consistency），极端情况下延迟可达数小时，且 `us-standard`（`us-east-1`）在 2015 年 6 月前连新建对象都只有最终一致性」。
**该架构限制已彻底成为历史。** 自 **2020 年 12 月** 起，Amazon S3 在全球所有区域免费、自动地对**新建对象 PUT、覆盖写 PUT、DELETE 以及 LIST 操作**全面提供**强读后写一致性**，且无任何性能损耗。写入成功后，任意客户端立即发起 `GET` 或 `LIST` 均可立刻读到最新状态（不过单对象更新仍无跨多对象的分布式 ACID 事务保证，将对象设计为**不可变（Immutable）** 的工程习惯依然能大幅简化并发代码逻辑）。
{{< /callout >}}

### 全量存储类别与 AWS 跨存储服务定量对比

S3 针对不同访问频率、延迟与成本诉求提供了细粒度存储类别：

- **S3 Express One Zone**：基于目录存储桶（Directory Bucket）的高性能单可用区对象存储，提供**个位数毫秒级延迟**（比 S3 Standard 快最高 10 倍，支持每秒数十万请求），适合 AI/ML 训练数据集、实时分析与高并发金融计算。
- **S3 Standard**：通用热数据默认层，跨 ≥3 AZ 存储，设计持久性 99.999999999%（11 个 9）。
- **S3 Intelligent-Tiering**：针对访问模式不可预测的数据，按对象自动在高频、低频（30 天未访问）、归档即时访问（90 天未访问）以及可选的归档/深度归档层之间无感迁移，免收检索费（仅对 ≥128 KB 对象收 \$0.0025/千对象/月 监控费，小于 128 KB 的对象不收费且常驻高频层）。
- **S3 Standard-IA / One Zone-IA**：低频访问层，单价更低但收取检索费、30 天最短计费时长与 128 KB 最小计费大小；One Zone-IA 仅存单 AZ，比 Standard-IA 再便宜 20%，适合可重新生成的缩略图或次级备份。
- **S3 Glacier 系列**：分为 **Instant Retrieval**（毫秒级读取）、**Flexible Retrieval**（分钟至小时级）与 **Deep Archive**（12–48 小时级），详见下一节。
- **已废弃的 Reduced Redundancy Storage（RRS）**：仅 4 个 9（99.99%）持久性且不参与 S3 历次降价，如今单价反而比 S3 Standard 更贵，**没有任何理由继续使用**。

以下基于美东（`us-east-1`）2025/2026 参考定价，汇总跨存储服务定量对比表：

{{< table title="AWS 存储服务持久性、可用性与参考价格定量对比" >}}
| 存储服务 / 类别 | 设计持久性（年） | 设计可用性 / SLA | 存储参考价（每 TB/月） | GET / 读取（每百万次） | PUT / 写入（每百万次） | 关键约束说明 |
|---|---|---|---|---|---|---|
| **S3 Express One Zone** | 11 个 9（单 AZ） | 99.95% / 99.9% | \$110（约 \$0.11/GB） | \$0.03 | \$1.13 | 毫秒级延迟，单 AZ 故障域 |
| **S3 Standard** | **11 个 9** | 99.99% / 99.9% | **\$23**（前 50 TB） | \$0.40 | \$5.00 | 默认主力，无最短时长限制 |
| **S3 Intelligent-Tiering** | 11 个 9 | 99.9% / 99.0% | \$23 -> \$12.50 -> \$4[^1] | \$0.40 | \$5.00 | 自动分层免检索费；监控费 \$0.0025/千对象 |
| **S3 Standard-IA** | 11 个 9 | 99.9% / 99.0% | \$12.50 | \$1.00 | \$10.00 | 最短 30 天、最小 128 KB、按 GB 收检索费 |
| **S3 One Zone-IA** | 11 个 9（单 AZ） | 99.5% / 99.0% | \$10.00 | \$1.00 | \$10.00 | 单 AZ 容灾，比 Standard-IA 省 20% |
| **S3 Glacier Instant** | 11 个 9 | 99.9% / 99.0% | \$4.00 | \$10.00 | \$20.00 | 毫秒级读取，最短 90 天、最小 128 KB |
| **S3 Glacier Flexible** | 11 个 9 | 99.99% / 99.9% | \$3.60 | 异步恢复计费 | \$30.00 | 分钟至小时恢复，最短 90 天、40 KB 开销 |
| **S3 Glacier Deep Archive** | 11 个 9 | 99.99% / 99.9% | **\$0.99** | 异步恢复计费 | \$50.00 | 12–48 小时恢复，最短 180 天、40 KB 开销 |
| ~~S3 RRS（已废弃）~~ | ~~99.99%~~ | ~~99.99% / 99.9%~~ | ~~\$24.00~~ | ~~\$0.40~~ | ~~\$5.00~~ | 持久性更低且更贵，严禁使用 |
| **EBS**（`sc1`/`st1`/`gp3`/`gp2`/`io2`） | `gp3`/`gp2` **99.8%–99.9%**；`io2` **99.999%** | 99.99% SLA | \$15 / \$45 / **\$80** / \$100 / \$125+ | 无按次费 | 无按次费 | 单 AZ 块存储；`gp3` 基线 3,000 IOPS |
| **EFS**（Standard / IA / Archive / One Zone） | 11 个 9 | 99.99%（Standard） | \$300 / \$16 / \$8 / \$160 | 弹性吞吐按 GB 计费 | 弹性吞吐按 GB 计费 | 跨 AZ POSIX NFSv4 共享文件系统 |
| **EC2 NVMe Instance Store** | 临时盘（停机即丢） | 依赖宿主机 | 含在实例单价内（如 `i4i`/`d3`） | \$0 | \$0 | 仅适合缓存、临时排序或有副本分布式库 |
{{< /table >}}

[^1]: S3 Intelligent-Tiering 按对象冷热自动在 Frequent（\$23/TB）、Infrequent（\$12.50/TB）、Archive Instant（\$4/TB）及可选的 Archive（\$3.60/TB）/ Deep Archive（\$0.99/TB）间降价切换。参考来源：[S3 定价](https://aws.amazon.com/s3/pricing/)、[EBS 定价](https://aws.amazon.com/ebs/pricing/)、[EFS 定价](https://aws.amazon.com/efs/pricing/)、[EC2 SLA](https://aws.amazon.com/ec2/sla/)。

## 选型替代与锁定风险

- **S3 API 已成为云原生对象存储的事实行业标准**：Cloudflare R2（免公网出站费）、Google Cloud Storage（兼容模式）、Backblaze B2、Wasabi 以及开源自建的 MinIO、Ceph RGW 全部兼容 S3 REST API 与 `boto3`/AWS SDK。
- **锁定评估**：纯对象读写代码几乎无云厂商锁定；真正造成耦合的是海量数据的**公网出站迁移成本**（数据重力，Egress Fee），以及围绕桶构建的 **S3 Event Notifications（直连 Lambda/SQS/SNS/EventBridge）**、**S3 Object Lock（合规防篡改）** 和 **S3 Inventory / Batch Operations**。
- **不要把 S3 当作通用 POSIX 文件系统**：S3 原生 API 不支持文件追加写入、目录原子重命名、文件锁互斥或硬链接。早期社区尝试过 [s3fs-fuse](https://github.com/s3fs-fuse/s3fs-fuse)、[Riofs](https://github.com/skoobe/riofs)、[Goofys](https://github.com/kahing/goofys)、[S3QL](https://github.com/s3ql/s3ql)（支持去重快照但仅单客户端）以及商业方案 [ObjectiveFS](https://objectivefs.com/)。AWS 官方现已开源 **Mountpoint for Amazon S3**（面向高吞吐顺序读与追加写大数据/AI 训练场景优化，但依然不是完整 POSIX）；凡需要真正并发随机读写和目录原子操作的场景，请直接使用 **Amazon EFS** 或 **Amazon FSx**。

## 实战技巧与最佳实践

- **安全权限治理（杜绝公开桶泄露事故）**：2017 年 Dow Jones、Verizon 等知名数据泄露事件均源于错误开放了 S3 权限（[事故复盘](https://www.techrepublic.com/article/massive-amazon-s3-breaches-highlight-blind-spots-in-enterprise-race-to-the-cloud/)）。生产治理应严格遵循五条红线：
  1. **账号级与桶级全开 Block Public Access**：除明确需公网直连的静态公开资源外，统一在账号级开启全部四项 Block Public Access，并强制 `BucketOwnerEnforced` 彻底禁用遗留 [ACLs](https://docs.aws.amazon.com/AmazonS3/latest/userguide/acl-overview.html)。
  2. **理清三层权限机制**：**IAM Policy**（身份侧授权）、**Bucket Policy**（桶级资源策略，[官方示例](https://docs.aws.amazon.com/AmazonS3/latest/userguide/example-bucket-policies.html)）与遗留 **ACL**（可单独作用在桶或单个对象上，极难审计）。注意旧版 ACL 预定义组的命名陷阱（[文档](https://docs.aws.amazon.com/AmazonS3/latest/userguide/acl-overview.html#specifying-grantee-predefined-groups)）：`All Users` / `Everyone` 代表**全互联网匿名公开**；`Authenticated Users` 代表**全球任意拥有 AWS 账号的人**（实质上同样等于对全网公开！）；仅 `Log Delivery` 组用于 AWS 官方写入访问日志。旧版 Requester Pays 模式有时会配合 `Authenticated Users` 使用（[Requester Pays 文档](https://docs.aws.amazon.com/AmazonS3/latest/userguide/RequesterPaysBuckets.html)）。
  3. **警惕桶权限与对象权限独立性**：若未禁用 ACL，私有桶中的公开对象虽无法被 `LIST` 枚举，但知道确切 Key 即可直接下载；持有 `s3:PutObjectAcl` / `s3:PutObjectVersionAcl` 的角色甚至能越权把私有对象设为公开。需同时配合 **AWS Config 托管规则**（早期仅检桶级策略与桶 ACL，现代已覆盖 Block Public Access 检查）与 **IAM Access Analyzer for S3** 持续巡检。
  4. **按数据敏感度拆分独立存储桶**：将管理员审计日志、业务私有文档和公开静态图放进各自独立的 Bucket，远比在同一个桶里编写错综复杂的前缀条件策略更安全、更不易出错。
  5. **用 Pre-signed URL 替代公网可读权限**：需要让前端用户临时上传或下载私有文件时，由后端签发短期有效（如 5–15 分钟）的 **Pre-signed URL**，保持桶完全私有。
- **版本控制（Versioning）与 Object Lock 防误删/防勒索**：对核心业务数据与 Terraform State 桶开启 [Object Versioning](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html)（注意它提供历史版本回溯，但不是 Git 这类完整版本控制系统）；对金融审计与防勒索备份桶进一步开启 **S3 Object Lock（WORM）**，在保留期内即便 Root 账号也无法删除 Compliance 模式对象。开启 Versioning 后务必配合 Lifecycle 清理过期的非当前版本（Noncurrent Versions）及过期删除标记（Expired Delete Markers），防止存储费静默膨胀。
- **吞吐性能最大化**：
  - **并发与并行分片**：S3 整体容量与吞吐近乎无限（大数据批量同步典型如 [S3DistCp](https://docs.aws.amazon.com/emr/latest/ReleaseGuide/UsingEMR_s3distcp.html)），但单线程顺序操作受单请求数十毫秒 RTT 及单机网卡带宽限制（可查 [instances.vantage.sh](https://instances.vantage.sh/) 核对 EC2 网络性能）。大文件写入使用 **Multipart Upload**（≥100 MB 强烈推荐），大文件下载利用 **HTTP Range GET** 多线程并发拉取，海量小文件跨多台 EC2 分布式并发读写。
  - **无需再手动给 Key 加随机哈希前缀**：2018 年 7 月起，S3 实现了自动分区扩展（[公告](https://aws.amazon.com/about-aws/whats-new/2018/07/amazon-s3-announces-increased-request-rate-performance/)），单个前缀即可原生支撑 **3,500 PUT/POST/DELETE/秒** 与 **5,500 GET/HEAD/秒**，且前缀数量无上限，业务可直接使用清晰的时间分层前缀（如 `logs/2026/12/07/`）。
  - **VPC 内走 Gateway Endpoint，跨洋传输用 Transfer Acceleration**：VPC 内访问 S3 务必挂载免费 Gateway Endpoint 绕过 NAT Gateway；海外客户端直传 S3 可评估 [S3 Transfer Acceleration](https://docs.aws.amazon.com/AmazonS3/latest/userguide/transfer-acceleration.html)（借道 CloudFront 边缘节点，加速传输费约相当于 1–2 个月存储费，适合大洲际高丢包场景）。
- **静态网站托管优先「私有 S3 + CloudFront OAC」**：S3 原生 [静态网站托管](https://docs.aws.amazon.com/AmazonS3/latest/userguide/WebsiteHosting.html) 虽支持自定义域名和重定向，但**原生自定义域名不支持 HTTPS/SSL**（仅 `amazonaws.com` 域名支持 SSL）。现代标准架构是在私有 S3 桶前置 **CloudFront + ACM 免费 SNI 证书 + OAC**，跨域字体或资源请求在桶上按需配置 [CORS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/cors.html)，并通过文件名嵌入哈希避免频繁缓存失效。
- **生命周期、复制、事件与生态工具**：
  - **按生命周期顶层前缀隔离目录**：在写入第一天就按过期策略划分顶层前缀（如 `temp-logs/` 30 天过期、`audit/` 转 Glacier、`core/` 永久保留），避免日后面对数亿混杂对象束手无策；**并限制普通 IAM 角色只能写已登记目录**，防止 S3 沦为无人清理的昂贵数据垃圾场。
  - **复制与双栈**：S3 同 Region 已有极高持久性，开启 [跨区域复制（CRR）](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication.html) 主要用于合规异地容灾、就近读取降延迟或减少高频跨 Region 重复拉取流量费。IPv6 场景启用 [Dual-stack 端点](https://docs.aws.amazon.com/AmazonS3/latest/userguide/dual-stack-endpoints.html)（`https://BUCKET.s3.dualstack.REGION.amazonaws.com`）。
  - **事件驱动（S3 Event Notifications）**：对象创建/删除可直接触发 [SNS、SQS、Lambda](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html) 或 **Amazon EventBridge**（推荐 EventBridge，支持灵活规则过滤与多下游扇出）。
  - **常用 CLI 与 GUI 工具**：命令行首选官方 **AWS CLI**（`aws s3 cp/sync`），多线程大文件传输可用开源 [s4cmd](https://github.com/bloomreach/s4cmd) 或传统 [s3cmd](https://github.com/s3tools/s3cmd)；图形客户端推荐 macOS 的 [Transmit](https://panic.com/transmit/) 与跨平台开源的 [Cyberduck](https://cyberduck.io/)（支持分段上传、版本、加密与生命周期，避免随意向非技术人员开放高权限 AWS 控制台）。

## 常见坑点、配额与计费限制

{{< callout caution "未完成分段上传（Incomplete Multipart Uploads）持续吞噬存储费" >}}
大文件分片上传若因网络中断或客户端崩溃未能调用 `CompleteMultipartUpload` 或 `AbortMultipartUpload`，已上传的碎片不会出现在普通对象列表中，但**会永久按完整存储容量持续扣费**！务必为**每一个**生产 S3 存储桶配置 `AbortIncompleteMultipartUpload` 生命周期规则（例如 7 天自动中止清理），若发现频繁产生残留分片则需排查客户端上传超时或重试 Bug（[官方文档](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpu-abort-incomplete-mpu-lifecycle-config.html)）。
{{< /callout >}}

- **全局命名空间与点号（`.`）证书冲突**：Bucket 名称在全球所有 AWS 账号与所有区域内必须唯一（见 [命名规范](https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucketnamingrules.html)）。切勿在桶名中使用点号 `.`（如 `assets.example.com`），否则通过虚拟托管风格 HTTPS 访问时会导致 `*.s3.region.amazonaws.com` 通配符 SSL 证书校验失败，应统一使用连字符 `-`（并加上组织缩写前缀或账号 ID 后缀防止重名，注意前缀规范不是安全边界）。此外，删除一个存储桶后，历史上最长可能需要数小时后才能重新创建同名桶。
- **存储桶配额演进**：早期 S3 臭名昭著的「每账号限 100 个 Bucket」已于 2024 年底彻底放宽：如今每个 AWS 账号默认配额为 **10,000 个通用存储桶**（可通过 Service Quotas 申请最高扩展至 100 万个；前 2,000 个免费，超出后收取少量月费）。即便如此，仍建议按业务域/环境合理归类，避免无序创建上万个碎片桶。
- **ETag 并非总是文件 MD5**：单次 `PUT` 上传的非 KMS 加密对象，其响应头 `ETag` 等于文件的 MD5 哈希；但**使用 Multipart Upload 上传的对象或 SSE-KMS 加密对象，其 `ETag` 绝对不是完整文件的 MD5**（而是各分片 MD5 拼接后再哈希并附加 `-分片数` 后缀）。完整性校验应启用 S3 原生额外校验和（`SHA-256`、`SHA-1`、`CRC32`、`CRC32C`）或将自算摘要写入自定义 Metadata。
- **`LIST` 分页性能瓶颈**：`ListObjectsV2` 每次 API 最多返回 **1,000 个对象键**。面对数千万甚至上亿对象的存储桶，逐页 `LIST` 既极慢又会产生高额请求费；全量盘点应启用 **S3 Inventory** 定期导出 Parquet/CSV 清单，再用 Athena 查询。
- **区域认证签名版本**：所有较新开启的 AWS Region 均强制要求 **AWS Signature Version 4（SigV4）**（[文档](https://docs.aws.amazon.com/AmazonS3/latest/API/sig-v4-authenticating-requests.html)）。若旧客户端在 `us-east-1` 正常但在新区域报 `AuthorizationHeaderMalformed`，需升级 SDK 并强制指定 SigV4。
- **计费关键细节**：向 S3 上传数据（入站）免费、删除对象免费、S3 到**同 Region** EC2 的读取传输免费；真正昂贵的是 **S3 到公网出站流量（约 \$0.09/GB）**、跨 Region 传输以及高频小对象请求（例如每秒数万次 `PUT`/`LIST`）。对外分发务必前置 CloudFront（S3 回源 CloudFront 免费）。

## 应用示例：典型场景与落地配置

### 适用业务场景

企业数据平台需要创建一个完全私有、具备防误删与自动成本沉降能力的生产存储桶：开启全量 Block Public Access、强制 SSE-KMS 加密、启用版本控制，并通过 Lifecycle 规则在 7 天自动清理未完成分片上传、30 天沉降至 Standard-IA、90 天归档至 Glacier Flexible Retrieval，同时清理 90 天前的旧版本。

### 最小可运行 AWS CLI 配置示例

准备生命周期规则文件 `s3-lifecycle.json`：

```json
{
  "Rules": [
    {
      "ID": "abort-stale-multipart-and-tier-logs",
      "Status": "Enabled",
      "Filter": { "Prefix": "logs/" },
      "AbortIncompleteMultipartUpload": { "DaysAfterInitiation": 7 },
      "Transitions": [
        { "Days": 30, "StorageClass": "STANDARD_IA" },
        { "Days": 90, "StorageClass": "GLACIER" }
      ],
      "NoncurrentVersionExpiration": { "NoncurrentDays": 90 },
      "Expiration": { "Days": 365 }
    }
  ]
}
```

执行创建与安全加固命令：

```bash
export REGION="us-east-1"
export BUCKET="myorg-prod-data-lake-123456789012"
export KMS_KEY_ARN="arn:aws:kms:us-east-1:123456789012:key/11112222-3333-4444-5555-666677778888"

# 1. 创建存储桶（非 us-east-1 区域需附加 --create-bucket-configuration LocationConstraint=$REGION）
aws s3api create-bucket --bucket "$BUCKET" --region "$REGION"

# 2. 强制开启全部 4 项 Block Public Access 并禁用 ACL
aws s3api put-public-access-block \
  --bucket "$BUCKET" \
  --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true

aws s3api put-bucket-ownership-controls \
  --bucket "$BUCKET" \
  --ownership-controls 'Rules=[{ObjectOwnership=BucketOwnerEnforced}]'

# 3. 开启版本控制与默认 SSE-KMS 加密（同时启用 BucketKeyEnabled 省 99% KMS 费用）
aws s3api put-bucket-versioning \
  --bucket "$BUCKET" \
  --versioning-configuration Status=Enabled

aws s3api put-bucket-encryption \
  --bucket "$BUCKET" \
  --server-side-encryption-configuration "{
    \"Rules\": [{
      \"ApplyServerSideEncryptionByDefault\": {
        \"SSEAlgorithm\": \"aws:kms\",
        \"KMSMasterKeyID\": \"${KMS_KEY_ARN}\"
      },
      \"BucketKeyEnabled\": true
    }]
  }"

# 4. 挂载生命周期规则（含未完成分片清理与自动冷热沉降）
aws s3api put-bucket-lifecycle-configuration \
  --bucket "$BUCKET" \
  --lifecycle-configuration file://s3-lifecycle.json
```
