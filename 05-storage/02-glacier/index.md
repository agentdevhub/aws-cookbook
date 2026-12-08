---
title: Amazon S3 Glacier（冷数据归档存储）
weight: 20
---

## 基础概念与核心机制

- **官方文档**：[S3 Glacier 存储类主页](https://aws.amazon.com/s3/storage-classes/glacier/) ∙ [S3 归档存储指南](https://docs.aws.amazon.com/AmazonS3/latest/userguide/storage-class-intro.html#sc-glacier) ∙ [独立 Glacier Vault 开发者指南（遗留）](https://docs.aws.amazon.com/amazonglacier/latest/dev/introduction.html) ∙ [FAQ](https://aws.amazon.com/s3/faqs/#glacier) ∙ [定价说明](https://aws.amazon.com/s3/pricing/) ∙ [Glacier Deep Archive 发布说明](https://aws.amazon.com/blogs/aws/new-amazon-s3-storage-class-glacier-deep-archive/)
- **Amazon S3 Glacier** 是 AWS 面向极低访问频次、长期合规留存与灾备归档设计的超低成本存储层级，与 S3 Standard 同样具备跨 ≥3 可用区的 **99.999999999%（11 个 9）** 设计持久性。AWS 从未公开 Glacier 底层所用的具体物理介质（业界普遍推测为低转速高密度冷硬盘阵列或磁带库）。

### 现代 S3 Glacier 存储类 vs 遗留独立 Glacier Vault

{{< callout important "优先使用 S3 Glacier 存储类别，避免新建独立 Glacier Vault" >}}
历史上 **Amazon Glacier** 曾作为独立于 S3 的产品推出，拥有独立的 **Vault（文件库）** 与 **Archive（归档）** 专属 API，使用极为繁琐（例如连列出文件库清单都要异步等待 4 小时，且 Archive 只有系统生成的随机 ID 而无直观文件名）。
如今 AWS 已全面整合为 **Amazon S3 的三档 Glacier 存储类别**，直接复用标准 S3 Bucket、Key 名称、IAM/Bucket Policy、Lifecycle 与 S3 Object Lock。**所有新项目一律使用 S3 Glacier 存储类别**，切勿再直接调用独立的 `glacier` Vault API。
{{< /callout >}}

### 三档 S3 Glacier 存储类与取回（Retrieval）层级对比

{{< table title="Amazon S3 Glacier 三档存储类别与恢复层级对比（美东参考价）" >}}
| 存储类别 | 存储单价（约/TB/月） | 最短计费时长 | 最小计费大小 / 元数据开销 | 取回模式与耗时 | 适用场景 |
|---|---|---|---|---|---|
| **S3 Glacier Instant Retrieval** | \$4.00 | 90 天 | 128 KB 最小对象计费 | **毫秒级实时读取**（无需异步恢复） | 每季度仅读 1–2 次但要求即时响应的医疗影像、新闻素材、历史报表 |
| **S3 Glacier Flexible Retrieval** | \$3.60 | 90 天 | 40 KB 元数据开销[^1] | Expedited（1–5 分钟）、Standard（3–5 小时）、Bulk（5–12 小时，**免费取回**） | 季度/年度审计备份、灾备演练、媒体母带 |
| **S3 Glacier Deep Archive** | **\$0.99**（约 \$1,000/PB/月） | 180 天 | 40 KB 元数据开销[^1] | Standard（12 小时）、Bulk（48 小时） | 7–10 年金融/医疗合规强制留存、替代线下磁带库 |
{{< /table >}}

[^1]: 对象转入 Flexible Retrieval 或 Deep Archive 时，每个对象会额外计费 40 KB 元数据（其中 8 KB 按 S3 Standard 计费以维护 S3 索引，32 KB 按对应 Glacier 层计费）。

## 选型替代与锁定风险

- **Glacier 内部三档选型**：只要偶尔需要秒级打开查看（哪怕一年只读一次，但不能等 3 小时），直接选 **Glacier Instant Retrieval**（仅比 Flexible 贵约 11%，省去所有异步 `RestoreObject` 改造代码）；如果数据按年计几乎不读，直接选 **Deep Archive**（比 Flexible 便宜 72%）。
- **竞品对比**：同类冷归档服务包括 Google Cloud Storage Archive（约 \$1.20/TB/月，但支持毫秒级即时读取无需异步解冻）、Azure Archive Storage（约 \$1.00/TB/月）以及自建线下 LTO 磁带库。
- **锁定评估**：Glacier 最大的锁点不在 API 而在**数据取回成本与时间窗口**：如果要把 500 TB 的 Deep Archive 历史归档迁出 AWS，不仅要支付异步恢复费用，还要承担高昂的公网出站费（或租用 **AWS Snowball Edge** 离线物理导出），迁移预算必须在规划初期纳入考量。

## 实战技巧与最佳实践

- **海量小文件归档前务必先打包（Tar / Zip / Parquet）**：受每个对象 40 KB 固定元数据开销、128 KB 最小计费下限以及按千次计费的归档过渡请求费影响，直接把数百万个几 KB 的小日志或小图沉降到 Glacier 往往**比留在 S3 Standard 更贵**（经典成本测算参考 [Alestic 测算分析](https://alestic.com/2012/12/s3-glacier-costs/)）。正确做法是按小时或按天将小文件合并打包为数十 MB 至数 GB 的 `.tar.zst` 或 Parquet 文件，并维护独立的索引清单后再写入或沉降到 Glacier。
- **大规模离线数据物理寄送**：早期 AWS 支持邮寄普通 USB 或 eSATA 硬盘导入 Glacier（[早期历史方案](https://aws.amazon.com/blogs/aws/send-us-that-data/)），该方式早已全面演进为加固加密的 **AWS Snowball Edge**（单台可用容量最高达 210 TB），可在带宽受限的本地机房离线装入 TB/PB 级归档数据后快递回 AWS 自动入库 S3/Glacier。
- **善用 Glacier Flexible Retrieval 的免费 Bulk 取回**：当需要大批量恢复数据进行年度审计或灾备演练且可接受 5–12 小时等待时，在 `RestoreObject` 中指定 `Tier=Bulk`，该取回层级在 Flexible Retrieval 上**免收按 GB 数据检索费**。
- **用 S3 Intelligent-Tiering 省去手工测算沉降周期**：如果不确定某批数据未来几个月是否会突然被业务回溯读取，直接写入 `S3 Intelligent-Tiering` 并按需开启可选的 Archive / Deep Archive 自动分层，避免手工配置 Lifecycle 后遭遇意外高频取回账单。
- **在 Flexible / Deep Archive 恢复时设定合理的临时副本保留天数**：执行 `RestoreObject` 并非把对象永久转回 S3 Standard，而是生成一份**按 S3 Standard 计费的临时可读副本**，到期后自动释放回纯归档状态。切勿随手填 365 天，通常设置 1–7 天足够下游读取处理。

## 常见坑点、配额与计费限制

{{< callout caution "提前删除（Early Deletion）与小对象过渡费双重陷阱" >}}
1. **最短存储周期违约金**：转入 Glacier Instant / Flexible Retrieval 的对象不满 **90 天** 被删除或覆写，或转入 Deep Archive 不满 **180 天** 被删除或覆写，AWS 会一次性补收剩余天数的完整存储费（例如把日志存进 Deep Archive 10 天后删掉，依然要按 180 天付费）。
2. **高昂的过渡请求费（Lifecycle Transition Fee）**：在 `us-east-1`，将对象通过 Lifecycle 转入 Glacier Flexible Retrieval 收费 \$0.03/千对象，转入 Deep Archive 收费 \$0.05/千对象。如果桶里有 1 亿个 5 KB 的小对象并盲目设置 30 天转 Deep Archive，单是这一次转换动作的请求费就高达 **\$5,000**，而这批数据总容量才 500 GB（放在 S3 Standard 一年总存储费仅约 \$138），永远无法回本！
{{< /callout >}}

- **恢复延迟极慢且不可用于同步请求路径**：Flexible Retrieval 标准恢复需 **3–5 小时**，Deep Archive 标准恢复需 **12 小时**（Bulk 达 48 小时）。任何需要面向终端用户实时打开的文件绝对不要放入这两类归档，应改用 **Glacier Instant Retrieval**。
- **Expedited（1–5 分钟加急）取回存在容量不可用风险**：Flexible Retrieval 的 Expedited 取回在极端高峰期可能返回容量不足错误；若业务对 1–5 分钟加急恢复有硬性 SLA 要求，需要预先购买 **Provisioned Capacity**（预置取回容量单元，按月固定收费），否则应优先选 Instant Retrieval。
- **Deep Archive 不支持 Expedited 取回**：Glacier Deep Archive 仅提供 Standard（12 小时）与 Bulk（48 小时）两档恢复，无法花钱买加急。
- **独立 Glacier Vault 删除必须先清空**：若您维护着历史遗留的独立 Glacier Vault，当 Vault 内仍有 Archive 或最近 24 小时内有过写入时无法直接删除 Vault，必须先异步拉取 Inventory、逐个删完所有 Archive 再删 Vault。

## 应用示例：典型场景与落地配置

### 适用业务场景

合规审计团队需要查询一份 2 年前已自动沉降至 **S3 Glacier Deep Archive** 的年度交易归档包（`archives/2024/tx-bundle-2024.tar.zst`），通过 AWS CLI 发起异步恢复请求（Standard 12 小时层级，临时副本保留 3 天），轮询恢复状态并在就绪后下载校验。

### 最小可运行 AWS CLI 配置示例

```bash
export BUCKET="myorg-prod-compliance-archive"
export KEY="archives/2024/tx-bundle-2024.tar.zst"

# 1. 发起异步恢复请求：Deep Archive 使用 Standard 层级（约 12 小时就绪），临时副本保留 3 天
aws s3api restore-object \
  --bucket "$BUCKET" \
  --key "$KEY" \
  --restore-request '{"Days":3,"GlacierJobParameters":{"Tier":"Standard"}}'

# 2. 检查对象恢复状态（ongoing-request="true" 表示恢复中；变为 "false" 且出现 expiry-date 即已就绪）
aws s3api head-object \
  --bucket "$BUCKET" \
  --key "$KEY" \
  --query "{StorageClass:StorageClass,Restore:Restore}"

# 3. 恢复就绪后即可使用标准 s3 cp 下载临时副本
aws s3 cp "s3://${BUCKET}/${KEY}" ./tx-bundle-2024.tar.zst
```

若希望避免人工轮询，可在桶上配置 `s3:ObjectRestore:Completed` 事件通知，恢复完成瞬间自动投递 SNS 邮件或触发下游 Lambda 处理脚本。
