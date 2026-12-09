# AWS Cookbook

[中文](README.md) | **English**

### From individual services to highly available production architectures

A Chinese-language AWS handbook for developers, operations engineers and architects. It starts with service selection, introduces security, networking, compute, storage, databases and application integration, then connects those topics through six stages of a web application's architecture evolution.

The book contains **five parts and 14 topic chapters**, plus a preface and reading guide, covering **50 service chapters** with **25 editable vector architecture diagrams**. It supports both structured study and reference during design or troubleshooting. **The book text is in Chinese; this file is its English introduction.**

## Read the book

| Version | PDF | EPUB |
| --- | --- | --- |
| **0.1** | [Download PDF](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.pdf) · Desktop reading and printing | [Download EPUB](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.epub) · Phones and ebook readers |

[All releases](https://github.com/agentdevhub/aws-cookbook/releases) · [Download checksums](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/SHA256SUMS)

## What the book covers

- **Services and selection**: Core concepts, use cases and trade-offs that help readers form a working map of AWS.
- **Practical problems**: Service chapters combine best practices, limitations and examples using AWS CLI, Boto3, IAM policies and infrastructure configuration.
- **How services work together**: Architecture diagrams explain network boundaries, component relationships and data flows, with editable sources included.
- **Architecture as an application grows**: A single-node application evolves through database separation, load balancing, caching, security, observability and asynchronous processing.

## Chapter guide

The [preface and reading guide](00-preface/index.md) explain the book's scope, diagram conventions and reading paths.

### Part I · Overview and operations foundations

| Chapter | Topics |
| --- | --- |
| [1 · AWS overview and service selection](01-general-overview/index.md) | Infrastructure, service categories, selection matrices and vendor lock-in. |
| [2 · Infrastructure management and operations](02-operations-and-career/index.md) | Multiple accounts, CLI, Boto3, infrastructure as code, operations principles and certifications. |

### Part II · Security, networking and storage foundations

| Chapter | Topics |
| --- | --- |
| [3 · Security, identity and compliance](03-security-identity/_index.md) | IAM, KMS, ACM and WAF: permissions, encryption keys, certificates and application protection. |
| [4 · Networking and content delivery](04-networking-cdn/_index.md) | VPC, Elastic IPs, load balancing, Route 53, CloudFront and Direct Connect. |
| [5 · Cloud storage](05-storage/_index.md) | S3, Glacier, EBS and EFS: choosing between object, archive, block and file storage. |

### Part III · Compute, databases, containers and serverless

| Chapter | Topics |
| --- | --- |
| [6 · Elastic compute and batch processing](06-compute/_index.md) | EC2, AMIs, Auto Scaling, Elastic Beanstalk and Batch. |
| [7 · Databases and in-memory caching](07-databases-caching/_index.md) | RDS engines, Aurora, DynamoDB and ElastiCache, with data-layer selection and operations practices. |
| [8 · Containers and serverless computing](08-containers-serverless/_index.md) | ECS, EKS, Fargate, Lambda, API Gateway and Step Functions. |

### Part IV · Integration, analytics, governance and devices

| Chapter | Topics |
| --- | --- |
| [9 · Messaging, events and email](09-messaging-integration/_index.md) | SQS, SNS and SES: decoupling with queues, event notifications and email delivery. |
| [10 · Big data, streaming and business intelligence](10-analytics-streaming/_index.md) | Kinesis Data Streams, Data Firehose, EMR, Redshift and QuickSight. |
| [11 · Observability and operations automation](11-governance-automation/_index.md) | CloudWatch, CloudFormation and migration considerations following the retirement of OpsWorks. |
| [12 · Mobile and IoT](12-mobile-iot/_index.md) | Device Farm, the evolution from Mobile Hub to Amplify, IoT Core and Greengrass. |

### Part V · Architecture evolution and production operations

| Chapter | Topics |
| --- | --- |
| [13 · Six stages of web application architecture](13-architecture-evolution/index.md) | A progression from a single node through database separation, load balancing and scaling, caching and protection, observability, and asynchronous workers, explaining why each component is introduced. |
| [14 · High availability and cost optimization](14-ha-and-cost/index.md) | Availability design, billing analysis, data transfer and the trade-offs between reliability and cost. |

## Suggested reading paths

1. **New to AWS**: Begin with the preface and Chapters 1–2, then cover security, networking, storage and compute to build a foundation.
2. **Selecting or troubleshooting a service**: Go directly to its chapter and read the limitations, practical advice and linked official documentation.
3. **Studying complete architectures**: Follow Chapter 13, refer back to individual services as needed, then read Chapter 14 on availability and cost.

## Copyright, license and acknowledgments

**Copyright © 2026 AgentDevHub. All original contributions to this project are copyrighted by AgentDevHub.**

This handbook adapts and extends [The Open Guide to Amazon Web Services (open-guides/og-aws)](https://github.com/open-guides/og-aws), including Chinese content, reorganized chapters, updated explanations, examples and architecture diagrams. Upstream contributors retain their copyrights and attribution. Handbook content is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), requiring attribution and the same license for adaptations. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

Ebook typesetting uses [pdf-book-exporter](https://github.com/rootsongjc/pdf-book-exporter); architecture diagram tooling uses [next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io). Third-party software and trademarks retain their own terms. This is not an official AWS publication.
