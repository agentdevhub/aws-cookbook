---
title: 大数据、实时流处理与商业智能服务
weight: 100
part_id: part-integration-data-iot
---

## 章节概览与湖仓一体链路

企业级数据分析在 AWS 上通常沿着「实时采集 -> 缓冲入湖 -> 分布式计算 -> 主题建模 -> 可视化消费」五段链路演进。早期的单体关系型数据库或自建 Hadoop 集群需要团队自行维护集群扩容、存储副本、高可用故障转移与作业调度，运维成本极高。AWS 将这条链路拆解为职责清晰的托管服务组合，允许业务按吞吐规模与延迟要求灵活拼接，构建现代云原生湖仓一体（Lakehouse）与流批一体架构。

{{< figure src="arch-streaming-analytics.svg" caption="实时流采集、数据湖 ETL 与湖仓 BI 全链路架构（Kinesis + Firehose + S3 + EMR + Redshift + QuickSight）" >}}

上图展示了本章五个核心服务在典型生产链路中的协作边界与数据流向：

1. **毫秒级实时采集层（Amazon Kinesis Data Streams）**：承接日志、点击流、交易流水与 IoT 遥测等高频事件，通过 `PutRecords` 写入有序分片（Shard），供 `AWS Lambda` 或 `Amazon Managed Service for Apache Flink` 进行亚秒级实时风控、异常告警与窗口聚合。
2. **零运维缓冲与格式转换层（Amazon Data Firehose）**：作为原 Kinesis Firehose 的演进形态，直接订阅 Kinesis Data Streams 或接收应用写入，在内存中按批次大小与时间窗口完成缓冲、动态分区（Dynamic Partitioning）及 JSON 到列式 `Parquet` / `ORC` 的在线转换，自动落盘至 Amazon S3 数据湖或 `Apache Iceberg` 表，亦可直接投递至 Redshift、OpenSearch 与第三方观测平台。
3. **大规模分布式计算层（Amazon EMR）**：通过 `EMRFS` 直接读写 Amazon S3 数据湖，将计算与存储彻底解耦。借助 `Apache Spark`、`Trino`、`Presto`、`Hive` 或 `Flink` 对 PB 级原始数据进行清洗、关联与特征工程，按需采用 EMR on EC2、EMR on EKS 或 EMR Serverless 形态控制计算成本。
4. **高性能主题数仓层（Amazon Redshift）**：将清洗后的明细与聚合宽表通过并行 `COPY`、Redshift Spectrum 或 Zero-ETL 方式装载至列式数仓（RA3 托管存储节点或 Redshift Serverless），支撑复杂多表关联、高并发交互式 SQL 与历史趋势回溯。
5. **无服务器商业智能层（Amazon QuickSight）**：直连 Redshift、Athena 或 S3 数据湖，利用内置列式内存引擎 `SPICE` 加速高并发仪表盘查询，并结合行级安全（RLS）、嵌入式分析与 `Amazon Q in QuickSight` 自然语言问答向业务方交付洞察。

## 服务定位与选型速查

在设计数据平台时，应先明确延迟目标（毫秒级流处理 vs 分钟级近实时入湖 vs 小时级批处理）与团队运维预算，再决定是否引入重型计算引擎。

{{< table title="第 10 章大数据与实时流服务定位对照表" >}}
| 服务名称 | 核心定位 | 典型延迟 | 计费主导项 | 适用场景 |
|---|---|---|---|---|
| Amazon Kinesis Data Streams | 有序实时数据流消息总线 | 70 ms – 200 ms | Shard 小时数或 On-Demand 吞吐 GB | 实时风控、点击流聚合、多消费者事件分发 |
| Amazon Data Firehose | 零运维托管流式投递与转换 | 60 s – 900 s（可调低至数秒） | 投递数据量（GB）与格式转换量 | 日志入湖 S3/Iceberg、流式装载 Redshift/OpenSearch |
| Amazon EMR | 托管开源大数据计算框架 | 秒级交互至小时级批处理 | EC2/EKS/Serverless 计算资源与 EMR 服务费 | PB 级 Spark ETL、Iceberg/Hudi 湖仓加工、离线建模 |
| Amazon Redshift | 云原生 MPP 列式数据仓库 | 百毫秒至秒级 OLAP | 节点小时（RA3）或 RPU 秒级计费（Serverless） | 企业级数仓、复杂多表 JOIN、Zero-ETL 实时分析 |
| Amazon QuickSight | 无服务器 BI 与嵌入式可视化 | 亚秒级（SPICE 内存加速） | Author/Reader 席位、会话包与 SPICE 存储 | 高并发管理驾驶舱、SaaS 嵌入式报表、自然语言分析 |
{{< /table >}}

{{< callout tip "轻量化数据湖的务实起点" >}}
并非所有团队一上来都需要同时部署 EMR 与 Redshift。如果日增数据量在数十 GB 以内，最精简的云原生方案通常是「Amazon Data Firehose 自动转 Parquet 写入 S3 + AWS Glue Data Catalog 管理元数据 + Amazon Athena 按扫描量即席查询 + Amazon QuickSight 展示」。待 SQL 并发度、多表关联复杂度或自定义分布式算子触及 Athena 瓶颈时，再平滑引入 EMR 或 Redshift。
{{< /callout >}}
