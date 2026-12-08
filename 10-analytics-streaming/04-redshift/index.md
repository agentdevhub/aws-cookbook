---
title: Amazon Redshift（云原生数据仓库）
weight: 40
---

## 基础概念与核心机制

- **官方文档**：[产品主页](https://aws.amazon.com/redshift/) ∙ [开发者指南](https://docs.aws.amazon.com/redshift/latest/dg/) ∙ [集群管理指南](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-clusters.html) ∙ [Zero-ETL 集成指南](https://docs.aws.amazon.com/redshift/latest/mgmt/zero-etl-using.html) ∙ [常见问题 FAQ](https://aws.amazon.com/redshift/faqs/) ∙ [定价说明](https://aws.amazon.com/redshift/pricing/)

**Amazon Redshift** 是 AWS 提供的全托管、大规模并行处理（MPP）、列式存储云原生数据仓库，最初基于 [ParAccel](https://en.wikipedia.org/wiki/ParAccel) 技术构建并对外暴露兼容 [PostgreSQL](https://en.wikipedia.org/wiki/PostgreSQL) 协议的连接接口（JDBC/ODBC/`psql`）。它在企业级 BI 报表、多表复杂关联分析与 PB 级历史趋势回溯领域应用极为广泛。

### 架构演进：Provisioned RA3 节点与 Redshift Serverless

Redshift 集群由一个 **Leader Node（主控节点）** 与若干 **Compute Node（计算节点）** 组成：Leader Node 负责接收客户端 SQL 连接、解析语法、生成分布式执行计划并汇总最终结果；Compute Node 拆分为多个并行的 **Slice（切片）**，分别持有数据分片并并行执行扫描、过滤与聚合。

现代 Redshift 已全面向**存算分离**与**无服务器化**演进：

1. **Provisioned RA3 节点（Redshift Managed Storage，RMS）**：取代了早期存算耦合的 DS2/DC2 机型。RA3 节点使用本地高速 NVMe SSD 作为热数据缓存，并将全量持久化数据自动分层至底层托管的 Amazon S3（RMS），从而允许团队独立扩展计算节点数量与存储容量（按实际使用 GB 计费）。RA3 节点还原生支持 **Multi-AZ 部署**，在两个可用区同步部署计算资源并共享同一终端节点，单 AZ 故障时自动故障转移且实现近似零数据丢失（RPO 趋近于 0）。
2. **Redshift Serverless**：彻底免除集群与节点运维，以 **RPU（Redshift Processing Unit）** 为算力单位按实际查询活跃时间按秒计费，支持根据并发与查询复杂度自动扩缩容，空闲时算力成本归零（仅付托管存储费），非常适合波峰波谷明显的分析业务与研发测试环境。
3. **Redshift Spectrum 与 Lakehouse 查询**：无需先将 S3 数据导入数仓内部表，通过定义 External Schema 即可直接用标准 Redshift SQL 跨 S3 数据湖（Parquet/ORC/Apache Iceberg 表）与 Redshift 本地热表执行联合 `JOIN`，按扫描数据量（\$5/TB）计费。
4. **Zero-ETL 集成**：原生支持从 **Amazon Aurora（MySQL / PostgreSQL）**、**Amazon RDS（MySQL / PostgreSQL / Oracle）** 与 **Amazon DynamoDB** 将线上事务变更在数秒内近实时同步至 Redshift Serverless 或 RA3 集群，免除脆弱的 CDC 与定时 ETL 管道。
5. **Concurrency Scaling（并发扩展）**：当读取查询排队飙升时，自动在后台透明拉起临时只读集群分担突发并发，每个活跃主集群每天附带最长 1 小时的免费并发扩展额度。

## 选型替代与锁定风险

{{< callout important "数据仓库的长期锁定属性" >}}
无论选择哪款数据仓库，一旦围绕其沉淀了数千条存储过程、定制 SQL 方言、ETL 调度脚本与 BI 语义层，迁移成本都会极高，业务往往会被长期锁定。数仓市场本身高度碎片化，选型前务必结合团队的 BI 工具生态、多云战略与运维人力做审慎评估。
{{< /callout >}}

- **主流竞品与替代路径**：
  - **Snowflake / Google BigQuery / Databricks SQL**：在跨云部署、原生半结构化数据体验与湖仓统一治理方面具备极强竞争力；若企业采用多云架构，Snowflake 或基于开放格式（Apache Iceberg）的 Databricks/Trino 方案可显著降低单云锁定。
  - **Amazon Athena**：对于查询频次不高、主要面向 S3 静态归档数据的即席 SQL 分析，Athena 的无服务器按扫描量计费模式比维护常驻 Redshift 集群便宜得多。
  - **ClickHouse / Apache Doris / StarRocks**：如果业务偏向极高并发（数百上千 QPS）的实时明细点查、面向终端用户的实时看板，MPP 离线/准实时数仓 Redshift 并不擅长此类负载，更适合选用实时分析型数据库（OLAP）。
- **BI 生态兼容性**：由于兼容 PostgreSQL 协议，绝大多数主流第三方 BI 工具（Tableau、Power BI、Looker、Metabase、Superset）以及 AWS 原生的 Amazon QuickSight 均原生支持 Redshift。

## 实战技巧与最佳实践

- **认清 PostgreSQL 兼容边界**：尽管 Redshift 对外兼容 PostgreSQL 驱动，但其 SQL 方言与性能特征截然不同。早期 Redshift 仅支持 [有限的原生基础数据类型](https://docs.aws.amazon.com/redshift/latest/dg/c_Supported_data_types.html)（经典版本核心为 12 类原始类型，现已扩展支持半结构化 `SUPER`、`GEOMETRY`、`VARBYTE` 等，但仍有不少 [不支持的 PostgreSQL 数据类型](https://docs.aws.amazon.com/redshift/latest/dg/c_unsupported-postgresql-datatypes.html)）。同时，部分函数[只能在 Leader Node 上执行](https://docs.aws.amazon.com/redshift/latest/dg/c_SQL_functions_leader_node_only.html)，无法下推至计算节点并行化。
- **始终创建自定义参数组**：默认的 Cluster Parameter Group 不允许动态修改参数，建库时应第一时间创建独立的[自定义集群参数组](https://docs.aws.amazon.com/redshift/latest/mgmt/working-with-parameter-groups.html)以管理超时、日志审计与 WLM 策略。
- **科学设计 Distribution Style 与 Sort Key**：列式存储的 Redshift 不提供传统 B-Tree 索引，查询性能高度依赖物理数据分布与排序（参阅官方[数据分布与排序选择指南](https://docs.aws.amazon.com/redshift/latest/dg/c_choosing_dist_sort.html)与[十大性能调优技巧](https://docs.aws.amazon.com/redshift/latest/dg/c-optimizing-query-performance.html)）：
  - **[Distribution Style（分布策略）](https://docs.aws.amazon.com/redshift/latest/dg/c_best-practices-best-dist-key.html)**：包括 **AUTO**（现代默认，由系统按表体积自动在 ALL 与 EVEN/KEY 间切换）、**EVEN**（轮询均匀分布）、**KEY**（按关联键哈希分布，把频繁 `JOIN` 的两张大表按相同列分布在同一切片以消除跨节点网络重分布）以及 **ALL**（将小维表全量复制到每个计算节点，避免关联时的数据搬运）。
  - **[Sort Key（排序键）](https://docs.aws.amazon.com/redshift/latest/dg/c_best-practices-sort-key.html)**：用于借助 Zone Map（块级最小/最大值元数据）跳过无关数据块。分为两类：**Compound Sort Key（复合排序键）** 按列定义顺序排序，最适合查询条件始终命中排序键前缀（例如按时间范围过滤）的场景；**Interleaved Sort Key（交错排序键）** 对排序键中每一列赋予同等权重，适合事先无法预测用户会按哪几个维度组合过滤的即席查询场景（参考 [Interleaved Sorting 实战示例](https://aws.amazon.com/blogs/aws/quickly-filter-data-in-amazon-redshift-using-interleaved-sorting/)），但其 `VACUUM REINDEX` 维护开销显著高于复合键。
- **利用 `COPY` 自动列压缩与合理初始样本量**：Redshift 提供多种[磁盘列压缩编码](https://docs.aws.amazon.com/redshift/latest/dg/t_Compressing_data_on_disk.html)（如 `AZ64`、`ZSTD`、`LZO`）。AWS 强烈建议在通过 [`COPY`](https://docs.aws.amazon.com/redshift/latest/dg/r_COPY.html) 从 S3 并行装载数据时启用[自动压缩分析](https://docs.aws.amazon.com/redshift/latest/dg/c_Loading_tables_auto_compress.html)。需注意自动压缩**仅在对空表首次 `COPY` 时生效**，因此首次导入批次的数据量应足够具备代表性（默认采样前 100,000 行）。
- **精细化执行 `VACUUM` 与 `ANALYZE`**：虽然现代 Redshift 已引入后台自动 `VACUUM DELETE/SORT`、`AUTO ANALYZE` 与自动表优化（ATO），但在高频大批次 `DELETE`/`UPDATE` 后，仍需监控表的未排序比例与膨胀空间并针对性执行 [`VACUUM`](https://docs.aws.amazon.com/redshift/latest/dg/t_Reclaiming_storage_space202.html)（[`VACUUM` 命令参考](https://docs.aws.amazon.com/redshift/latest/dg/r_VACUUM_command.html)）与 [`ANALYZE`](https://docs.aws.amazon.com/redshift/latest/dg/r_ANALYZE.html)。**切忌对整个集群盲目执行全库 `VACUUM` 或 `ANALYZE`**，逐表检查会浪费大量 I/O 与算力；应借助官方开源工具集 [Amazon Redshift Utils](https://github.com/awslabs/amazon-redshift-utils) 中的 [Analyze & Vacuum Schema Utility](https://github.com/awslabs/amazon-redshift-utils/tree/master/src/AnalyzeVacuumUtility) 仅对达到阈值的表执行维护（其 README 中也直接给出了筛选待维护表的诊断 SQL）。

## 常见坑点、配额与计费限制

{{< callout warning "并发瓶颈、Leader Node 单点与事务串行化" >}}
- **高并发查询扩展限制**：单个 Redshift 集群擅长重型复杂分析查询，但本身不适合像 OLTP 数据库那样直接承载数百上千并发的短查询。面对高并发读取负载，必须启用 **Concurrency Scaling**，或结合 **Redshift Data Sharing** 将数据零拷贝共享给多个独立读取集群（早期则需通过跨集群复制或分片解决）。
- **Leader Node 瓶颈与单点风险**：所有客户端通信、SQL 编译与结果汇总都经过 Leader Node。部分无法下推的计算阶段（以及最终大结果集排序输出）会在 Leader Node 上成为性能瓶颈；在传统单 AZ 集群中，Leader Node 故障也会导致短暂服务中断。
- **昂贵的集群级串行提交（Commit）**：Redshift 的事务 `COMMIT` 操作在集群级别是串行化且开销高昂的。切忌逐行 `INSERT` 或频繁提交零散小事务，务必通过 S3 批量 `COPY`，并将多个变更操作（`COPY`/`INSERT`/`UPDATE`）合并到同一个事务块中统一提交。
{{< /callout >}}

{{< callout caution "海量小表磁盘浪费、约束不强制与排序键压缩陷阱" >}}
- **最小块占用导致小表极度浪费空间**：Redshift 按列以 1 MB 块为单位在每个 Slice 上分配磁盘空间，一张表的最小磁盘占用（MB）约为 `nodes × slices/node × columns`。例如在 16 节点集群上，一张仅有 20 列的**空表**也会直接占用 640 MB 空间。切勿在 Redshift 中堆砌成千上万张碎片小表或高频创建临时宽表。
- **主键、外键与唯一约束仅作优化器参考**：Redshift 中的 `PRIMARY KEY`、`FOREIGN KEY` 与 `UNIQUE` 约束**仅用于查询优化器生成执行计划，不会在写入时强制校验**（只有 `NOT NULL` 约束会被严格强制执行，详见[约束定义文档](https://docs.aws.amazon.com/redshift/latest/dg/t_Defining_constraints.html)）。如果在 ETL 阶段未做好去重，表内完全可能出现重复主键。
- **对排序键启用压缩会严重拖慢扫描性能**：对 Sort Key 列（尤其是第一排序列）应用高压缩率编码会导致 Zone Map 块范围过滤效率下降与额外解压开销（详见[星型模型与排序键优化博客](https://aws.amazon.com/blogs/big-data/optimizing-for-star-schemas-and-interleaved-sorting-on-amazon-redshift/)）。若涉及 Sort Key 的范围查询缓慢，应将第一排序列的压缩编码设为 `RAW`（不压缩）。
{{< /callout >}}

- **写入装载期间拖累查询性能**：大规模数据装载（`COPY`）与复杂分析查询争抢同一批计算与 I/O 资源时，查询延迟会明显恶化。可通过配置 [WLM（Workload Management，工作负载管理）](https://docs.aws.amazon.com/redshift/latest/dg/c_workload_mngmt_classification.html)（现代推荐使用 Auto WLM + 查询优先级）隔离 ETL 队列与 BI 查询队列；对 SLA 要求极高的读业务，可利用 **Data Sharing** 读写分离（早期做法是维护双集群并在装载后切换端点）。
- **谨慎调整集群规模（Resize）**：早期 Classic Resize 直接调整线上集群节点数可能耗时数小时且极少数情况下会卡死导致集群不可用，最稳妥的做法是从快照恢复出新集群并完成切换；现代 RA3 集群虽提供分钟级的 **Elastic Resize**，但跨大幅度节点倍数变更或核心生产变更前，依然建议先拍快照并在非高峰期操作。
- **单可用区历史限制与多可用区前提**：传统 Redshift 集群仅支持单可用区部署，早期实现多可用区容灾必须依赖 Kinesis 双写等复杂架构（参阅[早期构建多 AZ/跨 Region Redshift 指南](https://blogs.aws.amazon.com/bigdata/post/Tx13ZDHZANSX9UX/Building-Multi-AZ-or-Multi-Region-Amazon-Redshift-Clusters)）。如今只有 **RA3 Provisioned 集群**原生支持 Multi-AZ 部署，旧机型与部分区域仍需依赖跨区快照复制容灾。
- **保留关键字与不支持的 PostgreSQL 函数**：Redshift 存在许多 PostgreSQL 中没有的[保留关键字](https://docs.aws.amazon.com/redshift/latest/dg/r_pg_keywords.html)（例如用于[增量编码](https://docs.aws.amazon.com/redshift/latest/dg/c_Delta_encoding.html)的 `DELTA`），以及大量[不支持的 PostgreSQL 日期时间与聚合函数](https://docs.aws.amazon.com/redshift/latest/dg/c_unsupported-postgresql-functions.html)，迁移现有 PostgreSQL SQL 时务必逐条核验。
- **修改 Sort Key / Dist Key 的历史限制与重分布成本**：在早期 Redshift 中表创建后无法直接更改[排序键](https://docs.aws.amazon.com/redshift/latest/dg/t_Sorting_data.html)或分布键，只能新建目标表并执行 `INSERT INTO new_table SELECT * FROM old_table`，且该操作要求集群剩余可用磁盘空间**至少达到原表体积的两倍**（因为数据会先落盘再写入新表，详情参考[大表变更 Dist/Sort Key 实战](https://www.periscopedata.com/blog/changing-dist-and-sort-keys-in-redshift.html)）。虽然现代 Redshift 已支持 `ALTER TABLE ... ALTER SORTKEY / DISTSTYLE`，但底层仍会触发全表后台数据重分布与大量 I/O，超大核心表建表时依然应一次规划到位。

## 应用示例：典型场景与落地配置

**适用业务场景**：电商数仓采用 **Redshift Serverless**（低谷不计费），通过 S3 数据湖上的 Parquet 明细并行 `COPY` 装载核心订单宽表，同时通过 **Redshift Spectrum** 挂载 Glue Data Catalog 中的历史冷数据归档表，实现冷热数据一条 SQL 联合分析。

### 建表 DDL 与从 S3 并行 `COPY`（采用最佳分布键、排序键与 `RAW` 编码）

```sql
-- 1. 建表：按 user_id 作为 DISTKEY 便于与用户维表本地 JOIN；
--    按 order_ts 作为复合排序键首列且显式设为 RAW（不压缩）以保证 Zone Map 扫描速度
CREATE TABLE analytics.fact_orders (
    order_id      VARCHAR(64)    NOT NULL ENCODE ZSTD,
    user_id       BIGINT         NOT NULL ENCODE AZ64,
    sku           VARCHAR(32)    NOT NULL ENCODE ZSTD,
    amount_cents  BIGINT         NOT NULL ENCODE AZ64,
    order_status  VARCHAR(16)    NOT NULL ENCODE BYTEDICT,
    order_ts      TIMESTAMP      NOT NULL ENCODE RAW
)
DISTSTYLE KEY
DISTKEY (user_id)
COMPOUND SORTKEY (order_ts, user_id);

-- 2. 使用单个事务块批量从 S3 Parquet 文件并行 COPY，减少昂贵的 Commit 次数
BEGIN TRANSACTION;

COPY analytics.fact_orders
FROM 's3://corp-datalake-prod/orders/dt=2026-12-07/'
IAM_ROLE 'arn:aws:iam::123456789012:role/RedshiftS3ReadRole'
FORMAT AS PARQUET;

COMMIT;

-- 3. 挂载 Glue Data Catalog 外部 Schema，借助 Redshift Spectrum 直查 S3 历史冷数据
CREATE EXTERNAL SCHEMA spectrum_lake
FROM DATA CATALOG
DATABASE 'analytics_db'
IAM_ROLE 'arn:aws:iam::123456789012:role/RedshiftSpectrumRole'
CREATE EXTERNAL DATABASE IF NOT EXISTS;

-- 4. 联合查询 Redshift 本地热订单表与 S3 数据湖中的点击流表
SELECT
    o.sku,
    COUNT(DISTINCT o.order_id) AS paid_orders,
    COUNT(DISTINCT c.user_id)  AS unique_viewers
FROM analytics.fact_orders AS o
LEFT JOIN spectrum_lake.clickstream_curated AS c
    ON o.user_id = c.user_id AND o.sku = c.sku
WHERE o.order_ts >= DATEADD(day, -7, CURRENT_DATE)
GROUP BY o.sku
ORDER BY paid_orders DESC
LIMIT 20;
```

### 使用 AWS CLI 创建 Redshift Serverless 命名空间与工作组

```bash
# 创建存储命名空间（Namespace）
aws redshift-serverless create-namespace \
  --namespace-name analytics-prod-ns \
  --db-name analytics \
  --admin-username admin \
  --manage-admin-password \
  --iam-roles "arn:aws:iam::123456789012:role/RedshiftS3ReadRole"

# 创建计算工作组（Workgroup），基线 32 RPU，最大弹性 128 RPU
aws redshift-serverless create-workgroup \
  --workgroup-name analytics-prod-wg \
  --namespace-name analytics-prod-ns \
  --base-capacity 32 \
  --max-capacity 128 \
  --subnet-ids subnet-0aaa1111 subnet-0bbb2222 subnet-0ccc3333 \
  --security-group-ids sg-0123456789abcdef0 \
  --no-publicly-accessible
```
