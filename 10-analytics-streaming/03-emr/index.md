---
title: Amazon EMR（托管大数据计算框架）
weight: 30
---

## 基础概念与核心机制

- **官方文档**：[产品主页](https://aws.amazon.com/emr/) ∙ [版本发布指南](https://docs.aws.amazon.com/emr/latest/ReleaseGuide/emr-release-components.html) ∙ [管理指南](https://docs.aws.amazon.com/emr/latest/ManagementGuide/emr-what-is-emr.html) ∙ [EMR Serverless 指南](https://docs.aws.amazon.com/emr/latest/EMR-Serverless-UserGuide/emr-serverless.html) ∙ [常见问题 FAQ](https://aws.amazon.com/emr/faqs/) ∙ [定价说明](https://aws.amazon.com/emr/pricing/)

**Amazon EMR**（早期全称为 Elastic MapReduce，如今早已超越传统的 MapReduce 范式）是 AWS 提供的托管开源大数据计算平台，支持一键部署和运行 **[Apache Spark](https://en.wikipedia.org/wiki/Apache_Spark)**、**[Apache Hadoop](https://en.wikipedia.org/wiki/Apache_Hadoop)**、**[Apache HBase](https://en.wikipedia.org/wiki/Apache_HBase)**、**Apache Hive**、**Trino / Presto**、**Apache Flink** 以及开放湖仓表格式（**Apache Iceberg**、**Apache Hudi**、**Delta Lake**），大幅降低企业自行搭建、调优与升级分布式计算集群的运维成本。

### 存储与计算解耦：EMRFS 与 S3 数据湖

在传统本地 Hadoop 架构中，数据持久化在集群节点的本地 HDFS 上，导致集群无法随意关闭，存储扩容被迫绑定计算扩容。EMR 通过 **EMRFS（EMR File System）** 原生对接 Amazon S3，允许 Spark/Hive/Trino 作业直接以 `s3://` 路径读写 S3 对象存储：

- **瞬时集群（Transient Cluster）模式**：原始数据与计算结果全部保存在 S3 中，EMR 集群仅在定时批处理作业启动时拉起，作业完成后立即销毁，彻底消除闲置算力账单。
- **强一致性红利**：自 Amazon S3 全面实现强读后写一致性后，早期 EMR 为了弥补 S3 最终一致性而引入的 EMRFS Consistent View（依赖额外 DynamoDB 表追踪元数据）已不再必需，架构进一步简化。

### 三种部署形态对比

现代 Amazon EMR 已演进出三种部署架构，覆盖从深度定制集群到全托管无服务器计算的各类需求：

{{< table title="Amazon EMR 三种部署形态对比" >}}
| 部署形态 | 底层算力 | 运维控制度 | 启动耗时 | 核心适用场景 |
|---|---|---|---|---|
| **EMR on EC2** | 专属 EC2 实例（Master / Core / Task） | 最高（支持自定义 AMI、Bootstrap 脚本、HDFS、HBase） | 数分钟 | 长期运行集群、需要本地 NVMe 临时盘/HDFS、深度自定义内核与依赖 |
| **EMR on EKS** | 共享 Amazon EKS Kubernetes 集群 | 中（与容器平台统一运维与镜像管理） | 秒级至分钟级 | 已有成熟 EKS 底座，希望多版本 Spark 作业共享容器资源池 |
| **EMR Serverless** | 全托管无服务器 Worker 池 | 最低（零集群/节点运维，按作业自动扩缩容） | 数秒级（配合预初始化容量） | 突发或定时 Spark / Hive ETL，不希望操心集群尺寸与节点补丁 |
{{< /table >}}

在经典的 **EMR on EC2** 架构中，节点分为三类角色：
- **Master 节点**：运行 YARN ResourceManager、HDFS NameNode 与 Spark History Server 等主控进程，生产高可用集群可配置 3 台 Master 节点。
- **Core 节点**：既运行计算任务，又承载 HDFS 数据块存储，缩容可能触发数据块重平衡甚至丢失风险，适合使用按需实例（On-Demand）或 Savings Plans。
- **Task 节点**：纯无状态计算节点，不存放 HDFS 数据，极其适合使用 **EC2 Spot 实例** 并结合 **Instance Fleets（实例车队）** 混配多种机型，大幅压缩计算费用。

## 选型替代与锁定风险

- **开源内核与云上工具链的权衡**：EMR 的底层计算引擎（Spark、Trino、Hive、Iceberg 等）完全基于开源技术，原则上可以直接迁移到自建集群或其他云厂商的托管集群（如 GCP Dataproc、Azure HDInsight 或 Databricks）。然而，围绕 EMR 构建的作业编排工作流（如 Step Functions 集成、EMR Steps API、Bootstrap Actions、AWS Glue Data Catalog 联动与 IAM 细粒度权限控制）具有较强的 AWS 生态耦合性，整体迁移并非零成本。
- **与 AWS Glue / Amazon Athena / Databricks 对比**：
  - 若业务以纯 SQL 交互式查询 S3 数据湖为主，优先使用 **Amazon Athena**（零集群、按扫描量计费）。
  - 若是中小规模 PySpark ETL 且希望尽量少调优基础设施，可对比 **AWS Glue** 与 **EMR Serverless**（EMR Serverless 通常在长时高并发 Spark 任务中具备更优的性价比与细粒度资源配置）。
  - 若需要统一的企业级数据科学、MLOps 与协作 Notebook 体验，可评估第三方商业方案 **Databricks on AWS**（历史上也曾有如 Qubole 等托管调优服务，但行业重心现已转向 Databricks 与云原生 Serverless 引擎）。

## 实战技巧与最佳实践

- **严查 EMR 版本与组件矩阵**：EMR 每个发行版（如 `emr-7.x`）都打包了特定版本的 Spark、Hadoop、Hive、Trino 与 Iceberg 组件。升级或开发作业前，务必查阅官方文档中的 [EMR 发行版组件对照表](https://docs.aws.amazon.com/emr/latest/ReleaseGuide/emr-release-components.html)，避免因 Scala/Python/Hadoop 依赖版本不匹配导致运行时异常。
- **小数据量切忌盲目上分布式集群**：开箱即用的 EMR 与 Hadoop 存在显著的集群启动、JVM 初始化与分布式 Shuffle 开销。如果待处理数据集仅在几十 GB 以内且单机内存/磁盘足以容纳，使用一台高配 EC2 实例配合 UNIX 命令行工具、DuckDB 或 Polars 处理往往快出几个数量级且成本低得多（经典工程案例可参考 [Command-line Tools can be 235x Faster than your Hadoop Cluster](https://adamdrake.com/command-line-tools-can-be-235x-faster-than-your-hadoop-cluster.html)）。
- **善用 Spot Instance Fleets 与 Managed Scaling**：在 EMR on EC2 上，为 Task 节点配置多机型（例如 `r6g`、`r6i`、`r7g`、`m6g`）的 **Instance Fleets** 并使用 Spot 竞价策略（Allocation Strategy 设为 `price-capacity-optimized`），通常可节省 60%–80% 的计算费用；同时开启 **EMR Managed Scaling**，让平台根据 YARN 内存和容器等待队列自动增减节点。
- **合理利用高性价比硬件与本地临时盘**：Spark 大规模 Shuffle 极度依赖磁盘 I/O 与网络带宽，优先选择自带高速本地 NVMe SSD 的 Graviton 实例（如 `r6gd`、`m6gd`、`c6gd`）存放临时 Shuffle 数据，既能降低 EBS 卷开销，又能显著缩短作业耗时。
- **历史 Python 作业与现代开发工具**：早期 Python 开发者常使用 Yelp 开源的 [mrjob](https://github.com/Yelp/mrjob) 在 EMR 上编写 MapReduce 任务；在现代生产实践中，除非维护遗留作业，否则应全面转向 **PySpark（Spark DataFrame / Spark SQL）** 配合 AWS Glue Data Catalog，获得比 MapReduce 高一个数量级的执行性能与内存计算优势。

## 常见坑点、配额与计费限制

{{< callout caution "挂起作业与“双重计费”账单陷阱" >}}
EMR 集群涉及大量计算实例，一旦作业因数据倾斜死循环或代码逻辑 Bug 挂起，账单会迅速飙升。务必为瞬时集群设置 `AutoTerminationPolicy`（空闲自动销毁）并配置 CloudWatch 账单告警。早期关于 [EMR 降本策略的官方博客](https://aws.amazon.com/blogs/big-data/strategies-for-reducing-your-amazon-emr-costs/) 中许多思路至今有效（且如今 EC2 与 EMR 均已支持按秒计费，最低 1 分钟）。

此外，必须警惕 **“双重计费（Double-dipping）”与 S3 日志请求费陷阱**：使用 EMR on EC2 时，你不仅要同时支付 **EC2 实例费 + EMR 托管服务附加费**，若开启了集群日志同步至 S3（`LogUri`），EMR 会周期性将成千上万个微小的任务日志文件通过 S3 `PUT` 请求上传至 S3。在大规模作业下，按 [S3 标准请求单价](https://aws.amazon.com/s3/pricing/) 计费的 `PUT` 请求费用很容易累积到数千美元，且经典 EMR 历史上不支持直接复用原生 YARN 日志聚合特性来消除该同步机制。生产中应开启集群内日志聚合、调大 S3 同步间隔或仅在排障集群开启细粒度 Debug 日志，并为日志桶配置自动过期策略。
{{< /callout >}}

- **EMR 性能调优门槛高**：分布式 Spark/Hadoop 作业的默认配置极少是生产最优解，常面临数据倾斜（Skew）、小文件泛滥（Small Files）、Executor OOM 崩溃与 GC 停顿等问题。必须借助 Spark UI、EMR 托管的 Persistent Application UI 以及开启 Spark 3 的 **Adaptive Query Execution（AQE，自适应查询执行）** 持续观测与调优。
- **单可用区部署限制**：单个 EMR on EC2 集群只能运行在单个可用区（AZ）内的指定子网中，以保证节点间 Shuffle 的最低网络延迟并避免跨 AZ 流量费（\$0.01/GB 双向）。如果需要跨可用区容灾，应通过基础设施即代码在备用 AZ 快速拉起新集群读取同一份 S3 数据湖。
- **EMR Serverless 冷启动与预初始化权衡**：EMR Serverless 默认按需拉起 Worker 会有数十秒冷启动延迟；虽然可以配置 Pre-initialized Capacity（预初始化容量）实现秒级启动，但预留容量即便无作业运行也会持续按秒计费，低频批处理作业切勿盲目配置过高的预留基线。

## 应用示例：典型场景与落地配置

**适用业务场景**：每天凌晨对 S3 数据湖中新增的原始 Parquet 点击流（按日分区）执行 Spark ETL，过滤爬虫流量、关联商品维表并写入 **Apache Iceberg** 宽表供下游 Redshift 与 QuickSight 消费。选用 **EMR Serverless** 避免维护常驻 EC2 集群，作业结束即刻停止计费。

### 创建 EMR Serverless Spark 应用并提交批处理作业

```bash
# 1. 创建 EMR Serverless Spark 应用（EMR 7.x，支持 Iceberg 与 Graviton ARM64）
APP_ID=$(aws emr-serverless create-application \
  --name clickstream-lakehouse-etl \
  --release-label emr-7.3.0 \
  --type SPARK \
  --architecture ARM64 \
  --auto-start-configuration '{"enabled": true}' \
  --auto-stop-configuration '{"enabled": true, "idleTimeoutMinutes": 5}' \
  --maximum-capacity '{"cpu": "64 vCPU", "memory": "256 GB", "disk": "1000 GB"}' \
  --query 'applicationId' \
  --output text)

# 2. 提交 PySpark 作业，开启 AQE 与 Iceberg Glue Catalog 集成
aws emr-serverless start-job-run \
  --application-id "$APP_ID" \
  --execution-role-arn "arn:aws:iam::123456789012:role/EMRServerlessETLRole" \
  --name "daily-clickstream-2026-12-07" \
  --job-driver '{
    "sparkSubmit": {
      "entryPoint": "s3://corp-datalake-prod/scripts/etl_clickstream_iceberg.py",
      "entryPointArguments": ["--dt", "2026-12-07"],
      "sparkSubmitParameters": "--conf spark.sql.adaptive.enabled=true --conf spark.sql.extensions=org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions --conf spark.sql.catalog.glue_catalog=org.apache.iceberg.spark.SparkCatalog --conf spark.sql.catalog.glue_catalog.catalog-impl=org.apache.iceberg.aws.glue.GlueCatalog --conf spark.sql.catalog.glue_catalog.io-impl=org.apache.iceberg.aws.s3.S3FileIO --conf spark.sql.catalog.glue_catalog.warehouse=s3://corp-datalake-prod/warehouse/"
    }
  }' \
  --configuration-overrides '{
    "monitoringConfiguration": {
      "s3MonitoringConfiguration": {
        "logUri": "s3://corp-datalake-logs/emr-serverless/"
      }
    }
  }'
```

### PySpark ETL 脚本核心片段（`etl_clickstream_iceberg.py`）

```python
import argparse
from pyspark.sql import SparkSession
from pyspark.sql import functions as F


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dt", required=True, help="Partition date YYYY-MM-DD")
    args = parser.parse_args()

    spark = SparkSession.builder.appName("clickstream-iceberg-etl").getOrCreate()

    raw_df = spark.read.parquet(f"s3://corp-datalake-prod/clickstream/*/dt={args.dt}/")
    cleaned_df = (
        raw_df.filter(F.col("user_id").isNotNull())
        .dropDuplicates(["user_id", "sku", "ts"])
        .withColumn("event_date", F.lit(args.dt))
    )

    # 幂等覆写目标日期分区至 Glue Catalog 管理的 Apache Iceberg 表
    (
        cleaned_df.writeTo("glue_catalog.analytics_db.clickstream_curated")
        .tableProperty("format-version", "2")
        .overwritePartitions()
    )
    spark.stop()


if __name__ == "__main__":
    main()
```
