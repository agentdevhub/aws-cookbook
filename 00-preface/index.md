---
title: 前言与阅读指南
weight: 1
---

## 为什么编写这本手册

关于 AWS 的资料已经非常丰富。多数开发者入门 AWS 的路径是先看几篇博客或官方 [入门指南（Getting Started）](https://docs.aws.amazon.com/ec2/latest/userguide/EC2_GetStarted.html)，再查阅 [AWS 官方文档中心](https://docs.aws.amazon.com/index.html)。但真正可靠、贴近生产的工程建议并不容易获取：官方文档体系庞大且只陈述事实规格，缺少一线工程师踩坑总结的经验判断；而零散的技术博客与 [Stack Overflow](https://stackoverflow.com/questions/tagged/amazon-web-services) 问答则常常年久失修。

本手册以开源社区广受好评的 [The Open Guide to Amazon Web Services（open-guides/og-aws）](https://github.com/open-guides/og-aws) 为基座，面向中文开发者做了三项系统性工作：

1. **完整保留原书全部工程经验与服务覆盖**：不遗漏 `og-aws` 中涵盖的 50 个核心 AWS 服务、通用认知、跨云对照矩阵、高可用与账单成本专题，保留并升级全部官方文档链接。
2. **全面对齐 2025/2026 最新 AWS 官方文档**：`og-aws` 主体编写于 2016 至 2019 年，AWS 在过去数年间完成了大量底层架构演进与计费调整（例如 Amazon S3 全面实现强读后写一致性、所有公网 IPv4 地址统一按小时收费、EBS `gp3` 成为默认主力卷、CloudFront 以 OAC 替代 OAI、ElastiCache 引入 Valkey 与 Serverless、Aurora 演进至 Serverless v2、Kinesis Firehose 更名为 Amazon Data Firehose，以及 OpsWorks 退役与 Mobile Hub 演进为 AWS Amplify）。本书逐一核校最新官方文档，修正过时限制并保留历史演进脉络。
3. **新增逐服务应用示例与渐进式架构演进**：为每个服务补充贴近生产的应用示例与 CLI / `boto3` / IaC 代码；凡涉及 3 个及以上服务联动的场景，均采用标准 `aws4` 矢量架构图呈现边界与数据流向，并在第五部分以一套 Python Web 应用为例，沿「最小闭环 -> 压测暴露瓶颈 -> 单步引入组件优化」的递进逻辑，将全书分散的服务串联为完整的高可用生产架构。

{{< callout note "使用声明与开源致谢" >}}
本手册不是由 AWS 或任何 AWS 关联商业机构赞助的宣传材料，完全站在工程实战视角编写。本书在内容、架构图示、演进脉络与出版编译上得益于以下开源项目与技术文章：

- [open-guides/og-aws](https://github.com/open-guides/og-aws)：全书服务覆盖与一线工程经验基座（遵循 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 开源许可协议）。
- [DayuanJiang/next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io)：多服务联动架构图样式规范与 `aws4` 矢量图形库。
- [Python Web 应用设计最佳实践](https://liduos.com/posts/how-to-design-python-web-application/)：第五部分六阶段瓶颈驱动架构演进思路参考。
- [rootsongjc/pdf-book-exporter](https://github.com/rootsongjc/pdf-book-exporter)：Markdown 书稿排版规范与 PDF/EPUB 编译导出管线。

正文各章不再重复赘述上述项目来源，直接聚焦 AWS 服务机制与生产实践；使用前请参阅全书末尾的免责声明与许可说明。
{{< /callout >}}

## 覆盖范围与编写目标

本书并非按部就班的控制台点击教程，而是一部适合案头速查、反复回看的工程参考手册，兼顾初次接触 AWS 的研发工程师与负责线上生产环境的架构师、SRE。编写遵循四项原则：

- **紧凑高密度**：直奔主题，减少铺垫，关键细节直接链接到权威 AWS 官方文档。
- **重实战与经验**：覆盖基础规格（Basics）、选型权衡与锁定风险（Alternatives & Lock-in）、实战技巧（Tips）、常见坑点与限制（Gotchas & Limitations）以及典型应用示例。
- **保留技术原词**：核心服务名与专业术语保持英文原名（如 `IAM Role`、`Security Group`、`NACL`、`ALB`、`Multi-AZ`、`IOPS`、`Visibility Timeout`、`DLQ`），用清晰地道的中文讲清机制、故障域与成本边界，不堆砌生硬比喻。
- **观点明确、有据可依**：在指出某项服务存在厂商锁定、隐性费用或运维陷阱时，同时给出工程原因与可行的替代方案。

## 图例与标记说明

全书延续并统一了 `og-aws` 的信息分类体系，在印刷版与电子书中配合彩色提示块（Callout）与语义标签呈现：

{{< table title="本书常用信息标记与提示块对照表" >}}
| 标记 / 提示块 | 含义说明 |
|---|---|
| `官方文档` | 对应 AWS 官方文档、API 参考、配额说明或官方架构指南链接 |
| `tip` 提示块 | 重要但容易被忽略的生产实战技巧与最佳实践 |
| `warning` 提示块 | 常规坑点、功能限制、边缘行为或退役迁移提醒（可能导致功能异常或扩展受阻） |
| `caution` 提示块 | 高危陷阱：涉及严重安全隐患、显著账单失控风险，或后期极难修改的底层架构决策 |
| `important` 提示块 | 厂商锁定（Lock-in）评估、重型全家桶框架选型权衡与性能/成本关键决策点 |
{{< /table >}}

## 全书阅读路线

- **第一部分（第 1–2 章）**：建立对 AWS 全局生态、区域与可用区模型、跨云能力对照以及 CLI / `boto3` / 基础设施即代码管理方式的整体认知。
- **第二部分（第 3–5 章）**：打牢云上三大基础设施基石：安全身份与密钥管理（IAM、KMS、ACM、WAF）、虚拟网络与边缘分发（VPC、EIP、ELB/ALB/CLB、Route 53、CloudFront、Direct Connect）以及对象/块/文件存储（S3、Glacier、EBS、EFS）。
- **第三部分（第 6–8 章）**：掌握核心计算与数据层选型：弹性虚拟机与批处理（EC2、AMI、Auto Scaling、Elastic Beanstalk、Batch）、托管关系型与 NoSQL 数据库及缓存（RDS 全引擎、Aurora、DynamoDB、ElastiCache），以及容器编排与无服务器体系（ECS、EKS、Fargate、Lambda、API Gateway、Step Functions）。
- **第四部分（第 9–12 章）**：延伸至分布式消息集成（SQS、SNS、SES）、实时流与大数据分析（Kinesis Streams、Data Firehose、EMR、Redshift、QuickSight）、可观测性与自动化治理（CloudWatch、CloudFormation、OpsWorks/SSM）以及移动端与物联网（Device Farm、Mobile Hub/Amplify、IoT Core & Greengrass）。
- **第五部分（第 13–14 章）**：通过六阶段递进实战，把单机 Web 服务逐步演进为具备 CDN、WAF、多可用区容灾、缓存加速、集中可观测性与异步队列解耦的生产系统，并以高可用设计原则与账单/流量成本治理收尾。

## 版权与许可

版权所有 © 2026 AgentDevHub。本项目原创内容版权归 AgentDevHub 所有。上游 open-guides/og-aws 贡献者保留原有版权与署名。本手册基于该项目改编并扩展，按 CC BY-SA 4.0 许可分享；使用与再分发时应保留署名和相同许可。
