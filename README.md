# AWS 实战手册

**中文** | [English](README.en.md)

### 从核心单服务原理到高可用生产架构

一本面向中文开发者、运维工程师与架构师的 AWS 实践手册。以服务选型为起点，逐步介绍安全、网络、计算、存储、数据库与应用集成，再通过一套 Web 应用的六阶段演进，把分散的服务知识串联为完整的架构设计过程。

全书分为 **五大部分、14 个主题章节**，另含前言与阅读指南，覆盖 **50 个服务章节**，配有 **25 张可编辑矢量架构图**。正文为中文，适合系统学习，也适合作为日常设计与排障的查阅手册。

## 下载阅读

| 版本 | PDF | EPUB |
| --- | --- | --- |
| **0.1** | [下载 PDF](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.pdf) · 适合桌面阅读与打印 | [下载 EPUB](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.epub) · 适合手机与电子阅读器 |

[查看全部版本](https://github.com/agentdevhub/aws-cookbook/releases) · [下载完整性校验文件](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/SHA256SUMS)

## 本书讲什么

- **理解服务与选型**：说明核心概念、适用场景与服务之间的取舍，帮助读者建立 AWS 知识结构。
- **把知识用于实际问题**：服务章节包含最佳实践、常见限制与应用示例，结合 AWS CLI、Boto3、IAM 策略及基础设施配置讲解。
- **看清多服务如何协作**：用架构图呈现网络边界、组件关系与数据流，并提供可编辑图源。
- **沿着业务增长理解架构演进**：从单节点应用出发，依次讨论数据库拆分、负载均衡、缓存、安全、可观测性与异步处理。

## 章节导览

[前言与阅读指南](00-preface/index.md)介绍本书的适用范围、图例与阅读方式。

### 第一部分 · 全局认知与运维基础

| 章节 | 内容说明 |
| --- | --- |
| [第 1 章 · AWS 全局概览与服务选型](01-general-overview/index.md) | 建立云服务全景，理解基础设施、服务分类、选型矩阵与厂商锁定。 |
| [第 2 章 · 基础设施管理与运维](02-operations-and-career/index.md) | 介绍多账户管理、CLI、Boto3、基础设施即代码、运维思路与认证体系。 |

### 第二部分 · 安全、网络与存储基石

| 章节 | 内容说明 |
| --- | --- |
| [第 3 章 · 安全、身份与合规](03-security-identity/_index.md) | 通过 IAM、KMS、ACM 与 WAF 理解身份权限、密钥、证书和应用防护。 |
| [第 4 章 · 网络架构与内容分发](04-networking-cdn/_index.md) | 覆盖 VPC、弹性 IP、负载均衡、Route 53、CloudFront 与 Direct Connect。 |
| [第 5 章 · 云存储](05-storage/_index.md) | 比较 S3、Glacier、EBS 与 EFS，理解对象、归档、块与文件存储的用途。 |

### 第三部分 · 计算、数据库、容器与无服务器

| 章节 | 内容说明 |
| --- | --- |
| [第 6 章 · 弹性计算与批处理](06-compute/_index.md) | 介绍 EC2、AMI、Auto Scaling、Elastic Beanstalk 与 Batch 的使用场景。 |
| [第 7 章 · 数据库与内存缓存](07-databases-caching/_index.md) | 覆盖 RDS 各引擎、Aurora、DynamoDB 与 ElastiCache，讨论数据层选型与运行实践。 |
| [第 8 章 · 容器与无服务器计算](08-containers-serverless/_index.md) | 串联 ECS、EKS、Fargate、Lambda、API Gateway 与 Step Functions。 |

### 第四部分 · 应用集成、大数据、治理与终端

| 章节 | 内容说明 |
| --- | --- |
| [第 9 章 · 消息、事件与邮件](09-messaging-integration/_index.md) | 使用 SQS、SNS 与 SES 理解队列解耦、事件通知与邮件发送。 |
| [第 10 章 · 大数据、实时流与商业智能](10-analytics-streaming/_index.md) | 覆盖 Kinesis Data Streams、Data Firehose、EMR、Redshift 与 QuickSight。 |
| [第 11 章 · 可观测性与运维自动化](11-governance-automation/_index.md) | 介绍 CloudWatch、CloudFormation，以及 OpsWorks 退役后的迁移思路。 |
| [第 12 章 · 移动端与物联网](12-mobile-iot/_index.md) | 讨论 Device Farm、Mobile Hub 向 Amplify 的演进，以及 IoT Core 与 Greengrass。 |

### 第五部分 · 架构演进与生产治理

| 章节 | 内容说明 |
| --- | --- |
| [第 13 章 · Web 应用架构六阶演进](13-architecture-evolution/index.md) | 从单节点到数据库拆分、负载均衡与扩缩容，再到缓存防护、可观测性与异步工作进程，逐步解释引入组件的原因。 |
| [第 14 章 · 高可用与成本优化](14-ha-and-cost/index.md) | 将可用性设计与账单分析结合，讨论可靠性、数据传输及成本之间的取舍。 |

## 怎样阅读

1. **初次接触 AWS**：从前言和第 1–2 章开始，再依次阅读安全、网络、存储与计算，建立基础概念。
2. **正在做服务选型或排障**：直接查阅对应服务章节，结合限制、实践建议与官方文档链接阅读。
3. **希望理解完整架构**：以第 13 章为主线，遇到具体服务时回查前文，最后阅读第 14 章的高可用与成本分析。

## 版权、许可与致谢

**版权所有 © 2026 AgentDevHub。本项目原创内容版权归 AgentDevHub 所有。**

本手册基于 [The Open Guide to Amazon Web Services（open-guides/og-aws）](https://github.com/open-guides/og-aws) 改编与扩展，包括中文内容、章节重组、更新说明、应用示例与架构图。上游贡献者保留其原有版权与署名。本手册内容按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 分享，使用时须署名，改编作品须以相同许可分享。详见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。

电子书排版使用 [pdf-book-exporter](https://github.com/rootsongjc/pdf-book-exporter)，架构图工具使用 [next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io)。第三方软件与商标受各自条款约束。本手册不是 AWS 官方出版物。
