---
title: Amazon CloudWatch（监控、日志与告警）
weight: 10
---

## 基础概念与核心机制

- **官方文档**：[产品主页](https://aws.amazon.com/cloudwatch/) ∙ [文档中心](https://docs.aws.amazon.com/cloudwatch/) ∙ [指标与维度列表](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CW_Support_For_AWS.html) ∙ [CloudWatch Logs 用户指南](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/WhatIsCloudWatchLogs.html) ∙ [Logs Insights 查询语法](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html) ∙ [常见问题 FAQ](https://aws.amazon.com/cloudwatch/faqs/) ∙ [定价说明](https://aws.amazon.com/cloudwatch/pricing/)

**Amazon CloudWatch** 是 AWS 的原生统一可观测性平台，负责采集基础设施与应用层指标（Metrics）、流式存储与检索日志（Logs）、触发告警与自动化响应（Alarms），并延伸至分布式链路与业务健康监控（Application Signals、Synthetics、RUM）。

### 指标（Metrics）、分辨率与保留期

- **标准指标与自定义指标**：绝大多数 AWS 服务开箱即向 CloudWatch 推送基础[指标与维度](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CW_Support_For_AWS.html)（例如 EC2 CPU 利用率默认每 5 分钟上报一次；开启付费的[详细监控 Detailed Monitoring](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-cloudwatch-new.html) 后缩短至 1 分钟）。应用可通过 `PutMetricData` API 发布[自定义指标](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/publishingMetrics.html)，支持**标准分辨率（60 秒）** 与 **[高精度分辨率（High-Resolution，最小 1 秒）](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/publishingMetrics.html#high-resolution-metrics)**。
- **嵌入式指标格式（Embedded Metric Format，EMF）**：在 Lambda、ECS、EKS 等高并发无服务器或容器环境中，直接高频调用 `PutMetricData` API 既增加代码延迟又容易触发接口限流。通过按 EMF JSON 规范将指标字段直接输出到标准输出（写入 CloudWatch Logs），CloudWatch 会在后台异步自动提取为原生指标，无需额外网络调用。
- **15 个月分层保留机制**：自 2016 年 11 月起，CloudWatch 指标数据保留期从早期 14 天扩展为 **15 个月**，并随时间推移自动降采样聚合：1 秒高精度数据保留 3 小时、1 分钟粒度保留 15 天、5 分钟粒度保留 63 天、1 小时粒度保留 455 天（15 个月）。
- **可视化仪表盘（Dashboards）**：支持构建并共享[自定义监控仪表盘](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Dashboards.html)，跨账号、跨 Region 聚合核心业务指标与日志趋势图。

### 告警（Alarms）与事件驱动演进

- **单指标告警与 M out of N 评估**：[CloudWatch Alarms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/AlarmThatSendsEmail.html) 是最实用的运维抓手，支持配置「在最近 N 个评估周期内有任意 M 个数据点越界即触发告警」（M out of N），显著降低偶发毛刺引起的误报。高精度指标告警支持最快每 **10 秒**评估一次。告警动作可直接触发 [Amazon SNS 通知](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/ConsoleAlarms.html)、[Auto Scaling 扩缩容策略](https://docs.aws.amazon.com/autoscaling/latest/userguide/policy_creating.html) 或 [EC2 实例恢复/重启/停止动作](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/UsingAlarmActions.html)（例如配合 [EC2 系统状态检查失败告警](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/monitoring-system-instance-status-check.html#creating_status_check_alarms) 实现底层宿主机异常自动迁移恢复）。
- **复合告警（Composite Alarms）**：通过布尔逻辑（`AND`、`OR`、`NOT`）将多个底层指标告警组合成单一高层健康状态告警（如「仅当 ALB 5xx 错误率高 **且** 目标节点 CPU 过载时才呼叫值班人员」），有效消除告警风暴。
- **CloudWatch Events 演进为 Amazon EventBridge**：原 [CloudWatch Events](https://docs.aws.amazon.com/AmazonCloudWatch/latest/events/WhatIsCloudWatchEvents.html)（监听 EC2 状态变更、AWS API 调用、Auto Scaling 事件或类 Cron 定时计划，并将自定义 JSON 载荷路由至 Lambda、SNS、SQS、Kinesis 或实例动作）已在底层演进并统一升级为 **Amazon EventBridge**，支持自定义事件总线、Schema 注册与第三方 SaaS 事件接入，原有 CloudWatch Events API 与规则完全向后兼容。

### 日志管理（Logs）、Logs Insights 与 Application Signals

- **CloudWatch Logs 与存储级别**：提供无限容量的托管流式日志存储，支持通过 [AWS KMS 加密日志组](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html)、[导出历史日志至 S3](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/S3Export.html)，以及通过[订阅过滤器（Subscriptions）](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/Subscriptions.html) 将日志实时流式投递至 Lambda、Data Firehose 或 Amazon OpenSearch。现提供 **Standard** 与 **Infrequent Access（Logs-IA）** 两种日志存储级别以平衡功能与成本。
- **Metric Filters 与 Logs Insights**：**Metric Filters** 可按正则或 JSON 模式从 Standard 日志流实时提取计数/数值生成 CloudWatch 指标并绑定告警；**CloudWatch Logs Insights** 提供交互式管道查询语言，可在数秒内扫描检索 TB 级结构化 JSON 日志。
- **Unified CloudWatch Agent**：统一的开源轻量代理程序，全面取代了早期的 Windows [EC2Config](https://docs.aws.amazon.com/AWSEC2/latest/WindowsGuide/UsingConfig_WinAMI.html#send_logs_to_cwl) 与 Linux Perl 监控脚本，同时负责采集操作系统级指标（内存、磁盘、进程）、应用日志以及 OpenTelemetry 链路数据。
- **CloudWatch Application Signals**：面向微服务的托管 APM 能力，自动发现服务拓扑并开箱采集黄金指标（延迟、吞吐、故障率、错误率），结合 AWS X-Ray 链路追踪与 SLO（服务级别目标）监控，大幅降低 APM 接入成本。

## 选型替代与锁定风险

- **低锁定特征**：CloudWatch 提供的底层指标与日志均可通过标准 API、Metric Streams（实时推送至 Firehose）或日志订阅流式导出至任何外部平台，不会形成强厂商锁定。许多第三方可观测性 SaaS 都原生内置了 AWS CloudWatch 集成。
- **监控与 APM 替代方案**：商业 SaaS 包括 [Datadog](https://www.datadoghq.com/)、[New Relic](https://newrelic.com/)、[Sumo Logic](https://www.sumologic.com/)、[Dynatrace（原 Ruxit）](https://www.dynatrace.com/)；开源与自建体系包括 **Prometheus + Grafana + OpenTelemetry**（当前云原生容器监控事实标准）、[Zabbix](https://www.zabbix.com/)、[Nagios](https://www.nagios.org/)、[Elastic Stack](https://www.elastic.co/elastic-stack)，以及经典的 [StatsD](https://github.com/etsy/statsd) / [collectd](https://collectd.org/) 搭配 [Graphite](https://graphiteapp.org/)。
- **集中日志替代方案**：商业平台有 [Splunk](https://www.splunk.com/)、[Sumo Logic](https://www.sumologic.com/)、[Loggly](https://www.loggly.com/)、[Mezmo（原 LogDNA）](https://www.mezmo.com/)、[Papertrail](https://www.papertrail.com/)；开源方案有 [Elastic Stack / Logstash](https://www.elastic.co/logstash)、OpenSearch 与 **Grafana Loki**。当单月日志摄取量达到数十 TB 时，将原始日志经 Fluent Bit 写入 S3 或自建 Loki/OpenSearch 的长期成本往往显著低于全量堆入 CloudWatch Logs Standard。

## 实战技巧与最佳实践

- **第一时间配置三类核心基础告警**：生产账号初始化阶段务必优先建立 **[账单预估费用告警（Billing Alarms）](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/monitor_estimated_charges_with_cloudwatch.html)**（账单指标仅位于 `us-east-1`）、**EC2 状态检查与 [负载均衡器（ALB/NLB）健康与 5xx 告警](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-cloudwatch-metrics.html)**，以及借助 Unified CloudWatch Agent 采集的 **磁盘空间与内存水位告警**。
- **全面改用 Unified CloudWatch Agent 与 EMF**：在新部署的 Linux 与 Windows EC2 上直接通过 AWS Systems Manager 分发并托管 Unified CloudWatch Agent，淘汰过时的 Perl `mon-scripts` 与旧版 EC2Config。在 Lambda 与微服务容器中优先采用 **EMF** 结构化日志输出业务指标，避免同步 API 调用开销。
- **分层使用 Logs Standard 与 Infrequent Access（Logs-IA）**：仅对需要实时 Metric Filter、Live Tail 或订阅流转的核心应用错误日志使用 Standard 级别（\$0.50/GB 摄取）；对高吞吐的 VPC Flow Logs、ALB/API Gateway 访问日志、调试审计日志等主要靠 Logs Insights 事后排查的数据，创建日志组时直接指定 **Infrequent Access** 级别，摄取单价立降 50%（\$0.25/GB）。
- **强制为所有 Log Group 设置过期时间（Retention）**：CloudWatch Logs 刚创建的日志组默认保留期为 **Never expire（永不过期）**，尤其 Lambda 函数每次部署都会自动生成日志组。应在 IaC 模板或通过定时脚本统一将非合规日志保留期设为 7 天、30 天或 90 天，长周期归档则流式落盘至 S3 Glacier。
- **善用永久免费套餐**：CloudWatch 提供[永不过期的免费套餐](https://aws.amazon.com/free/)（含 10 个自定义指标、10 个标准告警、5 GB 日志摄取与存储、3 个仪表盘、100 万次 API 请求等），小型项目合理规划即可接近零监控成本。

## 常见坑点、配额与计费限制

{{< callout warning "宿主机视角限制与告警上下文缺失" >}}
- **默认指标源自 Hypervisor（宿主机虚拟化层）**：AWS 宿主机无法窥探 EC2 操作系统内部状态，因此**内存利用率、磁盘分区剩余空间、Swap 使用量与进程数等 OS 级指标默认完全不存在**，必须从实例内部通过 Unified CloudWatch Agent 主动推送。
- **告警通知默认缺少业务上下文**：CloudWatch Alarm 触发发送到 SNS/邮件的原始载荷只包含阈值、当前值、状态跃迁与时间戳，不包含出错日志或关联图表。生产中建议结合 AWS Chatbot（Slack/Teams 自动附带指标快照图）或通过 Lambda 订阅 SNS 补充 Logs Insights 报错摘要后再推送给值班人。
- **单指标告警历史限制与现代解法**：原生基础 Metric Alarm 一次只能绑定单一指标；若需要跨指标联动判断，必须改用 **Metric Math 表达式**（单告警最多计算 10 个指标）或 **Composite Alarms**（按每个复合告警 \$0.50/月计费）。
{{< /callout >}}

{{< callout caution "高昂的日志摄取费、自定义指标爆炸与高精度参数陷阱" >}}
- **日志摄取费是 CloudWatch 最大账单杀手**：在 `us-east-1` 区域，Standard 日志摄取费高达 **\$0.50/GB**（约为 S3 存储单价的 20 倍），存档存储为 \$0.03/GB-月，Logs Insights 查询按扫描量 \$0.005/GB 计费。一次线上故障循环打印 Debug 堆栈，短短几小时就可能产生数千美元日志账单。
- **自定义指标维度基数爆炸**：自定义指标按 **“指标名 × 维度组合”的唯一时间序列数量**计费（前 10,000 个每个约 \$0.30/月）。切勿将高基数字段（如 `request_id`、`user_id`、随机临时容器 ID）作为 Metric Dimension，否则瞬间生成数万条时间序列导致账单暴涨。
- **`PutMetricData` 高精度参数位置陷阱**：默认指标粒度为 1 分钟，同一分钟内推送多个值会被自动聚合为 Min/Max/Average/Sum。若要启用 1 秒高精度指标，需注意 **`StorageResolution: 1` 是 `MetricData` 数组中每个指标对象的子属性，而不是 `PutMetricData` API 的顶层参数**（参见[高精度自定义指标官方发布说明](https://aws.amazon.com/blogs/aws/new-high-resolution-custom-metrics-and-alarms-for-amazon-cloudwatch/)）。
- **Logs-IA 功能取舍**：Infrequent Access 日志组不支持 Live Tail、Metric Filters、数据脱敏保护（Data Protection）及实时订阅过滤器；如果某类日志需要靠 Metric Filter 驱动告警，不能将其设为 Logs-IA。
{{< /callout >}}

## 应用示例：典型场景与落地配置

**适用业务场景**：电商订单微服务运行在 Lambda/ECS 上，既希望零延迟记录业务级自定义指标（支付成功数与耗时），又要避免高并发日志摄取账单失控，并通过 **Composite Alarm** 实现精准故障告警（只有当「错误数超标」**且**「请求量达到基线」时才触发值班通知）。

### Python 应用通过 EMF 零 API 开销上报自定义指标

只需按 EMF 规范向标准输出打印 JSON，CloudWatch Logs 会自动将其转化为原生指标：

```python
import json
import time


def emit_payment_emf_metric(latency_ms: float, gateway: str, success: bool) -> None:
    """使用 CloudWatch Embedded Metric Format 输出结构化指标日志"""
    emf_payload = {
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [
                {
                    "Namespace": "OrderService/Prod",
                    "Dimensions": [["PaymentGateway"]],
                    "Metrics": [
                        {"Name": "PaymentLatency", "Unit": "Milliseconds", "StorageResolution": 60},
                        {"Name": "PaymentErrors", "Unit": "Count", "StorageResolution": 60},
                    ],
                }
            ],
        },
        "PaymentGateway": gateway,
        "PaymentLatency": latency_ms,
        "PaymentErrors": 0 if success else 1,
    }
    print(json.dumps(emf_payload))
```

### AWS CLI 创建 Infrequent Access 日志组、设置保留期与配置复合告警

```bash
# 1. 创建 Infrequent Access 访问日志组（摄取费立省 50%）并设置 30 天自动过期
aws logs create-log-group \
  --log-group-name /app/order-service/access \
  --log-group-class INFREQUENT_ACCESS

aws logs put-retention-policy \
  --log-group-name /app/order-service/access \
  --retention-in-days 30

# 2. 创建底层单指标告警（M out of N：最近 3 分钟内有 2 次越界即告警）
aws cloudwatch put-metric-alarm \
  --alarm-name order-payment-errors-high \
  --namespace "OrderService/Prod" \
  --metric-name PaymentErrors \
  --dimensions Name=PaymentGateway,Value=stripe \
  --statistic Sum \
  --period 60 \
  --evaluation-periods 3 \
  --datapoints-to-alarm 2 \
  --threshold 10 \
  --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching

aws cloudwatch put-metric-alarm \
  --alarm-name order-payment-latency-high \
  --namespace "OrderService/Prod" \
  --metric-name PaymentLatency \
  --dimensions Name=PaymentGateway,Value=stripe \
  --extended-statistic p99 \
  --period 60 \
  --evaluation-periods 3 \
  --datapoints-to-alarm 2 \
  --threshold 1500 \
  --comparison-operator GreaterThanThreshold \
  --treat-missing-data notBreaching

# 3. 创建 Composite Alarm 组合告警，过滤单维度毛刺，仅在严重异常时推送 SNS
aws cloudwatch put-composite-alarm \
  --alarm-name order-payment-sev1 \
  --alarm-rule 'ALARM("order-payment-errors-high") AND ALARM("order-payment-latency-high")' \
  --alarm-actions "arn:aws:sns:us-east-1:123456789012:oncall-sev1-alerts"
```

### CloudWatch Logs Insights 排障查询示例

```sql
fields @timestamp, PaymentGateway, PaymentLatency, PaymentErrors
| filter PaymentErrors = 1 or PaymentLatency > 1500
| stats count() as failed_cnt, pct(PaymentLatency, 99) as p99_ms by PaymentGateway, bin(5m)
| sort failed_cnt desc
| limit 20
```
