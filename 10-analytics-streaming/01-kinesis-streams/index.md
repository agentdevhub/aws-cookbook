---
title: Amazon Kinesis Data Streams（实时数据流）
weight: 10
---

## 基础概念与核心机制

- **官方文档**：[产品主页](https://aws.amazon.com/kinesis/data-streams/) ∙ [开发者指南](https://docs.aws.amazon.com/streams/latest/dev/introduction.html) ∙ [核心概念](https://docs.aws.amazon.com/streams/latest/dev/key-concepts.html) ∙ [常见问题 FAQ](https://aws.amazon.com/kinesis/data-streams/faqs/) ∙ [定价说明](https://aws.amazon.com/kinesis/data-streams/pricing/)

**Amazon Kinesis Data Streams**（早期在 Firehose 与 Analytics 发布前仅简称为 Kinesis）是 AWS 提供的完全托管、高吞吐实时数据流摄取服务，用于承接应用日志、点击流、交易事件与物联网遥测，供下游多个消费者立即或延迟读取处理。

### 分片（Shard）与顺序模型

Kinesis Data Streams 的基本吞吐与并发单元称为 **[Shard（分片）](https://docs.aws.amazon.com/streams/latest/dev/key-concepts.html)**：

- **单分片容量规格**：每个 Shard 提供最高 **1 MB/s 或 1,000 条记录/秒** 的写入能力，以及最高 **2 MB/s** 的共享读取能力（普通轮询模式下上限为每秒 5 次 `GetRecords` 调用）。
- **分片内严格有序**：写入数据流的每条记录都会指定一个 `PartitionKey`，Kinesis 对其计算 MD5 哈希值并将记录路由到对应的哈希键区间（即特定 Shard）。每条记录进入 Shard 时都会被分配全局唯一的递增 **Sequence Number（序列号）**，从而保证同一分片内（以及同一 `PartitionKey` 下）记录的时间顺序完全保留。
- **跨可用区持久化与保留期**：数据写入后默认在单个 Region 内的 3 个可用区同步持久化。数据默认保留 **24 小时**，可通过 `IncreaseStreamRetentionPeriod` API 扩展至最长 **365 天（8,760 小时）**，支持历史事件重放与故障回溯。

### 容量模式：Provisioned 与 On-Demand

AWS 为 Kinesis Data Streams 提供了两种容量模式，适配不同的流量可预测性：

{{< table title="Kinesis Data Streams Provisioned 模式与 On-Demand 模式对比" >}}
| 维度 | Provisioned（预置分片模式） | On-Demand（按需容量模式） |
|---|---|---|
| 容量规划 | 手动指定 Shard 数量，并通过 Split/Merge API 扩缩容 | 全自动扩缩容，无需管理分片数量 |
| 吞吐上限 | 按 Shard 数线性扩展（需受账号软配额约束） | 默认自动扩展至 200 MB/s 写入与 400 MB/s 读取（可提工单提升至 GB/s 级） |
| 计费方式 | 按 Shard 小时数 + PUT Payload Unit（25 KB 为单位）计费 | 按 Stream 小时数 + 实际写入/读取数据量（GB）计费 |
| 适用场景 | 流量平稳可预测、追求极致单价的大规模流管道 | 流量突发剧烈、波峰波谷明显、希望零运维的业务 |
{{< /table >}}

### 消费模式与 Enhanced Fan-Out（EFO）

消费者读取 Kinesis Data Streams 主要有两类机制：

1. **标准共享吞吐消费者（Shared Throughput）**：多个消费应用共享每个 Shard 合计 2 MB/s、每秒 5 次的 `GetRecords` 拉取配额，典型端到端传播延迟约 200 ms 以上。
2. **增强型扇出（Enhanced Fan-Out，EFO）**：消费者通过 `RegisterStreamConsumer` 注册后，使用基于 HTTP/2 的 `SubscribeToShard` 推送连接，**每个注册消费者在每个 Shard 上独享 2 MB/s 的专用读取吞吐**，端到端延迟降至约 **70 ms**，且互不干扰。单条数据流默认支持最多 20 个 EFO 消费者（可申请配额提升）。

## 选型替代与锁定风险

{{< callout important "API 锁定与 Apache Kafka 生态对比" >}}
Kinesis Data Streams 使用完全专有的 AWS API 与分片模型（如 `PutRecords`、`GetShardIterator`、`GetRecords` 与 `SubscribeToShard`），迁移出 AWS 需要重写生产者与消费者适配层。如果你的团队强依赖开源生态或存在多云/混合云迁移诉求，应优先评估 Kafka 协议栈。
{{< /callout >}}

- **与 Apache Kafka / Amazon MSK 对比**：Kinesis 最直接的开源竞品是 [Apache Kafka](https://kafka.apache.org/)。虽然可以在 EC2 实例上自建 Kafka 集群（参考 [Confluent 在 AWS 上部署 Apache Kafka 的设计指南](https://www.confluent.io/blog/design-and-deployment-considerations-for-deploying-apache-kafka-on-aws/)），但团队必须自行承担 Broker 高可用、磁盘扩容与协调层（早期 ZooKeeper，新版 KRaft）的运维负担。如果希望兼顾 Kafka 开源协议兼容性与云托管体验，AWS 现已提供 **Amazon MSK（Managed Streaming for Apache Kafka）** 及 **MSK Serverless** 作为官方替代方案。
- **弹性扩缩容差异**：Kinesis 原生支持根据监控指标动态拆分（Split）或合并（Merge）Shard（在 On-Demand 模式下更是自动完成），而传统 Kafka 分区（Partition）只能增加、无法直接无痛收缩，二者在弹性伸缩模型上存在本质差异。
- **与 Amazon SQS / EventBridge 的边界**：Kinesis 面向需要**顺序消费、多消费者独立重放同一份事件流**的流式数据管道；如果只是点对点异步任务削峰、单次消费后即删除消息，应使用 Amazon SQS；如果是低吞吐微服务领域事件路由，应使用 Amazon EventBridge。

## 实战技巧与最佳实践

- **使用 KCL（Kinesis Client Library）管理检查点与负载均衡**：[KCL](https://docs.aws.amazon.com/streams/latest/dev/developing-consumers-with-kcl.html) 为 Java、Node.js、Python、Ruby 和 .NET 提供了标准化的消费骨架，开发者只需提供目标流配置，并实现初始化、记录处理与关闭回调函数即可运行：
  - KCL 底层会自动维护一张 **Amazon DynamoDB 租约表（Lease Table）**，记录每个 Shard 已处理到的 Sequence Number 检查点，从而保证每条记录**至少被处理一次（At-least-once）**；因此业务代码必须自行实现幂等处理或去重逻辑，防范重复消费。
  - KCL 同时通过该 DynamoDB 表感知集群中所有 Worker 节点的存活性，自动将所有 Shard 尽可能均匀地分配给各个 Worker，并在节点增减或 Shard 拆分合并时自动完成再平衡（Rebalance）。
- **使用 Lambda Event Source Mapping（ESM）实现无服务器消费**：当消费者为 AWS Lambda 时，无需自建 KCL Worker 集群。可在 ESM 中调高 `ParallelizationFactor`（每个 Shard 最多并发触发 10 个 Lambda 批次，仍保证同一 `PartitionKey` 内顺序执行），并开启 `BisectBatchOnFunctionError`（遇到毒丸记录时自动二分批次定位失败记录）与 `OnFailure` 目标（将无法处理的记录元数据转存至 SQS 或 SNS 死信队列），避免单条异常记录阻塞整个 Shard。
- **避免热分片（Hot Shard）的 PartitionKey 设计**：如果将低基数字段（如 `country="US"` 或固定字符串 `"default"`）作为 `PartitionKey`，会导致大量写入集中到少数 Shard 并触发 `ProvisionedThroughputExceededException`。对不需要严格全局顺序的事件，应使用高基数 ID（如 `user_id`、`device_id` 或随机 UUID）；对存在头部大客户的业务，可采用 `tenant_id + 随机后缀（0..N）` 做键打散，或在写入时配合 `ExplicitHashKey` 精确控制分布。
- **批量聚合写入降低成本与请求数**：在生产端优先使用 `PutRecords`（单次最多 500 条或 5 MB）或 **KPL（Kinesis Producer Library）** 将多条小记录打包聚合后再发送。这既能显著降低网络往返延迟，又能减少按 25 KB 计费的 PUT Payload Unit 消耗。

## 常见坑点、配额与计费限制

{{< callout warning "共享轮询的每秒 5 次读取硬限制" >}}
在标准轮询模式下，Kinesis Data Streams 的**每个 Shard 上限仅为[每秒 5 次读取](https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html)**。即使你把数据均匀分散到几十上百个 Shard，由于每个独立消费应用都必须轮询流中的每一个 Shard，**整个数据流在共享模式下的并发读取频率上限依然受制于单 Shard 的每秒 5 次**。例如，若 5 个消费应用同时订阅同一条流，它们每秒各自只能轮询每个 Shard 一次，无法实现亚秒级延迟。具体生产压测与限流细节可参阅 [Kinesis in Production 工程复盘](https://brandur.org/kinesis-in-production)。遇到多消费者低延迟需求时，应启用 **Enhanced Fan-Out** 或通过 Data Firehose / Lambda 进行单点扇出。
{{< /callout >}}

{{< callout caution "无永久免费套餐与长周期保留账单陷阱" >}}
**Kinesis Data Streams 不包含在 AWS 免费套餐中。** 在个人测试账号做实验后若忘记删除数据流，即使没有任何流量写入，Provisioned 模式每 Shard 仍按约 \$0.015/小时计费（约 \$11/Shard-月）；On-Demand 模式则按每条流约 \$0.04/小时（约 \$29/流-月）收取基础流小时费。此外，数据保留期超过 24 小时后会产生扩展保留费，超过 7 天至 365 天会产生长期保留存储费，切勿盲目为高吞吐日志流开启 365 天保留期，长期归档应交由 Data Firehose 落盘至 S3。
{{< /callout >}}

- **单条记录与批量配额**：单条记录最大 **1 MB**（含 `PartitionKey` 字节长度）；`PutRecords` 单次请求最多 500 条记录且总大小不超过 5 MB；单次 `GetRecords` 调用最多返回 10 MB 数据（随后该 Shard 会被限流 5 秒，触发 `ProvisionedThroughputExceededException`）。
- **On-Demand 模式扩容滞后**：On-Demand 模式虽然会自动扩容，但面对瞬间爆发超过历史峰值 2 倍以上的流量尖峰，底层分片分裂仍需要短暂响应时间，期间可能出现少量写限流，生产端 SDK 必须配置指数退避重试（Exponential Backoff with Jitter）。
- **分片分裂后的父子顺序**：发生 Shard Split 或 Merge 后，消费者必须先消费完父分片（Parent Shard）的所有数据，再开始消费子分片（Child Shard），否则会出现局部乱序。KCL 与 Lambda ESM 会自动处理父子拓扑，自研低层消费者需格外留意。

## 应用示例：典型场景与落地配置

**适用业务场景**：电商平台每秒产生数万条商品曝光与下单点击事件，需要一方面通过 Lambda 毫秒级识别刷单与异常流量，另一方面通过 Data Firehose 自动落盘 S3 构建离线数据湖。这里采用 **On-Demand 模式** 承接大促流量洪峰，开启 **Enhanced Fan-Out** 为风控消费者提供独立读取通道，并将保留期设为 72 小时以应对周末故障回溯。

### 使用 AWS CLI 创建 On-Demand 数据流并注册 EFO 消费者

```bash
# 创建 On-Demand 容量模式的数据流
aws kinesis create-stream \
  --stream-name clickstream-prod \
  --stream-mode-details StreamMode=ON_DEMAND

# 等待数据流变为 ACTIVE 状态
aws kinesis wait stream-exists --stream-name clickstream-prod

# 将数据保留期从默认 24 小时调整为 72 小时
aws kinesis increase-stream-retention-period \
  --stream-name clickstream-prod \
  --retention-period-hours 72

# 查询 Stream ARN 并为实时风控应用注册 Enhanced Fan-Out 专用消费者
STREAM_ARN=$(aws kinesis describe-stream-summary \
  --stream-name clickstream-prod \
  --query 'StreamDescriptionSummary.StreamARN' \
  --output text)

aws kinesis register-stream-consumer \
  --stream-arn "$STREAM_ARN" \
  --consumer-name fraud-detection-efo
```

### 使用 Python `boto3` 批量写入并处理部分失败重试

`PutRecords` 即使 HTTP 状态码返回 200，内部个别记录仍可能因瞬时限流失败（`FailedRecordCount > 0`），生产代码必须检查 `Records` 数组并仅重试失败项：

```python
import json
import time
import uuid
import boto3

kinesis = boto3.client("kinesis", region_name="us-east-1")
STREAM_NAME = "clickstream-prod"


def put_events_with_retry(events: list[dict], max_retries: int = 5) -> None:
    pending = [
        {
            "Data": (json.dumps(evt) + "\n").encode("utf-8"),
            # 使用高基数 user_id 作为 PartitionKey，避免热分片同时保证单用户行为有序
            "PartitionKey": str(evt.get("user_id") or uuid.uuid4()),
        }
        for evt in events
    ]

    for attempt in range(max_retries):
        resp = kinesis.put_records(StreamName=STREAM_NAME, Records=pending)
        failed_count = resp.get("FailedRecordCount", 0)
        if failed_count == 0:
            return

        # 仅筛选出带有 ErrorCode 的记录进行指数退避重试
        pending = [
            rec
            for rec, res in zip(pending, resp["Records"])
            if "ErrorCode" in res
        ]
        time.sleep(min(2**attempt * 0.1, 2.0))

    raise RuntimeError(f"Failed to ingest {len(pending)} records after retries")


if __name__ == "__main__":
    sample_events = [
        {"user_id": "u-10086", "event": "view_item", "sku": "SKU-901", "ts": 1735689600},
        {"user_id": "u-20412", "event": "checkout", "sku": "SKU-305", "ts": 1735689601},
    ]
    put_events_with_retry(sample_events)
```
