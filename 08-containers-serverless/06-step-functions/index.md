---
title: AWS Step Functions（无服务器工作流编排）
weight: 60
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/step-functions/) · [开发者指南](https://docs.aws.amazon.com/step-functions/latest/dg/welcome.html) · [常见问题（FAQ）](https://aws.amazon.com/step-functions/faqs/) · [定价页面](https://aws.amazon.com/step-functions/pricing/)
- **服务定位**：AWS Step Functions 是全托管的无服务器可视化工作流编排服务，通过声明式状态机协调多个分布式微服务与 AWS 服务组件。相比在业务代码中硬编码重试循环、超时控制与状态持久化，Step Functions 将编排逻辑与业务计算彻底解耦，确保长流程在任意节点故障后可观测、可重试、可补偿。
- **状态机语言（ASL）与数据流演进**：
  - 状态机使用 **Amazon States Language（ASL）** JSON 定义，原生支持 `Task`（执行工作）、`Choice`（条件分支）、`Parallel`（并行分支）、`Map`（动态循环迭代）、`Wait`（延迟等待或等待指定时间戳）、`Pass`、`Succeed` 与 `Fail` 状态。
  - **工作节点形态**：[Tasks](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-tasks.html) 既可以调用 AWS Lambda，也可以通过 **Direct AWS SDK Integrations（直接集成超过 220 项 AWS 服务、10,000 多个 API）** 跳过胶水 Lambda 直接读写 DynamoDB、投递 SQS/SNS、启动 ECS/Fargate/Batch 作业；对于运行在本地数据中心或自定义进程中的外部任务，支持 [Activities](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-activities.html) 与 **Callback Pattern（`.waitForTaskToken`）** 等待人工审批或外部系统回调。
  - **数据流与现代 JSONata / Variables**：状态机各步骤之间通过 JSON [状态数据](https://docs.aws.amazon.com/step-functions/latest/dg/concepts-state-machine-data.html) 传递上下文。除了传统的 **JSONPath**（需借助 `InputPath` / `Parameters` / `ResultPath` / `OutputPath` 繁琐拼接字段），Step Functions 现已原生支持 **JSONata（`QueryLanguage: "JSONata"`，内嵌 `{% ... %}` 表达式进行字符串、日期、聚合运算）**与**Variables（状态机变量 `Assign`）**，不再需要为了透传历史字段而在每一步重复拷贝大段 JSON，也大幅减少纯格式转换胶水 Lambda 的数量。
- **Standard Workflows vs Express Workflows（核心选型与成本分水岭）**：

{{< table title="Step Functions Standard 与 Express 工作流核心机制及成本对照" >}}
| 维度 | Standard Workflows（标准工作流） | Express Workflows（快速工作流） |
| :--- | :--- | :--- |
| 最长执行时长 | **最长 1 年** | **最长 5 分钟** |
| 执行语义 | **恰好一次（Exactly-once）** | 异步：**至少一次（At-least-once）**；同步：至多一次 |
| 并发吞吐 | 启动速率 2,000/秒，并发执行数可达 100 万 | 启动速率 **100,000/秒**，近乎无限并发 |
| 审计与可视化历史 | 控制台保存完整 90 天可视化执行历史，支持 **Redrive（从失败步骤断点重放）** | 仅输出日志至 CloudWatch Logs，无控制台图形化历史 |
| 支持任务模式 | 全部模式（含 `.sync` 同步作业与 `.waitForTaskToken` 人工回调） | 仅支持请求-响应模式（不支持 `.sync` 与 `.waitForTaskToken`） |
| 计费方式 | **按状态转换次数计费**：免费额度 4,000 次/月，超出后 **\$0.025 / 1,000 次状态转换** | **按请求数 + 执行时长与内存计费**：\$1.00 / 百万请求 + \$0.00001667 / GB-秒（64 MB 粒度、100 ms 取整） |
| 典型适用场景 | 电商订单 Saga 事务、人工审批、长时间等待、数据管道编排 | 高频 IoT 事件流处理、API 聚合编排（同步 Express）、高并发微服务编排 |
{{< /table >}}

- **Distributed Map（大规模并行数据处理）**：传统 Inline Map 最多仅支持 40 并发且受限于单次执行载荷；**Distributed Map** 可直接读取 S3 中的海量 JSON、CSV、JSON Lines（`.jsonl`）或对象清单，单次 Map Run 最高启动 **10,000 个并行子工作流执行**（子工作流可选 Express 以压低状态转换成本），适合百万级文件的 Serverless 批处理与 ETL。

## 选型替代与锁定风险

- **AWS 内部编排对比**：
  - **Amazon EventBridge / SQS**：适合松耦合事件驱动协作（Choreography，编舞模式），但不提供全局可视化状态追踪与复杂回滚；强顺序、多步骤、需全局可观测和补偿的流程（Orchestration，编排模式）应选用 Step Functions。
  - **Amazon MWAA（托管 Apache Airflow）**：面向以 Python DAG 为核心的离线数仓与定时大数据批处理团队。
- **开源与跨云替代品**：
  - **[Temporal](https://temporal.io/)**：基于持久执行（Durable Execution）模型的高人气开源工作流引擎，直接使用 Go/Python/TypeScript/Java 编写有状态工作流代码，完全避免 JSON DSL 编写负担，可自建或使用云托管版。
  - **[Apache Airflow](https://airflow.apache.org/)** / **[Argo Workflows](https://argoproj.github.io/argo-workflows/)**：分别面向数据工程与 Kubernetes 原生容器编排。
  - 其他公有云对应服务：Google Cloud Workflows、Azure Durable Functions / Logic Apps。
- **锁定风险评估**：ASL 状态机定义与 AWS SDK Direct Integration 深度绑定 AWS 生态，几乎无法零改动迁移至其他云；将核心业务计算保持在无状态服务或函数中、仅用 ASL 描述流转关系，可把迁移重写范围控制在编排声明层。

## 实战技巧与最佳实践

- **任务必须具备幂等性（Idempotency）**：无论是网络抖动触发的 `Retry`、Express 工作流的至少一次投递，还是排障时重新执行失败记录，同一个任务都可能被重复调用。使用业务唯一键（如 `orderId`）结合 DynamoDB 条件写入确保重复执行安全无副作用。
- **从失败节点断点重放（Redrive）与控制台快速复现**：
  - 早期调试失败工作流时，常用控制台的“从失败执行复制 Input JSON -> 返回状态机面包屑 -> 用相同输入发起新执行”的方式重跑。
  - 现今 Standard Workflow 已原生支持 **Execution Redrive（执行重驱动）**，修复下游 Bug 后可直接从**失败的那一个状态节点**继续向下执行，无需重跑前置已成功的步骤（同时节约前置状态转换费用）。
- **善用 Direct AWS SDK Integration 消除胶水 Lambda**：如果某一步骤仅仅是“向 DynamoDB 写一条记录”或“往 SQS 发一条消息”，应直接使用 `arn:aws:states:::dynamodb:putItem` 或 `arn:aws:states:::sqs:sendMessage` 直接集成，既免去编写维护 Lambda 代码与冷启动延迟，也减少额外 Lambda 调用费。
- **为 `Task` 精细配置 `Retry` 与 `Catch`**：始终为瞬态错误（如 `Lambda.ServiceException`、`Lambda.TooManyRequestsException`、下游限流异常）配置指数退避（`BackoffRate` + `JitterStrategy: "FULL"`）重试策略；为不可恢复业务异常配置 `Catch` 分支进入 Saga 补偿逻辑，避免整个工作流默默失败却留下脏数据。

## 常见坑点、配额与计费限制

{{< callout caution "高吞吐场景误用 Standard Workflow 引发账单暴涨" >}}
Standard Workflow 按状态转换计费（\$0.025 / 1,000 次，每月前 4,000 次免费）。假设一个 10 步工作流每天运行 100 万次，每月状态转换量高达 3 亿次，仅 Standard Workflow 状态机费用就高达 **\$7,500/月**！对于耗时在 5 分钟以内的高频短流程，切换为 **Express Workflow** 通常可将编排费用压低 90% 以上；在需要长流程审计的同时又包含高频子循环时，应采用“外层 Standard + 内层 Distributed Map（Express 子工作流）”的混合架构。
{{< /callout >}}

- **25,000 条执行历史事件硬上限**：单个 Standard Workflow 执行最多记录 **25,000 条历史事件**。由于单个状态转换通常会产生 3 至 5 条内部事件（如 `TaskStateEntered`、`LambdaFunctionScheduled`、`LambdaFunctionStarted`、`LambdaFunctionSucceeded`、`TaskStateExited`），在工作流内用循环迭代处理任务时，通常迭代约 **3,000 次**就会触达上限并强行失败（详见 [Iterating a Loop Using Lambda](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-create-iterate-pattern-section.html)）。超长循环必须改用 **Distributed Map** 或采用 [Continue as a New Execution（续跑新执行）](https://docs.aws.amazon.com/step-functions/latest/dg/tutorial-continue-new.html) 模式将剩余游标交给新状态机实例接力。
- **下游 Lambda 并发节流联动风险**：Step Functions 可轻松拉起数万并发执行，极易瞬间打穿同账号同 Region 下游 Lambda 的默认 1,000 并发上限或单个函数的 Reserved Concurrency。设计高并发 Parallel / Distributed Map 时，务必合理设置 `MaxConcurrency` 上限，并在 `Retry` 中显式捕获 `Lambda.TooManyRequestsException`。
- **载荷上限与 Variables 作用域边界**：
  - 状态机输入、输出及跨状态传递的数据载荷受单次请求上限约束（早期 256 KB，现支持最大 **256 KB 至 1 MB** 取决于具体 API 配额，详见 [Step Functions Quotas](https://docs.aws.amazon.com/step-functions/latest/dg/service-quotas.html)）。大体积 JSON 或文件应存入 S3 并在状态机中仅传递 `s3://bucket/key` 引用指针。
  - Distributed Map 的子工作流无法直接访问父级作用域定义的 Variables，所需上下文参数必须通过 `ItemSelector` 显式传入子任务。
  - 单个账户最多同时存在 **1,000 个运行中的 Distributed Map Run**。

## 应用示例：典型场景与落地配置

**适用业务场景**：电商下单核心链路涉及“扣减库存 -> 支付结算 -> 投递履约与发票归档”，若支付结算阶段失败，必须自动执行库存回滚补偿并发送异常告警。下面结合 **API Gateway + Authorizer + Step Functions（Standard Workflow）+ Lambda + DynamoDB + SQS + S3 + SNS** 构建完整的分布式 Saga 事务编排架构。

{{< figure src="arch-serverless-workflow.svg" caption="API Gateway + Lambda + Step Functions 分布式 Saga 事务编排与状态持久化架构" >}}

**架构数据与控制流说明**：
1. 客户端通过 HTTPS 调用 **API Gateway**，经 **Lambda / JWT Authorizer** 鉴权通过后，直接集成调用 Step Functions `StartExecution` 启动订单 Saga 状态机。
2. **Step 1（扣减库存）**：状态机调用 `Lambda: 扣减库存`，以条件写入方式在 **DynamoDB** 中锁定库存并持久化幂等订单状态。
3. **Step 2（支付结算与履约）**：调用 `Lambda: 支付结算` 完成扣款，随后通过 Step Functions 直接集成（或下游步骤）向 **SQS 履约队列** 投递消息，由异步履约流水线生成电子发票与凭证归档至 **Amazon S3**。
4. **失败补偿（Catch / Compensate）**：一旦支付超时或失败，状态机自动触发 `Catch` 分支执行 `Lambda: 失败回滚补偿`，回滚 DynamoDB 库存状态并向 **Amazon SNS** 发布异常告警通知运营与研发。

### 支持 JSONata、重试退避、直接集成 SQS/SNS 与 Saga 补偿的 ASL 状态机（`order-saga.asl.json`）

```json
{
  "Comment": "电商订单分布式 Saga 编排状态机（支持指数退避重试、SQS 直接集成与失败回滚补偿）",
  "QueryLanguage": "JSONata",
  "StartAt": "ReserveInventory",
  "States": {
    "ReserveInventory": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "arn:aws:lambda:us-east-1:123456789012:function:prod-reserve-inventory",
        "Payload": {
          "orderId": "{% $states.input.orderId %}",
          "sku": "{% $states.input.sku %}",
          "quantity": "{% $states.input.quantity %}"
        }
      },
      "Assign": {
        "orderId": "{% $states.input.orderId %}",
        "sku": "{% $states.input.sku %}",
        "quantity": "{% $states.input.quantity %}",
        "reservationId": "{% $states.result.Payload.reservationId %}"
      },
      "Retry": [
        {
          "ErrorEquals": ["Lambda.ServiceException", "Lambda.TooManyRequestsException"],
          "IntervalSeconds": 2,
          "MaxAttempts": 3,
          "BackoffRate": 2.0,
          "JitterStrategy": "FULL"
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Next": "NotifyOrderFailure"
        }
      ],
      "Next": "ChargePayment"
    },
    "ChargePayment": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "arn:aws:lambda:us-east-1:123456789012:function:prod-charge-payment",
        "Payload": {
          "orderId": "{% $orderId %}",
          "reservationId": "{% $reservationId %}",
          "amountCents": "{% $states.input.amountCents %}"
        }
      },
      "Retry": [
        {
          "ErrorEquals": ["PaymentGatewayTransientError", "Lambda.TooManyRequestsException"],
          "IntervalSeconds": 2,
          "MaxAttempts": 3,
          "BackoffRate": 2.0
        }
      ],
      "Catch": [
        {
          "ErrorEquals": ["States.ALL"],
          "Next": "CompensateInventory"
        }
      ],
      "Next": "EnqueueFulfillment"
    },
    "EnqueueFulfillment": {
      "Type": "Task",
      "Comment": "直接集成 SQS 投递履约消息，无需额外胶水 Lambda",
      "Resource": "arn:aws:states:::sqs:sendMessage",
      "Arguments": {
        "QueueUrl": "https://sqs.us-east-1.amazonaws.com/123456789012/order-fulfillment-queue",
        "MessageBody": "{% $string({'orderId': $orderId, 'reservationId': $reservationId, 'status': 'PAID'}) %}"
      },
      "End": true
    },
    "CompensateInventory": {
      "Type": "Task",
      "Resource": "arn:aws:states:::lambda:invoke",
      "Arguments": {
        "FunctionName": "arn:aws:lambda:us-east-1:123456789012:function:prod-release-inventory",
        "Payload": {
          "orderId": "{% $orderId %}",
          "reservationId": "{% $reservationId %}"
        }
      },
      "Retry": [
        {
          "ErrorEquals": ["States.ALL"],
          "IntervalSeconds": 2,
          "MaxAttempts": 5,
          "BackoffRate": 2.0
        }
      ],
      "Next": "NotifyOrderFailure"
    },
    "NotifyOrderFailure": {
      "Type": "Task",
      "Comment": "直接集成 SNS 发送订单回滚告警",
      "Resource": "arn:aws:states:::sns:publish",
      "Arguments": {
        "TopicArn": "arn:aws:sns:us-east-1:123456789012:order-saga-alerts",
        "Subject": "Order Saga Compensated",
        "Message": "{% 'Order ' & $orderId & ' failed and inventory compensation executed.' %}"
      },
      "Next": "OrderFailed"
    },
    "OrderFailed": {
      "Type": "Fail",
      "Error": "OrderSagaFailed",
      "Cause": "Payment failed; inventory reservation compensated."
    }
  }
}
```

### 创建状态机并触发测试执行

```bash
# 1. 创建 Standard Workflow 状态机
aws stepfunctions create-state-machine \
  --name prod-order-saga \
  --type STANDARD \
  --role-arn arn:aws:iam::123456789012:role/prod-order-saga-role \
  --definition file://order-saga.asl.json

# 2. 启动带唯一执行名称的测试（利用 name 防止同一订单重复触发）
aws stepfunctions start-execution \
  --state-machine-arn arn:aws:states:us-east-1:123456789012:stateMachine:prod-order-saga \
  --name "order-20261207-0001" \
  --input '{"orderId":"ORD-20261207-0001","sku":"SKU-998","quantity":2,"amountCents":19900}'
```
