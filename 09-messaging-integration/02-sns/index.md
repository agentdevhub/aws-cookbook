---
title: Amazon SNS（简单通知服务）
weight: 20
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/sns/) · [开发者指南](https://docs.aws.amazon.com/sns/latest/dg/welcome.html) · [常见问题（FAQ）](https://aws.amazon.com/sns/faqs/) · [定价页面](https://aws.amazon.com/sns/pricing/)
- **服务定位**：Amazon SNS（Simple Notification Service）是全托管、高可用的发布/订阅（Pub/Sub）消息分发服务，同时涵盖应用到应用（A2A）事件广播与应用到人（A2P）通知触达。生产者将消息发布到 **SNS Topic（主题）**，SNS 根据各订阅者的协议立即将消息副本并行推送（Push）给所有匹配的订阅端。
- **两类 Topic 形态（Standard vs FIFO）**：
  - **Standard Topic（标准主题）**：近乎无限吞吐，提供至少一次推送与尽力而为排序，支持全部 A2A 与 A2P 订阅协议（SQS Standard、Lambda、HTTP/S、Amazon Data Firehose、Email、SMS、Mobile Push）。
  - **FIFO Topic（先入先出主题，名称必须以 `.fifo` 结尾）**：按 `MessageGroupId` 保证严格顺序并支持 5 分钟内消息去重；除原生投递给 **SQS FIFO 队列**外，现已支持同时扇出投递给 **SQS Standard 队列**（详见 [Message delivery for FIFO topics](https://docs.aws.amazon.com/sns/latest/dg/fifo-message-delivery.html)），轻松兼顾“某条核心履约链路严格保序 + 其他审计/通知链路高吞吐异步消费”的混合需求。
- **多协议推送与原生集成**：每个订阅均绑定独立 [传输协议（Subscribe API）](https://docs.aws.amazon.com/sns/latest/api/API_Subscribe.html)：
  - **A2A 系统集成**：[Amazon SQS](https://docs.aws.amazon.com/sns/latest/dg/sns-sqs-as-subscriber.html)、[AWS Lambda](https://docs.aws.amazon.com/sns/latest/dg/sns-lambda-as-subscriber.html)、[HTTP/HTTPS Webhook](https://docs.aws.amazon.com/sns/latest/dg/sns-http-https-endpoint-as-subscriber.html)、Amazon Data Firehose（零代码将事件流归档至 S3 / Redshift / OpenSearch）。
  - **A2P 终端触达**：[SMS 短信](https://docs.aws.amazon.com/sns/latest/dg/sns-mobile-phone-number-as-subscriber.html)、[Email / Email-JSON](https://docs.aws.amazon.com/sns/latest/dg/sns-email-notifications.html) 以及 Mobile Push（对接 APNs、FCM 等移动推送网关）。
- **消息过滤策略（Message Filtering Policies）**：
  - SNS 允许在单个 Subscription 上配置 JSON 过滤规则（[Subscription Filter Policies](https://docs.aws.amazon.com/sns/latest/dg/subscription-filter-policies.html)），只有满足条件的消息才会投递至该订阅方，避免下游拉取大量无关事件并白白支付 Lambda/SQS 费用。
  - **作用域选择（`FilterPolicyScope`）**：早期仅支持按 `MessageAttributes` 过滤；现已全面支持 **`MessageBody`（基于 JSON 正文载荷过滤）**（详见 [Filter Policy Scope](https://docs.aws.amazon.com/sns/latest/dg/subscription-filter-policy-scope.html)），可直接对 S3、CloudWatch 或第三方 Webhook 写入的原始 JSON 字段执行等值、前缀、后缀、数值范围与是否存在（`exists`）匹配，且对 Standard 与 FIFO Topic 均生效（[FIFO Message Filtering](https://docs.aws.amazon.com/sns/latest/dg/fifo-message-filtering.html)）。
- **投递重试策略与死信队列**：对 HTTP/S 等外部端点支持自定义 [Delivery Retry Policy](https://docs.aws.amazon.com/sns/latest/dg/sns-message-delivery-retries.html)（配置立即重试、退避函数线性/指数/几何增长与最大重试次数），同时支持为任意订阅绑定 **Subscription Dead-Letter Queue（SQS DLQ）** 兜底无法送达的消息，避免瞬时下游故障导致消息永久丢失。

## 选型替代与锁定风险

- **跨云与开源替代品**：
  - **[Apache Kafka](https://kafka.apache.org/)**（对应 Amazon MSK）：适合需要消费者自主控制偏移量（Offset）并长期留存回放历史事件流的大数据与事件溯源场景。
  - **[Google Cloud Pub/Sub](https://cloud.google.com/pubsub/docs/overview)**：GCP 的托管发布/订阅消息服务。
  - **[Azure Notification Hubs](https://azure.microsoft.com/en-us/services/notification-hubs/)**（面向移动推送）与 **Azure Event Grid / Service Bus Topics**（面向应用事件路由）。
- **AWS 内部选型（SNS vs SQS vs EventBridge）**：

{{< table title="Amazon SNS 与 Amazon SQS 核心机制对比" >}}
| 对比维度 | Amazon SNS（Simple Notification Service） | Amazon SQS（Simple Queue Service） |
| :--- | :--- | :--- |
| 通信模型 | **推送（Push）** 模型：Topic 主动将消息推送到订阅方 | **拉取（Pull）** 模型：消费者主动轮询拉取消息 |
| 消费者数量 | **一对多（Fan-out）**：同一条消息同时发送给所有匹配订阅者 | **一对一竞争消费**：单条消息仅由一个消费者成功处理 |
| 消息留存与删除 | Topic 本身**不持久化保留**供后续拉取或删除（失败后可落盘至订阅 DLQ） | 消息持久化存储在队列（最长 14 天），消费完成后由消费者显式删除 |
| 传输协议 | 多协议（SQS、Lambda、HTTP/S、Firehose、SMS、Email、Mobile Push） | 仅支持通过 HTTPS API 拉取 |
| 典型协作方式 | 面向事件发布广播；与 SQS 联用构建 **SNS + SQS Fan-out** 架构 | 承接 SNS 扇出流量作为各微服务专属持久化缓冲队列 |
{{< /table >}}

  - **与 Amazon EventBridge 对比**：如果事件需要跨越大量 SaaS 第三方源（Stripe、Zendesk、GitHub）、需要复杂模式匹配与 Schema Registry 或需要按事件触发 Step Functions/ECS/CodeBuild 等数十种 AWS 目标，优先选择 **Amazon EventBridge**；若追求极高吞吐、极低延迟（毫秒级）与低单价的大规模扇出（尤其对接数十上百个 SQS 队列或短信/移动推送），**Amazon SNS** 更具吞吐与成本优势。

## 实战技巧与最佳实践

- **SNS + SQS Fan-out 标准解耦范式**：将多条业务线的 [SQS 队列订阅到同一 SNS Topic](https://docs.aws.amazon.com/sns/latest/dg/sns-sqs-as-subscriber.html)（详见 [SNS Common Scenarios](https://docs.aws.amazon.com/sns/latest/dg/sns-common-scenarios.html)），并开启 **`RawMessageDelivery: true`** 去除外层 SNS JSON 信封，让下游 SQS 消费者直接读取干净的业务消息体。
- **构建高可靠 Webhook 推送引擎**：借助 SNS HTTP/S 订阅与可定制的退避重试策略（[Delivery Policies](https://docs.aws.amazon.com/sns/latest/dg/sns-message-delivery-retries.html)），无需自研重试调度器即可安全向客户服务器推送 [Webhook](https://en.wikipedia.org/wiki/Webhook)，同时验证请求体中的 `Signature` 证书防伪造。
- **作为 AWS 运维与生态“胶水层”**：SNS 天然承接 [EC2 Auto Scaling Group 生命周期通知](https://docs.aws.amazon.com/autoscaling/latest/userguide/ec2-auto-scaling-sns-notifications.html)、[CloudWatch Alarm 告警触发](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/US_SetupSNS.html)、RDS 事件、SES 退信反馈，也常作为外部系统（如 GitHub、CI/CD 平台）与 AWS 自动化流水线之间的事件胶水层。
- **善用 Message Data Protection 防泄密**：针对金融、医疗合规场景，可开启 SNS 内置的 **Message Data Protection** 策略，在消息发布或投递阶段自动识别并脱敏/拦截包含信用卡号、身份证号或密钥的 PII 敏感载荷。
- **为推送失败配置日志与订阅 DLQ**：务必为重要 Topic 开启 Delivery Status Logging（将推送成功/失败状态写入 CloudWatch Logs）并为每个关键订阅配置 SQS DLQ，否则订阅端返回 4xx/5xx 耗尽重试后事件将静默丢弃。

## 常见坑点、配额与计费限制

{{< callout warning "SNS 向 KMS 加密 SQS 队列扇出静默丢消息的经典坑点" >}}
早期版本中曾有一个著名陷阱：[开启 SSE 加密的 SQS 队列订阅 SNS Topic 后会收不到任何消息](https://lobster1234.github.io/2017/10/14/fan-out-with-sns-and-sqs-gotcha/)（参见 [SQS Server-Side Encryption](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-server-side-encryption.html)）。
**根本原因与现代解法**：当 SQS 使用 AWS 默认托管密钥 `alias/aws/sqs` 时，用户无法修改该 KMS 密钥策略来授权 `sns.amazonaws.com` 加密写入，导致 SNS 投递被 KMS 拒绝。生产中有两种标准解法：
1. 若无自定义密钥轮换要求，直接将 SQS 加密设为 **SQS-managed encryption（SSE-SQS）**，天然兼容 SNS 投递且零 KMS 费用。
2. 若合规要求使用 **SSE-KMS**，必须创建 **Customer Managed Key（CMK）**，并在 KMS Key Policy 中显式授予 `Service: sns.amazonaws.com` 执行 `kms:GenerateDataKey*` 与 `kms:Decrypt` 的权限（建议附加 `aws:SourceArn` 条件限制仅允许指定 Topic）。
{{< /callout >}}

- **HTTP/S 订阅端必须公网可达**：SNS 推送至 HTTP/S 订阅端时无法直接穿透进入用户 VPC 私有子网（注意：SNS 虽提供 **AWS PrivateLink Interface VPC Endpoint**，但该端点仅用于 VPC 内部应用私网调用 `sns:Publish` 发布消息，**不支持** SNS 反向推送至私有子网端点）。如需将 SNS 事件送达私有子网服务，标准做法是通过 **SNS -> SQS（私有子网消费者私网拉取）** 或 **SNS -> VPC 内 Lambda** 桥接。
- **载荷过滤策略配额与消息大小限制**：
  - 单条 SNS 消息最大 **256 KB**（按每 64 KB 计为 1 次 Publish 请求）。
  - 单个 Topic 的全部订阅累计过滤规则组合复杂度有配额上限（每条订阅过滤策略最多 150 个值组合，详见 [SNS Quotas](https://docs.aws.amazon.com/general/latest/gr/sns.html)）。
- **SMS 短信全球合规与费用失控风险**：SNS 国际短信按目标国家/运营商差异化计费（不同国家单条价格从 \$0.006 至超过 \$0.50 不等），新账号默认处于 SMS Sandbox 且月支出限额极低；面向生产前需完成目标国号段/Sender ID 报备（如美国 10DLC、中国/欧洲地区模板审批），并在 AWS End User Messaging（原 Pinpoint SMS）侧设置严格的月度支出上限与频控，防止遭遇 SMS Pumping 刷量攻击。
- **计费参考**：Standard Topic 发布费用约 **\$0.50 / 百万次请求**（每月前 100 万次免费），投递至 SQS、Lambda 与移动推送免收额外投递费；HTTP/S 投递约 \$0.60 / 百万次；FIFO Topic 发布约 **\$0.30 / 百万次请求** + \$0.017 / GB 数据载荷费，订阅投递约 \$0.01 / 百万次。

## 应用示例：典型场景与落地配置

**适用业务场景**：订单系统向单个 **SNS Topic** 发布全量 JSON 订单事件，下游财务对账队列需要通过 **`MessageBody` 载荷过滤** 仅接收 `status == "PAID"` 且金额大于等于 10000 分（100 元）的高额支付订单，并开启 `RawMessageDelivery` 直传干净 JSON，同时确保 KMS 加密 SQS 队列的策略配置正确。

### 创建 Topic 并绑定基于 `MessageBody` 过滤与 Raw Delivery 的 SQS 订阅

```bash
# 1. 创建 SNS Standard Topic
TOPIC_ARN=$(aws sns create-topic \
  --name prod-order-events \
  --query 'TopicArn' --output text)

# 2. 定义基于消息正文 JSON（MessageBody）的过滤策略
cat <<'EOF' > high-value-filter.json
{
  "status": ["PAID"],
  "amountCents": [{"numeric": [">=", 10000]}]
}
EOF

# 3. 订阅 SQS 队列：启用 MessageBody 过滤、RawMessageDelivery 与订阅级 DLQ
aws sns subscribe \
  --topic-arn "$TOPIC_ARN" \
  --protocol sqs \
  --notification-endpoint arn:aws:sqs:us-east-1:123456789012:finance-audit-queue \
  --attributes "{
    \"FilterPolicyScope\": \"MessageBody\",
    \"FilterPolicy\": $(jq -Rs . < high-value-filter.json),
    \"RawMessageDelivery\": \"true\",
    \"RedrivePolicy\": \"{\\\"deadLetterTargetArn\\\":\\\"arn:aws:sqs:us-east-1:123456789012:sns-delivery-dlq\\\"}\"
  }"

# 4. 发布测试事件（高额支付事件将被路由至 finance-audit-queue）
aws sns publish \
  --topic-arn "$TOPIC_ARN" \
  --message '{"orderId":"ORD-9001","status":"PAID","amountCents":25900}'
```

### 当订阅 SQS 启用 SSE-KMS 时的最小 KMS Key Policy 片段

若 `finance-audit-queue` 使用 KMS CMK 加密，必须在对应 KMS Key Policy 中添加如下声明，避免 SNS 投递被拒绝：

```json
{
  "Sid": "AllowSNSPublishToEncryptedSQS",
  "Effect": "Allow",
  "Principal": {
    "Service": "sns.amazonaws.com"
  },
  "Action": [
    "kms:GenerateDataKey*",
    "kms:Decrypt"
  ],
  "Resource": "*",
  "Condition": {
    "ArnEquals": {
      "aws:SourceArn": "arn:aws:sns:us-east-1:123456789012:prod-order-events"
    }
  }
}
```
