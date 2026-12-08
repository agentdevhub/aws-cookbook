---
title: Amazon Data Firehose（原 Kinesis Firehose）
weight: 20
---

## 基础概念与核心机制

- **官方文档**：[产品主页](https://aws.amazon.com/firehose/) ∙ [开发者指南](https://docs.aws.amazon.com/firehose/latest/dev/what-is-this-service.html) ∙ [动态分区指南](https://docs.aws.amazon.com/firehose/latest/dev/dynamic-partitioning.html) ∙ [Apache Iceberg 投递指南](https://docs.aws.amazon.com/firehose/latest/dev/apache-iceberg-delivery.html) ∙ [定价说明](https://aws.amazon.com/firehose/pricing/)

{{< callout note "官方更名说明（2024 年 2 月）" >}}
2024 年 2 月 9 日，AWS 将原 **Amazon Kinesis Data Firehose** 正式更名为 **Amazon Data Firehose**，以体现其不再局限于 Kinesis 家族、而是面向 S3 数据湖、Apache Iceberg 表、Redshift、OpenSearch、Snowflake 及第三方 SaaS 平台的通用无服务器流式投递服务。CLI 命令命名空间与 IAM 权限前缀仍保持 `firehose` 不变。
{{< /callout >}}

**Amazon Data Firehose** 是完全无服务器（Serverless）、免运维的近实时流式数据采集、转换与投递服务。与需要管理分片与消费者的 Kinesis Data Streams 不同，Data Firehose 不暴露底层基础设施，能够根据入站流量全自动扩缩容，并按配置条件将流式数据批量打包后可靠写入目标存储或分析系统。

### 支持的数据源、转换管道与目标端

Data Firehose 的核心架构由**数据接入（Source）**、**在线处理（Transformation & Conversion）** 与**目标投递（Destination）** 三段构成：

1. **数据源（Source）**：
   - `Direct PUT`：应用直接调用 `PutRecord` / `PutRecordBatch` API，或通过 CloudWatch Logs、EventBridge、IoT Rules Engine 推送。
   - `Amazon Kinesis Data Streams`：直接以 Kinesis 数据流作为上游，零代码将毫秒级事件流异步归档至数据湖或数仓。
   - `Amazon MSK`：直接消费托管 Apache Kafka 主题数据并投递至下游。
2. **内存缓冲与在线处理**：
   - **缓冲控制（Buffering Hints）**：在内存中同时按**缓冲大小（Buffer Size，1 MB–128 MB）** 与**缓冲时间窗口（Buffer Interval，0 秒–900 秒，视目标端而定）** 触发落盘，先达到任一条件即刷新输出，天然消除直接写 S3 产生的海量小文件问题。
   - **Lambda 在线转换**：可选绑定 AWS Lambda 函数对批次记录执行清洗、脱敏、字段补齐、过滤或拆分。
   - **列式格式转换**：在写入 S3 前，基于 AWS Glue Data Catalog 中的表结构定义，直接将原始 JSON 记录无服务器转换为 **Apache Parquet** 或 **Apache ORC** 列式格式并启用 Snappy/GZIP 压缩，大幅削减下游 Athena/EMR/Redshift 的扫描成本。
   - **动态分区（Dynamic Partitioning）**：基于记录内的 JSON 字段（借助内置 JQ 表达式或 Lambda 元数据提取），在投递时自动将数据路由至不同的 S3 分区前缀（如 `events/year=2026/month=12/day=07/tenant=alpha/`），无需额外的定时 ETL 搬运作业。
3. **目标端（Destination）**：
   - **Amazon S3** 与 **Apache Iceberg Tables**：支持直接流式写入 S3，或直接将增量变更（含 Insert/Update/Delete）写入托管在 S3 上的 **Apache Iceberg** 开放表格式（基于 AWS Glue Data Catalog）。
   - **Amazon Redshift**：先将缓冲文件写入中间 S3 桶，再由 Firehose 自动向 Redshift 发起 `COPY` 命令完成批量装载。
   - **Amazon OpenSearch Service / OpenSearch Serverless**：直接将日志与指标文档索引入搜索集群。
   - **第三方分析与观测平台**：原生支持 Snowflake、Splunk、Datadog、New Relic、MongoDB Cloud 以及遵循 Firehose 协议的自定义 HTTP Endpoint。

## 选型替代与锁定风险

- **与 Kinesis Data Streams 对比**：Data Firehose 不支持多消费者独立消费，也不支持历史消息重放，且存在秒级至分钟级的缓冲延迟；但它免除了分片容量规划与消费者运维。经典组合是「Kinesis Data Streams 承接实时多路消费 + 挂载一个 Data Firehose 负责免运维入湖归档」。
- **与自建 Logstash / Fluent Bit / Kafka Connect 对比**：在 EC2 或 EKS 上运行 Fluent Bit、Vector 或 Kafka Connect 具备跨云可移植性，但在高吞吐场景下需要自行维护进程稳定性、磁盘缓冲与背压机制。Data Firehose 虽然属于 AWS 专有投递管道，但由于最终落盘对象是标准的 S3 Parquet/ORC 或开放的 Apache Iceberg 表，**数据层几乎不存在锁定风险**，迁移时只需替换写入采集器即可。
- **与 Amazon S3 直接写入对比**：高并发应用若直接对 S3 发起单条 `PutObject`，不仅会产生高昂的 S3 `PUT` 请求费，还会制造数百万个 KB 级小文件，导致下游 Athena/Spark 查询严重退化。Data Firehose 是解决流式小文件问题的标准缓冲层。

## 实战技巧与最佳实践

- **合理权衡缓冲大小与延迟**：若下游是面向离线分析或即席查询的 S3 数据湖（Athena/EMR/Redshift Spectrum），建议将 `BufferSizeInMBs` 调高至 **64 MB–128 MB**、`BufferIntervalInSeconds` 设为 **300 秒–900 秒**，以生成体积适中（压缩后约 64 MB–256 MB）的 Parquet 文件，这是列式分析引擎性能最优的文件粒度。只有在需要近实时监控日志的场景（如 OpenSearch 检索）才应将时间窗口缩短至 60 秒或更低。
- **启用动态分区时同时配置多记录解聚与换行符**：当生产端通过 KPL 聚合多条记录，或直接批量写入 JSON 时，在开启 S3 动态分区前务必勾选 **New line delimiter（自动追加换行符）** 或 **Multi-record deaggregation**，否则多个 JSON 对象粘连在同一行会导致 Athena/Glue 解析报错。
- **始终配置源数据备份与错误输出前缀**：启用 Lambda 转换或 Parquet 格式转换时，强烈建议配置 `ErrorOutputPrefix`（如 `errors/!{firehose:error-output-type}/year=!{timestamp:yyyy}/`）并按需开启 `S3BackupMode=Enabled`（保留一份原始 JSON）。一旦上游业务变更字段类型导致 Schema 校验失败，失败记录会隔离到独立错误前缀，不会丢弃数据也不会阻塞正常记录投递。
- **投递至 Redshift 时优化中间 S3 生命周期**：Firehose 投递 Redshift 必须经过中间 S3 桶，但 Firehose 不会自动删除已 `COPY` 完成的中间文件。务必为该中间 S3 桶配置生命周期规则（例如 7 天后过期删除），避免重复支付存储费。
- **利用 Apache Iceberg 投递替代繁重的微批 ETL**：针对需要按主键更新（Upsert）或 GDPR 删除的流式入湖场景，可直接将 Firehose 目标设为 Apache Iceberg Tables，省去维护 Spark Streaming 或 Glue Streaming 作业的成本。

## 常见坑点、配额与计费限制

{{< callout warning "投递至 Elasticsearch / OpenSearch 禁止包含 `_id` 字段" >}}
将 Data Firehose 投递至 Amazon OpenSearch Service（原 Elasticsearch Service）时，**JSON 文档内绝对不能包含 `_id` 属性**。如果原始 JSON 中带有 `_id` 字段，Firehose 不会尝试投递这些文档，而且默认**不会记录任何明确报错**，极易造成隐蔽的数据静默丢失。若上游日志自带 `_id` 字段，必须在进入 Firehose 前将其重命名（如 `doc_id`），或挂载 Lambda 在线转换函数将其剔除。
{{< /callout >}}

- **隐性小文件与动态分区内存上限**：开启 S3 动态分区后，Firehose 会在内存缓冲期内同时维护多个活跃分区（默认每个投递流支持最多 500 个活跃分区，可提工单扩展）。如果分区键基数过高（例如按 `user_id` 或秒级时间戳分区），会迅速触发活跃分区上限导致数据写入失败或退化为海量小文件。动态分区键应严格控制在低中基数维度（如 `tenant_id`、`event_type`、年/月/日/小时）。
- **Lambda 在线转换的 6 MB 同步负载限制**：Firehose 同步调用 Lambda 进行数据转换时，Lambda 的单次请求和响应载荷上限均为 **6 MB**。如果 Firehose 缓冲批次过大，或 Lambda 转换后数据体积膨胀（例如补充了大量字段）超过 6 MB，整批调用会失败并重试。建议在配置 Lambda 转换时将 Firehose 转换缓冲大小限制在 **1 MB–3 MB** 以内。
- **至少一次投递语义（At-least-once）**：在网络超时或下游响应缓慢时，Firehose 会自动重试投递，因此目标端（S3/Redshift/OpenSearch）可能出现少量重复记录。数仓层或下游 ETL 需要基于唯一事件 ID 执行去重。
- **计费叠加项容易被忽视**：Data Firehose 的基础计费按摄取数据量阶梯计费（以 `us-east-1` 为例，前 500 TB/月约 \$0.029/GB，每条记录向上取整至 **5 KB** 增量，因此高频发送 200 字节小记录会放大数倍账单）。此外，**格式转换（JSON 转 Parquet/ORC）**、**动态分区**、**VPC 投递**以及 **Apache Iceberg 投递**均会产生额外单价费用，再加上挂载 Lambda 转换的调用费与中间 S3 存储费，预算评估时必须综合核算。

## 应用示例：典型场景与落地配置

**适用业务场景**：将上游 Kinesis Data Streams（`clickstream-prod`）中的 JSON 点击流实时缓冲，按事件类型与日期做动态分区，在线转换为 Snappy 压缩的 Apache Parquet 格式，直接写入 S3 数据湖供 Athena 和 EMR 查询，并将转换失败的脏数据隔离到 `errors/` 前缀。

### 使用 AWS CLI 创建带 Parquet 转换与动态分区的投递流

先准备配置 JSON 文件 `firehose-s3-parquet.json`（假设已在 AWS Glue Data Catalog 中创建 `analytics_db.clickstream_raw` 表，且已配置授予 Firehose 读写 S3、Kinesis 与 Glue 权限的 IAM Role）：

```json
{
  "DeliveryStreamName": "clickstream-to-s3-parquet",
  "DeliveryStreamType": "KinesisStreamAsSource",
  "KinesisStreamSourceConfiguration": {
    "KinesisStreamARN": "arn:aws:kinesis:us-east-1:123456789012:stream/clickstream-prod",
    "RoleARN": "arn:aws:iam::123456789012:role/FirehoseDeliveryRole"
  },
  "ExtendedS3DestinationConfiguration": {
    "RoleARN": "arn:aws:iam::123456789012:role/FirehoseDeliveryRole",
    "BucketARN": "arn:aws:s3:::corp-datalake-prod",
    "Prefix": "clickstream/event_type=!{partitionKeyFromQuery:event}/dt=!{timestamp:yyyy-MM-dd}/",
    "ErrorOutputPrefix": "errors/clickstream/!{firehose:error-output-type}/dt=!{timestamp:yyyy-MM-dd}/",
    "BufferingHints": {
      "SizeInMBs": 64,
      "IntervalInSeconds": 300
    },
    "CompressionFormat": "UNCOMPRESSED",
    "DynamicPartitioningConfiguration": {
      "Enabled": true,
      "RetryOptions": {
        "DurationInSeconds": 300
      }
    },
    "ProcessingConfiguration": {
      "Enabled": true,
      "Processors": [
        {
          "Type": "MetadataExtraction",
          "Parameters": [
            { "ParameterName": "MetadataExtractionQuery", "ParameterValue": "{event:.event}" },
            { "ParameterName": "JsonParsingEngine", "ParameterValue": "JQ-1.6" }
          ]
        }
      ]
    },
    "DataFormatConversionConfiguration": {
      "Enabled": true,
      "SchemaConfiguration": {
        "RoleARN": "arn:aws:iam::123456789012:role/FirehoseDeliveryRole",
        "DatabaseName": "analytics_db",
        "TableName": "clickstream_raw",
        "Region": "us-east-1",
        "VersionId": "LATEST"
      },
      "InputFormatConfiguration": {
        "Deserializer": { "OpenXJsonSerDe": {} }
      },
      "OutputFormatConfiguration": {
        "Serializer": {
          "ParquetSerDe": { "Compression": "SNAPPY" }
        }
      }
    }
  }
}
```

执行创建命令（注意启用 Parquet 转换时外层 `CompressionFormat` 必须保持 `UNCOMPRESSED`，压缩交由 `ParquetSerDe` 内部的 `SNAPPY` 处理）：

```bash
aws firehose create-delivery-stream \
  --cli-input-json file://firehose-s3-parquet.json

# 检查投递流状态
aws firehose describe-delivery-stream \
  --delivery-stream-name clickstream-to-s3-parquet \
  --query 'DeliveryStreamDescription.DeliveryStreamStatus'
```
