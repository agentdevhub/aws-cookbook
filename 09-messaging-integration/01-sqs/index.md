---
title: Amazon SQS（简单队列服务）
weight: 10
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/sqs/) · [开发者指南](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/welcome.html) · [常见问题（FAQ）](https://aws.amazon.com/sqs/faqs/) · [定价页面](https://aws.amazon.com/sqs/pricing/)
- **服务定位**：Amazon SQS（Simple Queue Service）是 AWS 推出最早、高可靠、全托管的分布式消息队列服务。SQS 采用**拉取（Pull）模型**：生产者将消息投递（`SendMessage`）入队后立即返回，消费者按自身吞吐能力主动拉取（`ReceiveMessage`）处理，并在确认处理成功后显式删除（`DeleteMessage`）。
- **两类队列与投递语义（Standard vs FIFO）**：
  - **Standard Queue（标准队列）**：支持近乎无限的每秒 API 吞吐量；提供**至少一次（At-Least-Once）投递**，偶尔可能出现重复消息；仅提供尽力而为排序（Best-Effort Ordering），不保证严格先入先出。
  - **FIFO Queue（先入先出队列，名称必须以 `.fifo` 结尾）**：按 `MessageGroupId` 维度严格保证消息顺序，并提供 5 分钟窗口内的**恰好一次处理（Exactly-Once Processing）** 去重保障（基于 `MessageDeduplicationId` 或内容哈希 `ContentBasedDeduplication`）。
- **核心生命周期参数**：
  - **`VisibilityTimeout`（可见性超时，默认 30 秒，可设 0 秒至 12 小时）**：某消费者拉取消息后，该消息会在 `VisibilityTimeout` 时长内对其他消费者隐藏。若消费者在此期间正常处理并调用 `DeleteMessage`，消息永久移除；若进程崩溃或超时未删除，超时到期后消息将重新变为可见，由其他消费者接管重试。对于执行时间不确定的长任务，消费者可调用 `ChangeMessageVisibility` 动态续期（心跳机制）。
  - **`DelaySeconds`（延迟队列，0 秒至 15 分钟）**：支持在队列级或单条消息级设置最长**15 分钟**的不可见延迟期，适用于订单超时校验、延迟通知等轻量定时场景。
  - **消息保留期（`MessageRetentionPeriod`）**：默认 4 天，可在 60 秒至**14 天**之间配置。
  - **自定义属性（Message Attributes）**：每条消息最多支持附加 **10 个自定义属性**（如 Trace ID、业务类型、时间戳），与消息正文分离存储。
- **长轮询（Long Polling）与死信队列（DLQ）**：
  - **长轮询（`WaitTimeSeconds` 设为 1 至 20 秒，推荐 `20`）**：当队列为空时连接会挂起等待新消息到达再返回，相比短轮询（`WaitTimeSeconds=0`）大幅减少空拉取产生的无效 API 请求费与 CPU 消耗。
  - **Dead-Letter Queue（DLQ）与原生 Redrive**：为源队列配置 `RedrivePolicy`（指定 `maxReceiveCount`，例如 3 至 5 次）。当某条毒丸消息反复消费失败达到阈值时，SQS 自动将其转移至 DLQ 防止阻塞主链路。修复消费者 Bug 后，可直接通过控制台或 `StartMessageMoveTask` API 执行 **DLQ Redrive**，按可控速率将消息无损导回源队列或指定新队列重新消费。
- **权限与加密**：SQS 同时支持通过 IAM Policy 与资源级 Queue Policy 进行细粒度 API 控制（支持跨账号与允许 S3/SNS/EventBridge 投递）；静态加密默认启用 **SQS 托管加密（SSE-SQS）**，高合规场景可切换为 **AWS KMS 加密（SSE-KMS）**（配合 Data Key Reuse 缓存降低 KMS 调用费）。

## 选型替代与锁定风险

- **主流消息中间件与跨云替代品**：
  - 开源自建/托管中间件：**[Apache Kafka](https://kafka.apache.org/)**（对应 AWS 托管服务 Amazon MSK，侧重高吞吐持久化日志流与多消费者独立位点回放）、**[RabbitMQ](https://www.rabbitmq.com/)** 与 **[Apache ActiveMQ](https://activemq.apache.org/)**（对应 AWS 托管服务 Amazon MQ，适合需要 AMQP/JMS/STOMP 标准协议兼容的传统系统迁移）。
  - 其他公有云对应产品：**Google Cloud Pub/Sub**、**Azure Queue Storage / Azure Service Bus**。
- **与 Amazon SNS 的选型边界**：详见下一节 [Amazon SNS 选型对比](../02-sns/#选型替代与锁定风险)。简言之，单下游任务缓冲削峰选 SQS，一对多广播通知选 SNS，多下游独立缓冲解耦选 **SNS + SQS Fan-out** 组合。
- **锁定风险评估**：SQS 的 HTTP API 与 `VisibilityTimeout` / `ReceiptHandle` 语义属于 AWS 专有接口，跨云迁移需适配客户端封装层；但由于消息队列本身只传递业务载荷，在代码中抽象统一的 `QueuePublisher` / `QueueConsumer` 接口即可把切换成本控制在极低范围。

## 实战技巧与最佳实践

- **SNS + SQS 扇出（Fan-out）解耦架构**：将多个业务线的 SQS 队列订阅到同一个 SNS Topic，既保留了一对多广播的扩展性，又赋予每个下游独立的持久化缓冲、独立重试与独立扩缩能力。
- **借助 CloudWatch 指标驱动消费者自动扩缩**：可基于 [SQS CloudWatch 指标](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-available-cloudwatch-metrics.html) 配置告警与 Auto Scaling 策略，核心关注两个指标：
  - `ApproximateNumberOfMessagesVisible`（队列积压量）结合 `BacklogPerInstance` 驱动 ECS / EC2 Auto Scaling Group 弹性扩容。
  - `ApproximateAgeOfOldestMessage`（最老未消费消息滞留时间）用于敏锐捕捉消费速度跟不上生产速率或消费者卡死故障。
  - 对 DLQ 的 `ApproximateNumberOfMessagesVisible > 0` 必须配置高优先级告警。
- **消费者必须实现幂等处理**：Standard Queue 明确保证“至少一次”投递，且即便在 FIFO 队列中，如果消费者处理成功但因网络超时未能及时执行 `DeleteMessage`，超过 `VisibilityTimeout` 后消息仍会被二次投递。务必在业务落库层利用唯一事务 ID（如 DynamoDB 条件写入或数据库唯一索引）保证重复消费安全。
- **突破 256 KB 载荷限制（Extended Client Library）**：SQS 单条消息上限为 **256 KB**。若业务需要传递 MB 乃至 GB 级大文件或大文档，切忌拆分碎片消息，应使用官方 **Amazon SQS Extended Client Library**（或自行实现相同模式）：生产者先将大载荷写入 Amazon S3，仅把 S3 Bucket/Key 指针写入 SQS，消费者拉取后再从 S3 读取。
- **批处理压降费用与提升吞吐**：SQS 按 API 请求数计费（每 64 KB 计为 1 次请求）。通过 `SendMessageBatch`、`ReceiveMessage(MaxNumberOfMessages=10)` 与 `DeleteMessageBatch` 每次批量操作最多 **10 条消息**，在单批总大小不超过 256 KB 的前提下，最高可将 SQS 请求成本压低至原来的 1/10。
- **Lambda 触发器配齐 `VisibilityTimeout` 比例**：当 Lambda 消费 SQS 时，官方要求队列的 `VisibilityTimeout` 至少为 **Lambda 函数超时时间的 6 倍**（例如 Lambda 超时 30 秒，队列 `VisibilityTimeout` 设为 180 秒），防止函数尚在执行或遭遇并发节流时消息被提前重复投递，并启用 `ReportBatchItemFailures` 避免整批回滚。

## 常见坑点、配额与计费限制

{{< callout note "历史限制的 2025/2026 官方演进对照" >}}
早期广为人知的三条 SQS 限制如今均已获得官方架构级突破，但工程配置中仍需注意前提条件：
1. **VPC Endpoint（PrivateLink）**：早期 SQS 只能走公网端点访问；目前 SQS **已全面支持 AWS PrivateLink Interface VPC Endpoint**（`com.amazonaws.<region>.sqs` 及 FIPS 端点），私有子网内应用无需 NAT Gateway 即可全内网访问 SQS。
2. **FIFO 吞吐上限**：早期 FIFO 队列全局限制为 300 API 次/秒（配合 10 条批量最高 3,000 消息/秒）；如今开启 **High Throughput FIFO（高吞吐量模式）** 后，按 `MessageGroupId` 分区扩展，吞吐上限大幅提升：**`us-east-1` / `us-west-2` / `eu-west-1` 最高 70,000 TPS**，`us-east-2` / `eu-central-1` 最高 18,000 TPS，`ap-northeast-1` / `ap-southeast-1` / `ap-southeast-2` / `ap-south-1` 最高 9,000 TPS，其余 Region 最低 2,400 至 4,500 TPS（详见 [SQS Quotas](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html)）。前提是消息必须均匀分散到大量不同的 `MessageGroupId`，若全部塞入同一个 Group ID，单组仍受串行排序瓶颈制约。
3. **FIFO 队列订阅 SNS**：早期 SQS FIFO 队列无法订阅任何 SNS Topic；目前 **SQS FIFO 队列可以直接订阅 SNS FIFO Topic**（仅标准 SNS Topic 仍不能投递至 SQS FIFO 队列）。
{{< /callout >}}

- **在途消息（In-Flight Messages）上限**：单个队列最多同时存在 **120,000 条在途消息**（已拉取但未删除的消息；Standard 队列与启用高吞吐的 FIFO 队列均为 120,000，未开启高吞吐的传统 FIFO 队列仅 **20,000 条**）。一旦消费者处理缓慢或忘记删除消息导致在途数触顶，后续拉取将被强制报错 `OverLimit`。
- **FIFO 队头阻塞（Head-of-Line Blocking）**：在同一个 `MessageGroupId` 内，只要前一条消息未被删除（处于在途状态），该组内的后续所有消息都无法被拉取。因此 `MessageGroupId` 应设计得尽量细粒度（例如按 `orderId` 或 `userId` 分组，切忌按租户或全局硬编码单一常量）。
- **批处理单次最多 10 条**：无论是发送、拉取还是删除，单次批量 API 最多只能包含 **10 条消息**，且整个批次总载荷不得超过 256 KB。
- **计费参考**：每月永久免费额度包含 100 万次请求；超出后 Standard 队列约 **\$0.40 / 百万次请求**，FIFO 队列约 **\$0.50 / 百万次请求**（每条大于 64 KB 的消息按 64 KB 块切分计请求数，例如 256 KB 消息单次发送计为 4 次请求）。

## 应用示例：典型场景与落地配置

**适用业务场景**：电商仓储履约链路需要保证同一订单的“出库 -> 打包 -> 发货”事件严格按顺序执行，同时要求高吞吐、全自动防重复、失败 3 次转入 DLQ 并开启长轮询压降费用。下面演示通过 AWS CLI 创建 **高吞吐量 SQS FIFO 队列 + FIFO DLQ**，并用 **Python 3.12 `boto3`** 实现长轮询消费与失败重放。

### 创建 FIFO DLQ 与高吞吐主 FIFO 队列

```bash
# 1. 创建 FIFO 死信队列（注意：FIFO 主队列的 DLQ 也必须是 FIFO 队列）
DLQ_URL=$(aws sqs create-queue \
  --queue-name order-fulfillment-dlq.fifo \
  --attributes '{"FifoQueue":"true","SqsManagedSseEnabled":"true","MessageRetentionPeriod":"1209600"}' \
  --query 'QueueUrl' --output text)

DLQ_ARN=$(aws sqs get-queue-attributes \
  --queue-url "$DLQ_URL" \
  --attribute-names QueueArn \
  --query 'Attributes.QueueArn' --output text)

# 2. 创建启用高吞吐模式、内容去重、20s 长轮询与 DLQ RedrivePolicy 的主队列
aws sqs create-queue \
  --queue-name order-fulfillment.fifo \
  --attributes "{
    \"FifoQueue\": \"true\",
    \"ContentBasedDeduplication\": \"true\",
    \"DeduplicationScope\": \"messageGroup\",
    \"FifoThroughputLimit\": \"perMessageGroupId\",
    \"VisibilityTimeout\": \"120\",
    \"ReceiveMessageWaitTimeSeconds\": \"20\",
    \"SqsManagedSseEnabled\": \"true\",
    \"RedrivePolicy\": \"{\\\"deadLetterTargetArn\\\":\\\"${DLQ_ARN}\\\",\\\"maxReceiveCount\\\":\\\"3\\\"}\"
  }"

# 3. 线上故障修复后，一键触发原生 DLQ Redrive 将死信导回源队列（每秒限速 50 条）
aws sqs start-message-move-task \
  --source-arn "$DLQ_ARN" \
  --max-number-of-messages-per-second 50
```

### Python 3.12 `boto3` 生产者与长轮询消费者示例（`sqs_worker.py`）

```python
import json
import boto3

sqs = boto3.client("sqs", region_name="us-east-1")
QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/123456789012/order-fulfillment.fifo"


def publish_order_event(order_id: str, action: str) -> str:
    """按 order_id 作为 MessageGroupId 发送严格保序事件。"""
    resp = sqs.send_message(
        QueueUrl=QUEUE_URL,
        MessageGroupId=order_id,
        MessageBody=json.dumps({"orderId": order_id, "action": action}),
        MessageAttributes={
            "EventAction": {"DataType": "String", "StringValue": action}
        },
    )
    return resp["MessageId"]


def poll_once() -> None:
    """开启 20 秒长轮询，单次最多拉取 10 条并逐条确认删除。"""
    resp = sqs.receive_message(
        QueueUrl=QUEUE_URL,
        MaxNumberOfMessages=10,
        WaitTimeSeconds=20,
        MessageAttributeNames=["All"],
    )
    for msg in resp.get("Messages", []):
        body = json.loads(msg["Body"])
        try:
            # 此处执行幂等履约业务逻辑
            print(f"Processing order={body['orderId']} action={body['action']}")
            sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg["ReceiptHandle"])
        except Exception as exc:
            # 异常时不删除，等待 VisibilityTimeout 到期自动重试或进入 DLQ
            print(f"Failed message {msg['MessageId']}: {exc}")
```
