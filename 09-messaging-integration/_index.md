---
title: 消息队列、事件通知与邮件服务
weight: 90
part_id: part-integration-data-iot
---

## 章节概览与解耦模式

在分布式云原生架构中，微服务之间如果全部采用同步 HTTP/RPC 直连，下游单点抖动或突发流量会迅速沿调用链向上游级联放大。本章聚焦 AWS 应用集成与消息通信层的三大基础服务，分别解决**异步削峰缓冲**、**一对多事件扇出**与**高送达率事务邮件投递**三类核心问题：

- **Amazon SQS（简单队列服务）**：基于拉取（Pull）模型的全托管消息队列。生产者写入后即返回，消费者按自身处理能力异步拉取并删除消息，天然承担流量削峰填谷、服务故障隔离与失败消息沉淀（Dead-Letter Queue）的职责。
- **Amazon SNS（简单通知服务）**：基于推送（Push）模型的发布/订阅（Pub/Sub）消息总线。上游只需向 Topic 发布一次事件，即可按过滤策略同步扇出（Fan-out）至多个彼此独立的 SQS 队列、Lambda 函数、Webhook 端点或移动推送通道。
- **Amazon SES（简单邮件服务）**：面向事务通知与大规模触达的高性价比托管邮件收发引擎，提供 HTTPS API 与标准 SMTP 接入，内置 Easy DKIM、SPF/DMARC 认证、退信/投诉闭环治理与送达率分析能力。

{{< figure src="arch-messaging-fanout.svg" caption="SNS + SQS 扇出解耦、FIFO 队列、死信队列（DLQ）与 SES 事务邮件投递架构" >}}

上图展示了电商订单系统中典型的消息解耦与邮件投递数据流：

1. **一次发布、按需扇出**：订单核心服务（ECS / Lambda）完成下单或支付后，仅向 **Amazon SNS Topic** 调用一次 `Publish`。SNS 结合 **Subscription Filter Policy** 自动分流：所有订单事件进入邮件通知队列，仅已支付（`paid`）事件进入仓储履约队列与财务对账队列。
2. **独立缓冲与保序消费**：下游各业务线分别维护专属 SQS 队列，彼此故障隔离且独立扩缩。其中邮件队列由 Lambda 长轮询批量拉取并调用 **Amazon SES** 发送经 DKIM/SPF 签名的交易邮件；仓储履约队列采用 **SQS FIFO** 按订单分组严格保序并幂等写入 DynamoDB（注：若需与 SQS FIFO 队列直接扇出联动，上游 SNS 须使用 **SNS FIFO Topic**，其同时支持订阅 SQS FIFO 与 SQS Standard 队列）。
3. **异常隔离与告警闭环**：财务对账等队列在消息反复消费失败超过重试阈值后，自动转入 **SQS Dead-Letter Queue（DLQ）**；CloudWatch Alarm 监控到 `DLQ 消息数 > 0` 立即触发运维告警，排查修复后再执行 DLQ Redrive 无损重放。

## 本章核心服务对照

{{< table title="SQS、SNS 与 SES 通信模式与适用场景速览" >}}
| 服务名称 | 通信模型 | 核心能力与保障 | 典型应用场景 |
| :--- | :--- | :--- | :--- |
| Amazon SQS | 点对点拉取（Pull） | 削峰缓冲、Visibility Timeout、DLQ、Standard（近无限吞吐）/ FIFO（严格保序去重） | 异步任务队列、微服务解耦、跨组件流量平滑、死信重试 |
| Amazon SNS | 发布/订阅推送（Push） | 一对多扇出、属性与载荷过滤、HTTP/S 退避重试、Standard / FIFO Topic | 事件广播、SNS+SQS 扇出解耦、告警通知、移动推送与 SMS |
| Amazon SES | 邮件发送/接收（API & SMTP） | Easy DKIM/SPF/DMARC、配置集事件追踪、VDM 送达率洞察、共享/托管专用 IP | 注册验证码、订单账单邮件、系统报告与合规营销触达 |
{{< /table >}}
