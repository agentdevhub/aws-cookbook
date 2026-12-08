---
title: AWS 全局概览与服务选型全景
weight: 10
part_id: part-overview
---

## 何时选择 AWS

[Amazon Web Services（AWS）](https://aws.amazon.com/) 是全球市场份额领先的公有云计算平台。从部署形态看，云计算通常分为公有云（Public Cloud）、私有云（Private Cloud）和混合云（Hybrid Cloud）：AWS 属于面向所有组织开放的公有云，私有云运行在单一大型组织内部，而大量企业采用私有云与公有云并存的混合云架构。

从服务交付层次看，AWS 的核心基石是基础设施即服务（IaaS，Infrastructure-as-a-Service），即按需提供虚拟机、存储与网络资源；同时 AWS 也提供平台即服务（PaaS，Platform-as-a-Service，如托管应用运行环境）以及部分软件即服务（SaaS，Software-as-a-Service）产品。从财务模型看，采用 IaaS 将传统固定资产资本性支出（CapEx）转化为随用量浮动的运营支出（OpEx），但部分预付类合约（如 [Reserved Instances](https://aws.amazon.com/ec2/purchasing-options/reserved-instances/) 或全预付 Savings Plans）在财务核算上仍可能计入 CapEx。截至 2020 年第一季度，AWS 过去 12 个月（TTM）营收为 \$375.49 亿，约占 Amazon 总营收的 14%；截至 2025/2026 年，AWS 年化营收规模已突破千亿美元量级。

### 适合采用 AWS 的典型条件

如果团队同时满足以下条件，AWS 通常是务实且稳妥的选择：

- 业务系统具备可预见的弹性扩展需求。
- 团队具备一定的底层基础设施与云运维工程能力。
- 需要极高的架构灵活性与可组合的底层原语。
- 尚未被其他非 AWS 基础设施深度绑定。
- 不存在禁止使用公有云的内部治理、行业监管或合规限制。
- 技术栈并非以 Microsoft 生态为核心。
- 没有必须选用 Google Cloud（如特定数据或 AI 生态）的明确前提。
- 能够承担、精细化管控或通过商务谈判优化 AWS 相对偏高的目录价格。

上述条件中只要有一项不成立，就值得认真评估其他替代方案。在工程实践中，绝大多数科技初创公司和大量现代化大型企业都在使用 AWS，同时许多传统大型企业正分阶段将内部机房负载迁移至 AWS、Microsoft Azure 或 Google Cloud。关于 AWS 账单拆分与成本优化，详见第 14 章《高可用设计与账单成本治理》。

### 超越 EC2：正确认识服务广度

多数初次接触 AWS 的工程师只熟悉 `EC2` 虚拟机、`S3` 对象存储以及负载均衡器（CLB / ALB）。但 AWS 的产品线早已远超基础 IaaS。许多团队未能充分发挥 AWS 托管服务的价值，往往源于服务数量快速膨胀、概念新颖且复杂度高、命名体系令人困惑，以及对专有服务厂商锁定（Lock-in）的顾虑。技术决策者需要建立对 AWS 服务版图的系统认知，才能在「自建可控」与「托管提效」之间做出清醒权衡。

### AWS 与其他云平台及托管形态对比

{{< callout important "多云与平台形态选型对比" >}}
在启动新架构前，先明确业务是否真的需要 IaaS 级精细控制，再决定是采用 AWS、其他公有云、PaaS 还是传统托管机房。
{{< /callout >}}

- **Google Cloud Platform（GCP）**：[GCP](https://cloud.google.com/) 起步晚于 AWS，但依托 Google 的基础设施积累与全球骨干网，市场份额持续增长（Spotify 从 AWS 迁移至 GCP 是业内著名案例）。GCP 与 AWS 并非一一对应，例如 GCP 的 [Vision](https://cloud.google.com/vision/)、[Speech](https://cloud.google.com/speech/) 和 [Natural Language](https://cloud.google.com/natural-language/) 等机器学习 API 以及 BigQuery 在部分场景极具吸引力。架构层面有一个关键差异：GCP 的 [VPC 默认是全局（Global）的](https://cloud.google.com/vpc/)，子网按区域划分，并支持通过 [Shared VPC](https://cloud.google.com/compute/docs/shared-vpc/) 在多个 Project 间共享同一套 VPC（同时也支持 [VPC Peering](https://cloud.google.com/compute/docs/vpc/vpc-peering)）；而 AWS 的 VPC 严格限定在单个 Region 内，跨 Region 互联需借助 VPC Peering 或 Transit Gateway（跨账号共享子网则需借助 AWS RAM）。若系统从第一天就面向全球多地域复制，GCP 的全局网络模型具备天然优势。
- **Microsoft Azure**：[Azure](https://azure.microsoft.com/) 是以 Microsoft 技术栈（Windows Server、.NET、Active Directory、SQL Server）为主的企业的事实标准，同时对 Linux 与云原生工作负载的支持也已非常成熟。
- **中国大陆市场**：AWS 在中国大陆的市场份额相对较小（由光环新网与西云数据分别运营北京与宁夏区域），中国本土公有云市场由 [阿里云（Alibaba Cloud）](https://www.alibabacloud.com/) 主导。
- **超大规模自建基础设施**：当业务达到极大规模时，部分企业会选择离开公有云自建数据中心以压降长期基础设施成本，典型案例是 Dropbox 将海量存储负载从 AWS 迁回自建机房。
- **轻量级云厂商**：[DigitalOcean](https://www.digitalocean.com/) 等云厂商提供更简洁的控制台体验、更低的基础价格与更直接的技术支持，但在产品广度、生态成熟度与企业级治理能力上无法与 AWS 抗衡。
- **传统托管服务商**：[Rackspace](https://www.rackspace.com/) 等传统托管商也提供公有云与混合云方案。
- **AWS 与 PaaS 对比**：如果目标仅仅是快速上线一个结构简单的 Web 服务并尽可能减少运维投入，[Heroku](https://www.heroku.com/) 等纯 PaaS 平台通常比 AWS 省心。AWS 自家的传统 PaaS 方案 `Elastic Beanstalk` 在简单场景下依然偏重（2021 年后 AWS 推出了更轻量的托管容器服务 `AWS App Runner`，降低了简单 Web 应用的托管门槛）。
- **AWS 与传统虚拟主机（Web Hosting）对比**：如果只是托管静态博客或企业官网且短期内不打算演进为复杂应用，传统虚拟主机或静态托管平台往往足够。
- **AWS 与物理服务器托管（Managed Hosting）对比**：租用托管商维护的物理机并自主部署软件，适合因遗留系统、极致硬件性能或特殊合规要求必须直接掌控物理设备的企业；但对大多数研发驱动型初创公司而言，这种模式过于沉重。

### 复杂度与地理覆盖

AWS 能够支撑系统扩展至全球顶级互联网公司的规模，但代价是学习曲线陡峭。即便是一个看似简单的生产部署，要在 AWS 上做到安全、高可用且成本可控，所需的底层知识深度也远超 Heroku 或 DigitalOcean。

地理覆盖方面，AWS 在北美、南美、欧洲、东亚、东南亚、澳洲、印度与中东等地区持续扩建数据中心集群。截至 2025/2026 年，AWS 全球基础设施已覆盖 **39 个地理区域（Regions）**、**120 余个可用区（Availability Zones）** 以及数百个**边缘站点（Edge Locations / PoPs）**，并延伸出面向超低延迟与 5G 边缘场景的 Local Zones 和 Wavelength Zones。最新区域清单与规划见 [AWS Global Infrastructure](https://aws.amazon.com/about-aws/global-infrastructure/) 与 [Regions and Availability Zones 文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-regions-availability-zones.html#concepts-available-regions)。如果业务对物理距离和端到端延迟极度敏感（例如实时竞价广告交易平台 Ad Exchange），选型前必须实测目标 AWS Region 与对端机房之间的网络延迟。

### 厂商锁定（Lock-in）评估

{{< callout important "将厂商锁定视为显式架构与商业决策" >}}
使用的 AWS 专有托管服务越多，未来迁移至其他云厂商或自建机房所需投入的研发与资金成本就越高。厂商锁定本身未必是错误，但必须在架构评审时显式权衡成本失控（「[Cloud Jail](https://review.firstround.com/the-three-infrastructure-mistakes-your-company-must-not-make/)」风险）、业务连续性与竞争关系。
{{< /callout >}}

不同 AWS 服务的锁定程度存在显著梯度：

- **低锁定（易迁移）**：`EC2` 虚拟机、`RDS`（MySQL / PostgreSQL）、`EMR`、`ElastiCache`（Valkey / Redis / Memcached）以及 `EKS`（标准 Kubernetes）均基于通用开源软件或标准虚拟化形态，具备对等的开源或跨云替代品。
- **中等锁定（需配置重写）**：负载均衡器（ALB / NLB）、`IAM` 权限策略、`VPC` 网络编排与 `Route 53` 等服务属于 AWS 专有接口，但其他主流云厂商均提供高度相似的等价组件，迁移主要涉及基础设施代码重写。
- **高锁定（深度架构耦合）**：`Lambda`、`API Gateway`、`Kinesis`、`Redshift` 与 `DynamoDB` 等服务没有完全对等的开源或跨云替代品，围绕它们设计的架构在跨云迁移时往往需要重写核心业务逻辑。

### 多云组合、混合云与典型客户

许多中大型企业会将 AWS 与其他云服务或托管机房组合使用，例如将遗留系统或敏感核心数据保留在托管机房，外围业务运行在 AWS，或者仅使用 `Amazon S3` 承担对象存储。但在从零起步的初创项目里，通常建议先聚焦单一云平台（AWS 或 GCP）以降低运维复杂度。

在大型企业场景中，将本地私有云/机房与公有云打通的 [混合云（Hybrid Cloud）](https://aws.amazon.com/enterprise/hybrid/) 架构十分普遍，常见形态包括 AWS Outposts / Direct Connect，或结合 IBM、Microsoft Azure Stack、NetApp、Dell EMC 等企业级方案。各主流云厂商均拥有大量头部标杆客户，可参阅官方案例库：

- **AWS**：[官方客户案例](https://aws.amazon.com/solutions/case-studies/) 涵盖 Netflix、Pinterest、Airbnb、Expedia、Yelp、Zynga、Comcast、Nokia、Bristol-Myers Squibb 等（Spotify 早期也是大客户，后迁至 GCP）。
- **Microsoft Azure**：[官方客户案例](https://azure.microsoft.com/en-us/case-studies/) 包括 NBC Universal、3M、Honeywell 等。
- **Google Cloud**：[官方客户案例](https://cloud.google.com/customers/) 包括 Snapchat、Best Buy、Domino's、Sony Music 等。

## 服务选型全景与分类

AWS 提供的独立云服务数量已从早期的一百余项扩展至如今的 **200 余项**（完整目录见 [AWS Cloud Products](https://aws.amazon.com/products/)）。现实中，绝大多数企业只重度使用其中少数核心服务，轻度使用另外几个，其余绝大多数服务完全不会触及。

{{< callout warning "警惕不成熟或过度封装的服务" >}}
并非 AWS 推出的每一个新服务都适合立刻上生产。部分服务适用面过窄、早期版本成熟度不足、设计过于封闭（Opinionated）或存在隐蔽配额限制，有时自建标准开源方案反而更稳妥。以下分类同时标注了各服务的**锁定风险**与 **2025/2026 最新演进或退役状态**。
{{< /callout >}}

### 必知核心基础设施（Must-know Infrastructure）

绝大多数中小团队在起步阶段必须首先掌握以下基础设施服务（即使暂时不用，也要了解其边界以便做正确决策）：

- **IAM**：账号、身份与权限控制体系，必须在启用 AWS 的第一天就规划好账号隔离与权限边界。
- **EC2 及其核心配套组件**：云服务器与底层计算套件，包括 `AMI`（系统镜像）、`Load Balancers`（传统 CLB 已退役停售，现代主力为 `ALB` 与 `NLB`）、`Auto Scaling`（按负载自动扩缩容）、`EBS`（网络块存储卷）以及 `Elastic IP`（静态公网 IPv4 地址）。
- **S3**：高持久性对象存储服务，云上数据湖与静态文件存储的事实标准。
- **Route 53**：高可用权威 DNS 解析与域名注册服务。
- **VPC**：虚拟私有网络、子网路由与安全组隔离，所有现代 AWS 账号均默认运行在 VPC 之内。
- **CloudFront**：全球内容分发网络（CDN）。
- **CloudWatch**：基础指标监控、日志汇聚与告警通知平台。

### 托管开源与商业软件（Managed Services）

这些服务对应原本需要自建运维的成熟软件，由 AWS 承担部署、补丁、备份与主从故障转移：

- **RDS**：托管关系型数据库（MySQL、PostgreSQL、MariaDB、Oracle、SQL Server 以及 AWS 自研云原生引擎 `Amazon Aurora`）。
- **EMR**：托管 Hadoop / Spark / Hive / Flink 大数据集群。
- **Elasticsearch（现更名为 [Amazon OpenSearch Service](https://aws.amazon.com/opensearch-service/)）**：原 Amazon Elasticsearch Service 已于 2021 年更名为 Amazon OpenSearch Service，支持开源 OpenSearch 引擎与旧版 Elasticsearch 兼容，并新增 Serverless 模式。
- **ElastiCache**：托管内存缓存服务，支持 `Valkey`（Redis 开源分支，AWS 当前主推）、`Redis OSS` 与 `Memcached`，并提供 Serverless 形态。

### 可选但关键的基础设施（Optional but Important）

以下组件非常实用，但在部分团队存在成熟的跨云替代方案（如 Terraform、自建监控追踪），建议按需评估：

- **Lambda**（高锁定）：无服务器（Serverless）函数计算，适合事件驱动与轻量异步任务。
- **CloudTrail**：AWS API 调用日志与安全审计核心组件，常被新手忽略但必须在建号初期即开启。
- **CloudFormation**（高锁定、重框架）：通过声明式模板编排整套 AWS 资源（跨云替代品如 Terraform / OpenTofu）。
- **Elastic Beanstalk**（重框架）：托管 PaaS 应用部署平台，支持 Java、.NET、PHP、Node.js、Python、Ruby、Go 与 Docker。
- **EFS**：兼容 NFSv4.1 的弹性托管网络文件系统，可跨多台 EC2/容器并发挂载。
- **ECS**（高锁定、重框架）：AWS 原生容器编排服务（也可以直接在 EC2 上运行 Docker）。
- **EKS**（重框架）：托管 Kubernetes 控制平面，现已支持 EKS Auto Mode 与 Pod Identity。
- **ECR**（中锁定）：托管私有 OCI / Docker 容器镜像仓库。
- **AWS Config**：AWS 资源配置清单、变更历史追踪与合规规则检查。
- **AWS X-Ray**：面向微服务与分布式架构的调用链追踪与性能诊断工具（现已深度整合入 CloudWatch Application Signals 与 OpenTelemetry 生态）。

### 专用场景基础设施（Special-purpose Infrastructure）

以下服务面向特定技术场景，且多数采用 AWS 专有架构，引入前需评估厂商锁定成本：

- **DynamoDB**（高锁定）：超低延迟全托管 NoSQL 键值与文档数据库。
- **Glacier**（高锁定）：极低成本冷数据归档存储（现已全面整合为 `Amazon S3 Glacier` 系列存储类型，包括 Instant Retrieval、Flexible Retrieval 与 Deep Archive）。
- **Kinesis**（高锁定）：实时流数据与分布式日志接入服务；其中原 Kinesis Data Firehose 已于 2024 年更名为 **Amazon Data Firehose**。
- **SQS**（中锁定）：全托管分布式消息队列服务（支持 Standard 与 FIFO 队列）。
- **Redshift**（高锁定）：列式大规模并行分析型数据仓库（现支持 Redshift Serverless）。
- **QuickSight**：全托管商业智能（BI）可视化分析服务。
- **SES**：面向事务通知与营销邮件的高送达率邮件收发服务。
- **API Gateway**（高锁定）：托管 REST / HTTP / WebSocket API 代理、限流与鉴权网关。
- **AWS IoT**（高锁定）：面向设备与客户端的 HTTP、WebSockets 与 MQTT 双向通信与设备管理平台。
- **AWS WAF**（中锁定）：集成于 CloudFront、ALB、API Gateway 等入口的 Web 应用防火墙。
- **KMS**（中锁定）：托管加密密钥创建、轮换与审计服务。
- **Amazon Inspector**：自动化漏洞与安全合规持续扫描服务（支持 EC2、ECR 镜像与 Lambda 函数）。
- **Trusted Advisor**：自动化成本优化、安全基线、容错与配额检查建议服务。
- **AWS Certificate Manager（ACM）**：面向 AWS 托管服务的 SSL/TLS 证书签发与自动续期服务。
- **AWS Fargate**（中锁定）：面向 ECS 与 EKS 的无服务器容器计算引擎，无需管理底层 EC2 节点。

### 复合型业务与 AI 服务（Compound Services）

这类服务直接解决高阶业务问题，若团队已有成熟的自研平台则未必需要引入：

- **Amazon Machine Learning**（已退役）：早期入门级机器学习分类/回归服务已停止向新用户开放，全面由 **[Amazon SageMaker](https://aws.amazon.com/sagemaker/)**（端到端 ML 平台）与 **[Amazon Bedrock](https://aws.amazon.com/bedrock/)**（生成式 AI 基础模型托管）承接。
- **Amazon Lex**：自动语音识别（ASR）与自然语言理解（NLU）对话机器人引擎。
- **Amazon Polly**：云端文本转语音（TTS）服务。
- **Amazon Rekognition**：图像与视频计算机视觉识别服务。
- **AWS Data Pipeline**（已废弃/逐步下线，高锁定、重框架）：早期托管 ETL 编排服务，现已被 **AWS Glue**、**Amazon EventBridge** 与 **AWS Step Functions** 全面替代。
- **Amazon SWF**（高锁定、重框架）：早期分布式工作流状态追踪引擎，新项目应优先选用 **AWS Step Functions**。
- **Amazon Lumberyard**（已开源演进，高锁定、重框架）：早期 3D 游戏引擎，后续已演进并捐赠为开源项目 Open 3D Engine（O3DE）。

### 移动端与应用开发服务（Mobile / App Development）

- **Amazon SNS**：发布/订阅消息总线与移动端推送通知服务。
- **Amazon Cognito**（高锁定、重框架）：面向最终用户的身份认证、用户池管理与社交/OIDC 联合登录服务。
- **AWS Device Farm**：真机云端移动端与浏览器兼容性测试平台。
- **Amazon Mobile Analytics**（已退役）：早期移动应用分析服务，后续演进至 Amazon Pinpoint 及第三方/自建分析体系。
- **AWS Mobile Hub**（已退役演进，重框架）：早期移动应用整合框架，已正式演进并全面由 **[AWS Amplify](https://aws.amazon.com/amplify/)** 替代。

### 企业级办公与混合 IT 服务（Enterprise Services）

适用于有较重企业 IT 或混合办公需求的组织；多数初创与中小团队更倾向使用 Google Workspace、Microsoft 365 或 Box 等 SaaS 产品：

- **Amazon AppStream 2.0**：将 Windows / Linux 桌面应用通过浏览器流式分发到多端。
- **Amazon WorkSpaces**：云端托管虚拟桌面（VDI）。
- **Amazon WorkDocs**（原 Zocalo，已停服/逐步下线）：企业文档协同共享服务，AWS 已停止新客户接入并进入退市周期。
- **Amazon WorkMail**：企业托管邮件与日历服务。
- **AWS Directory Service**：云端托管 Microsoft Active Directory 服务。
- **AWS Direct Connect**：打通企业机房/办公室与 AWS 之间的物理专线连接。
- **AWS Storage Gateway**：连接本地机房 IT 系统与 AWS 云存储的混合存储网关。
- **AWS Service Catalog**：企业内部标准化 IT 服务模板审批与合规分发目录。

### 通常无需优先掌握的服务（Probably-don't-need-to-know）

根据社区长期调研与工程实践，以下服务使用面极窄或已有更成熟的业界主流替代品：

- **AWS Snowball**：通过加固物理硬件设备离线寄送 PB 级数据进出 AWS（现代主力为 Snowball Edge）。
- **AWS Snowmobile**（已下线）：早期用于 EB 级数据迁移的 48 英尺卡车数据中心，现已从 AWS 活跃目录中下线，超大规模迁移主要依靠高速 Direct Connect 专线与 Snowball 集群。
- **AWS CodeCommit**：托管 Git 仓库服务。大多数团队已使用 GitHub、GitLab 或 Bitbucket（注：AWS 曾于 2024 年 7 月暂停 CodeCommit 新用户开通，但在企业客户强烈反馈下，已于 2025 年 11 月宣布恢复全面可用并重新开放新用户注册）。
- **AWS CodePipeline**（重框架）：CI/CD 流水线编排服务，许多团队更偏好 GitHub Actions、GitLab CI 或 Jenkins。
- **AWS CodeDeploy**（重框架）：面向 EC2、Lambda 与 ECS 的自动化代码发布工具，同样常被已有发布系统替代。
- **AWS OpsWorks**（已退役，重框架）：原基于 Chef / Puppet Enterprise 的配置管理服务，OpsWorks Stacks 已于 2024 年 5 月正式结束生命周期（EOL），官方迁移路径为 **AWS Systems Manager**、CloudFormation 或 Terraform。

如需用更通俗的对照方式快速理解各 AWS 服务定位，可参考社区维护的 [AWS in Plain English](https://www.expeditedssl.com/aws-in-plain-english)。

## AWS 生态工具与周边市场全景

云基础设施与大数据周边生态极为庞大，几乎无人能够跟踪全部产品。下图汇总了 AWS 实践者高频使用的周边工具与第三方服务全景，覆盖监控、日志、配置管理、CI/CD、安全审计与数据工程等关键领域，供横向选型参考。

{{< figure src="aws-market-landscape.png" caption="AWS 生态周边工具与第三方服务全景" >}}

## 跨服务通用核心概念

跨多个 AWS 服务的底层规范汇总在官方 [AWS General Reference](https://docs.aws.amazon.com/general/latest/gr/Welcome.html) 中，核心概念包括四项：

- **区域（Regions）**：相互完全隔离的地理区域，用于贴近用户降低网络延迟、满足数据驻留合规要求或实现跨地域容灾。区域列表与支持服务对照见 [AWS Regions and Endpoints](https://docs.aws.amazon.com/general/latest/gr/rande.html)。
- **可用区（Availability Zones，AZs）**：单个 Region 内彼此物理隔离的故障域，是构建高可用架构（Multi-AZ）的首选基础。每个 AZ 由一个或多个独立数据中心构成，拥有独立供电、制冷与物理安防，在物理距离上相互分隔以抵御局部自然灾害，同时通过高带宽、超低延迟的私有光纤互联。现代 AWS Region 均至少包含 3 个 AZ。
- **服务端点（Service Endpoints）**：每个 AWS 服务在各个 Region 均暴露独立的 API 接入域名（Endpoint）。不同服务的 Endpoint 命名与可用区域不同，并非所有服务都在全部 Region 可用，使用前需查阅官方区域服务表。
- **Amazon Resource Names（ARNs）**：全局唯一标识任意 AWS 资源的标准字符串，统一以 `arn:` 开头（常见格式为 `arn:partition:service:region:account-id:resource-type/resource-id`），广泛用于 IAM 策略授权、CloudFormation 引用与跨服务事件路由，详细语法见 [IAM ARN 参考文档](https://docs.aws.amazon.com/general/latest/gr/aws-arns-and-namespaces.html)。

下图展示了 AWS 从全球边缘节点（Route 53 / CloudFront）到区域级 VPC 与多可用区计算/存储隔离的整体基础设施层级：

{{< figure src="arch-global-infra.svg" caption="AWS 全球基础设施层级与边缘分发架构（Region / AZ / VPC / Edge）" >}}

## 主流云厂商与开源方案能力对照矩阵

多数 AWS 服务在 Google Cloud、Microsoft Azure、Google 内部基础设施以及开源生态中都能找到大致对应的组件。下表给出横向映射关系（各产品在一致性模型、配额和高级特性上存在细微差异，选型时不可简单画等号）。

{{< table title="主流云厂商与开源方案能力对照矩阵（Service Matrix）" >}}
| 服务类别 | AWS | Google Cloud | Google 内部 | Microsoft Azure | 其他厂商 | 开源自建方案 | OpenStack |
|---|---|---|---|---|---|---|---|
| 虚拟服务器 | EC2 | Compute Engine (GCE) | - | Virtual Machine | DigitalOcean | OpenStack | Nova |
| PaaS 应用平台 | Elastic Beanstalk / App Runner | App Engine | App Engine | App Service (Web Apps) | Heroku, AppFog, OpenShift | Meteor, AppScale, Cloud Foundry, Convox | - |
| Serverless 与微服务 | Lambda, API Gateway | Cloud Functions / Cloud Run | - | Azure Functions | PubNub Blocks, Auth0 Webtask | Kong, Tyk | Qinling |
| 容器与集群编排 | ECS, EKS, Fargate | GKE (Kubernetes Engine) | Borg, Omega | AKS (Container Service) | - | Kubernetes, Mesos, Aurora | Zun |
| 对象存储 | S3 | Cloud Storage | GFS / Colossus | Storage Account (Blob) | DigitalOcean Spaces | Swift, HDFS, MinIO | Swift |
| 块存储 | EBS | Persistent Disk | - | Managed Disks (Storage Account) | DigitalOcean Volumes | Ceph, NFS | Cinder |
| 关系型数据库 | RDS / Aurora | Cloud SQL | - | Azure SQL Database | - | MySQL, PostgreSQL | Trove |
| 分布式分片 RDBMS | Aurora DSQL | Cloud Spanner | F1, Spanner | Azure Database for PostgreSQL Hyperscale (Citus) | - | CrateDB, CockroachDB | - |
| 宽列数据库（Bigtable） | - | Cloud Bigtable | Bigtable | - | - | HBase | - |
| 键值与文档存储 | DynamoDB | Firestore / Cloud Datastore | Megastore | Cosmos DB (Tables / DocumentDB) | - | Cassandra, CouchDB, RethinkDB, Redis | - |
| 内存缓存 | ElastiCache | Memorystore (原 App Engine Memcache) | - | Azure Cache for Redis | - | Valkey, Memcached, Redis | - |
| 全文检索 | CloudSearch, OpenSearch Service (原 Elasticsearch) | - | - | Azure AI Search | Algolia, QBox, Elastic Cloud | OpenSearch, Elasticsearch, Solr | - |
| 数据仓库 | Redshift | BigQuery | Dremel | Azure Synapse (原 SQL Data Warehouse) | Oracle, IBM, SAP, HP 等 | Greenplum | - |
| 商业智能（BI） | QuickSight | Looker Studio (原 Data Studio) | - | Power BI | Tableau | - | - |
| 分布式锁管理 | DynamoDB（弱锁实现） | - | Chubby | Storage Account Lease Blobs | - | ZooKeeper, etcd, Consul | - |
| 消息代理 | SQS, SNS, IoT Core | Pub/Sub | PubSub2 | Service Bus | - | RabbitMQ, Kafka, ZeroMQ | - |
| 实时流与分布式日志 | Kinesis / Data Firehose | Dataflow | PubSub2 | Event Hubs | - | Kafka Streams, Apex, Flink, Spark Streaming, Storm | - |
| 批处理与 MapReduce | EMR | Dataproc | MapReduce | HDInsight, Data Lake Analytics | Qubole | Hadoop, Spark | - |
| 监控与告警 | CloudWatch | Cloud Monitoring (原 Stackdriver) | Borgmon | Azure Monitor | - | Prometheus | - |
| 分布式链路追踪 | X-Ray | Cloud Trace (原 Stackdriver Trace) | Dapper | Application Insights | Datadog, New Relic, Epsagon | Zipkin, Jaeger, OpenTelemetry | - |
| 时序指标管理 | Amazon Managed Service for Prometheus | Cloud Monitoring | Borgmon, TSDB | Application Insights | - | Graphite, InfluxDB, OpenTSDB, Grafana, Riemann, Prometheus | - |
| 内容分发网络（CDN） | CloudFront | Cloud CDN | - | Azure Front Door / CDN | Akamai, Fastly, Cloudflare, Limelight | Apache Traffic Server | - |
| 负载均衡器 | ALB / NLB / CLB | Cloud Load Balancing | GFE | Load Balancer, Application Gateway | - | Nginx, HAProxy, Apache Traffic Server | - |
| 域名解析（DNS） | Route 53 | Cloud DNS | - | Azure DNS | - | BIND | - |
| 邮件收发 | SES | - | - | - | SendGrid, Mandrill, Postmark | - | - |
| Git 代码托管 | CodeCommit | Cloud Source Repositories | - | Azure DevOps Repos (原 VSTS) | GitHub, Bitbucket | GitLab | - |
| 用户身份认证 | Cognito | Firebase Authentication | - | Microsoft Entra ID (原 Azure AD) | - | oauth.io / Keycloak | - |
| 移动应用分析 | Pinpoint (原 Mobile Analytics) | Firebase Analytics | - | App Center (原 HockeyApp) | Mixpanel | - | - |
| 移动应用测试 | Device Farm | Firebase Test Lab | - | Xamarin Test Cloud | BrowserStack, Sauce Labs, Testdroid | - | - |
| SSL/TLS 证书管理 | Certificate Manager (ACM) | Certificate Manager | - | Key Vault Certificates | Let's Encrypt, DigiCert/Symantec, Sectigo/Comodo, GlobalSign | - | - |
| 语音识别与自然语言理解 | Transcribe (ASR), Lex (NLU) | Cloud Speech-to-Text, Natural Language API | - | Azure AI Services | AYLIEN, Ambiverse | Stanford CoreNLP, Apache OpenNLP, Apache UIMA, spaCy | - |
| 文本转语音（TTS） | Polly | Cloud Text-to-Speech | - | Azure AI Speech | Nuance, Vocalware, IBM | Mimic, eSpeak, MaryTTS | - |
| 图像识别 | Rekognition | Cloud Vision API | - | Azure AI Vision | IBM Watson, Clarifai | TensorFlow, OpenCV | - |
| 光学字符识别（OCR） | Textract（文档）, Rekognition（照片） | Cloud Vision API | - | Computer Vision API | - | Tesseract | - |
| 机器翻译 | Amazon Translate | Cloud Translation | - | Azure AI Translator | - | Apertium | - |
| 企业文件共享同步 | WorkDocs（已退市） | Google Drive / Docs | - | OneDrive | Dropbox, Box, Citrix File Share | ownCloud / Nextcloud | - |
| 机器学习平台 | SageMaker, Bedrock (原 ML / DeepLens) | Vertex AI (原 ML Engine / AutoML) | - | Azure Machine Learning | Watson ML | - | - |
| 数据防泄漏（DLP） | Amazon Macie | Sensitive Data Protection (原 Cloud DLP) | - | Microsoft Purview (原 Azure Information Protection) | - | - | - |
{{< /table >}}

关于表中 Google 内部系统的经典架构论文与对比资料，可进一步参阅：[MapReduce 论文](https://research.google/pubs/mapreduce-simplified-data-processing-on-large-clusters/)、[Bigtable 论文](https://research.google/pubs/bigtable-a-distributed-storage-system-for-structured-data/)、[Spanner 论文](https://research.google/pubs/spanner-googles-globally-distributed-database/)，以及 [F1 与 Spanner 对比分析](http://highscalability.com/blog/2013/10/8/f1-and-spanner-holistically-compared.html) 和 [Bigtable 与 Megastore 架构差异](https://perspectives.mvdirona.com/2008/07/google-megastore/)；关于基于 DynamoDB 构建弱分布式锁的实现参考可见 [DynamoDB Lock 示例](https://gist.github.com/ryandotsmith/c95fd21fab91b0823328)。

## AWS 服务成熟度与发布时间线

评估一项 AWS 服务是否适合承担核心生产负载，必须了解其发布时间、成熟度演进与合规覆盖情况。最新官方发布说明见 [AWS Release Notes](https://aws.amazon.com/releasenotes/)，各服务在不同 Region 的可用性见 [Regional Services List](https://aws.amazon.com/about-aws/global-infrastructure/regional-product-services/)。下表汇总了核心 AWS 服务的首次发布时间线与 CLI / HIPAA / PCI-DSS 基线，并对 2025/2026 年的正式可用或退役状态做了同步标注。

{{< table title="AWS 核心服务发布时间、成熟度与合规覆盖一览" >}}
| 服务名称 | 首次发布 | 可用与演进状态 | CLI 支持 | HIPAA 合规 | PCI-DSS 合规 |
|---|---|---|:---:|:---:|:---:|
| [EKS](https://docs.aws.amazon.com/eks/latest/userguide/platform-versions.html) | 2018-06 | 全面可用（GA） | 是[^12] | 是 | 是 |
| [X-Ray](https://aws.amazon.com/xray/) | 2016-12 | 全面可用（GA） | 是 | 是 | 是 |
| [Lex](https://aws.amazon.com/lex/) | 2016-11 | 全面可用（原 Preview） | 是 | 是 | 是 |
| [Polly](https://aws.amazon.com/polly/) | 2016-11 | 全面可用（GA） | 是 | 是 | 是 |
| [Rekognition](https://aws.amazon.com/rekognition/) | 2016-11 | 全面可用（GA） | 是 | 是 | 是 |
| [Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html) | 2016-11 | 全面可用（GA） | 是 | 是 | 是 |
| [Batch](https://docs.aws.amazon.com/batch/latest/userguide/what-is-batch.html) | 2016-11 | 全面可用（GA） | 是 | 是 | 是 |
| [Snowmobile](https://aws.amazon.com/snowmobile/) | 2016-11 | 已下线（原 GA） | 否 | 是 | 是 |
| [Database Migration Service](https://aws.amazon.com/dms/) | 2016-03 | 全面可用（GA） | 是 | 是 | 是 |
| [Certificate Manager](https://aws.amazon.com/certificate-manager/) | 2016-01 | 全面可用（GA） | 是 | 是 | 是 |
| [WAF](https://aws.amazon.com/waf/) | 2015-10 | 全面可用（已演进至 WAF v2） | 是 | 是 | 是 |
| [Data Pipeline](https://aws.amazon.com/datapipeline/) | 2015-10 | 已废弃（迁至 Glue / Step Functions） | 是 | 否 | 否 |
| [OpenSearch (原 Elasticsearch)](https://aws.amazon.com/opensearch-service/) | 2015-10 | 全面可用（已更名） | 是 | 是 | 是 |
| [Snowball](https://aws.amazon.com/snowball/) | 2015-10 | 全面可用（Snowball Edge） | 是 | 是 | 是[^15] |
| [IoT Core](https://aws.amazon.com/iot-core/) | 2015-08 | 全面可用（GA） | 是 | 是 | 是[^13] |
| [Aurora](https://aws.amazon.com/rds/aurora/) | 2015-07 | 全面可用（支持 MySQL / PostgreSQL） | 是 | 是[^3] | 是[^3] |
| [Service Catalog](https://aws.amazon.com/servicecatalog/) | 2015-07 | 全面可用（GA） | 是 | 是 | 是 |
| [Device Farm](https://aws.amazon.com/device-farm/) | 2015-07 | 全面可用（GA） | 是 | 否 | 否 |
| [CodePipeline](https://aws.amazon.com/codepipeline/) | 2015-07 | 全面可用（GA） | 是 | 是 | 是 |
| [CodeCommit](https://aws.amazon.com/codecommit/) | 2015-07 | 全面可用（2025-11 恢复新注册） | 是 | 是 | 是 |
| [API Gateway](https://aws.amazon.com/api-gateway/) | 2015-07 | 全面可用（GA） | 是 | 是[^1] | 是 |
| [Config](https://aws.amazon.com/config/) | 2015-06 | 全面可用（GA） | 是 | 是 | 是 |
| [EFS](https://aws.amazon.com/efs/) | 2015-05 | 全面可用（GA） | 是 | 是 | 是 |
| [Machine Learning](https://aws.amazon.com/machine-learning/) | 2015-04 | 已退役（由 SageMaker 替代） | 是 | 否 | 否 |
| [Lambda](https://aws.amazon.com/lambda/) | 2014-11 | 全面可用（GA） | 是 | 是 | 是 |
| [ECS](https://aws.amazon.com/ecs/) | 2014-11 | 全面可用（GA） | 是 | 是 | 是 |
| [KMS](https://aws.amazon.com/kms/) | 2014-11 | 全面可用（GA） | 是 | 是 | 是 |
| [CodeDeploy](https://aws.amazon.com/codedeploy/) | 2014-11 | 全面可用（GA） | 是 | 是 | 否 |
| [Kinesis](https://aws.amazon.com/kinesis/) | 2013-12 | 全面可用（含 Data Firehose） | 是 | 是 | 是[^11] |
| [CloudTrail](https://aws.amazon.com/cloudtrail/) | 2013-11 | 全面可用（GA） | 是 | 是 | 是 |
| [AppStream](https://aws.amazon.com/appstream2/) | 2013-11 | 全面可用（演进至 AppStream 2.0） | 是 | 是 | 否 |
| [CloudHSM](https://aws.amazon.com/cloudhsm/) | 2013-03 | 全面可用（GA） | 是 | 是 | 是 |
| Silk | 2013-03 | 已过时（客户端浏览器云加速） | 否 | 否 | 否 |
| [OpsWorks](https://aws.amazon.com/opsworks/) | 2013-02 | 已退役（2024 EOL，迁至 SSM） | 是 | 是 | 是 |
| [Redshift](https://aws.amazon.com/redshift/) | 2013-02 | 全面可用（GA） | 是 | 是 | 是 |
| [Elastic Transcoder](https://aws.amazon.com/elastictranscoder/) | 2013-01 | 已退役（2025-11 停服，迁至 MediaConvert） | 是 | 否 | 否 |
| [Glacier](https://aws.amazon.com/s3/storage-classes/glacier/) | 2012-08 | 全面可用（整合为 S3 Glacier 存储类） | 是 | 是 | 是 |
| [CloudSearch](https://aws.amazon.com/cloudsearch/) | 2012-04 | 维护模式（推荐 OpenSearch） | 是 | 否 | 否 |
| [SWF](https://aws.amazon.com/swf/) | 2012-02 | 全面可用（推荐 Step Functions） | 是 | 是 | 是 |
| [Storage Gateway](https://aws.amazon.com/storagegateway/) | 2012-01 | 全面可用（GA） | 是 | 是 | 是 |
| [DynamoDB](https://aws.amazon.com/dynamodb/) | 2012-01 | 全面可用（GA） | 是 | 是 | 是 |
| [Direct Connect](https://aws.amazon.com/directconnect/) | 2011-08 | 全面可用（GA） | 是 | 是 | 是 |
| [ElastiCache](https://aws.amazon.com/elasticache/) | 2011-08 | 全面可用（GA） | 是 | 是[^14] | 是[^14] |
| [CloudFormation](https://aws.amazon.com/cloudformation/) | 2011-04 | 全面可用（GA） | 是 | 是 | 是 |
| [SES](https://aws.amazon.com/ses/) | 2011-01 | 全面可用（GA） | 是 | 是 | 否 |
| [Elastic Beanstalk](https://aws.amazon.com/elasticbeanstalk/) | 2010-12 | 全面可用（GA） | 是 | 是 | 是 |
| [Route 53](https://aws.amazon.com/route53/) | 2010-10 | 全面可用（GA） | 是 | 是 | 是 |
| [IAM](https://aws.amazon.com/iam/) | 2010-09 | 全面可用（GA） | 是 | 是 | 是 |
| [SNS](https://aws.amazon.com/sns/) | 2010-04 | 全面可用（GA） | 是 | 是 | 是 |
| [EMR](https://aws.amazon.com/emr/) | 2010-04 | 全面可用（GA） | 是 | 是 | 是 |
| [RDS](https://aws.amazon.com/rds/) | 2009-12 | 全面可用（GA） | 是 | 是[^2] | 是[^9] |
| [VPC](https://aws.amazon.com/vpc/) | 2009-08 | 全面可用（GA） | 是 | 是 | 是 |
| [CloudWatch](https://aws.amazon.com/cloudwatch/) | 2009-05 | 全面可用（GA） | 是 | 是 | 是 |
| [CloudFront](https://aws.amazon.com/cloudfront/) | 2008-11 | 全面可用（GA） | 是 | 是[^4] | 是 |
| Fulfillment Web Service (FWS) | 2008-03 | 已过时 | 否 | 否 | 否 |
| [SimpleDB](https://aws.amazon.com/simpledb/) | 2007-12 | 事实上已废弃（仅旧账号维护） | 是 | 否 | 是 |
| DevPay | 2007-12 | 已退役 | 否 | 否 | 否 |
| Flexible Payments Service (FPS) | 2007-08 | 已退役 | 否 | 否 | 否 |
| [EC2](https://aws.amazon.com/ec2/) | 2006-08 | 全面可用（GA） | 是 | 是[^5][^6][^7] | 是[^6][^7][^10] |
| [SQS](https://aws.amazon.com/sqs/) | 2006-07 | 全面可用（GA） | 是 | 是 | 是 |
| [S3](https://aws.amazon.com/s3/) | 2006-03 | 全面可用（GA） | 是 | 是[^8] | 是 |
| Alexa Top Sites | 2006-01 | 已退役（原仅 HTTP） | 否 | 否 | 否 |
| Alexa Web Information Service (AWIS) | 2005-10 | 已退役（原仅 HTTP） | 否 | 否 | 否 |
{{< /table >}}

[^1]: 历史基线注记：不含 Amazon API Gateway 缓存功能（最新合规范围以 [AWS Services in Scope by Compliance Program](https://aws.amazon.com/compliance/services-in-scope/) 为准）。
[^2]: 历史基线注记：仅涵盖 RDS MySQL、Oracle 与 PostgreSQL 引擎（现已扩展至 MariaDB 与 SQL Server）。
[^3]: 历史基线注记：早期仅限 MySQL 兼容版 Aurora（现已同时涵盖 PostgreSQL 兼容版）。
[^4]: 历史基线注记：早期不含 Lambda@Edge（最新状态请查阅官方 HIPAA 适用服务清单）。
[^5]: 包含 AWS Systems Manager（原 EC2 Systems Manager）。
[^6]: 包含 Elastic Block Store（EBS）。
[^7]: 包含 Elastic Load Balancing（ELB）。
[^8]: 包含 S3 Transfer Acceleration。
[^9]: 包含 RDS MySQL、Oracle、PostgreSQL、SQL Server 与 MariaDB。
[^10]: 包含 EC2 Auto Scaling。
[^11]: 包含 Kinesis Data Streams、Video Streams、Data Analytics（现 Managed Service for Apache Flink）与 Data Firehose。
[^12]: Kubernetes 集群内部 Pod / Service 管理使用 `kubectl`，AWS CLI 仅负责 EKS 控制平面与集群资源管理。
[^13]: 包含 IoT Core（含 Device Management）与 AWS IoT Greengrass。
[^14]: 历史基线注记：早期仅限 ElastiCache for Redis（现亦涵盖 Valkey）。
[^15]: 包含 Snowball 与 Snowball Edge。

## 合规认证与责任共担模型

金融、医疗与政企类应用对可靠性、安全隔离和数据隐私有严格审计要求。[AWS Compliance](https://aws.amazon.com/compliance/) 公开了 AWS 通过的全部第三方权威认证，核心涵盖 **PCI DSS Level 1**、**SOC 1 / 2 / 3**、**HIPAA**、**ISO 9001** 以及 ISO 27001 / 27017 / 27018 与 GDPR 合规框架。

云上合规遵循 **[责任共担模型（Shared Responsibility Model）](https://aws.amazon.com/compliance/shared-responsibility-model/)**：

- **AWS 负责「云本身的安全」（Security of the Cloud）**：物理机房安防、底层硬件、全球网络、虚拟化层（Hypervisor）与托管服务基础设施。
- **客户负责「云内部的安全」（Security in the Cloud）**：客户数据加密与分类、IAM 权限策略、操作系统安全补丁、防火墙/安全组规则以及应用层合规控制。

如果企业面临沉重的审计与合规压力，引入具备 AWS 审计经验的第三方安全合规厂商或咨询机构往往能显著缩短过审周期。

关于中国大陆的网络连通性：从中国大陆访问 AWS 海外区域服务通常可用，但在跨境网络波动期间可能出现间歇性丢包或连接中断；面向中国大陆合规部署与本地低延迟访问，应使用由本地合作伙伴运营的 [AWS 中国区域（北京与宁夏）](https://www.amazonaws.cn/en/)，其账号体系、账单与服务发布节奏均独立于 AWS 全球区域。

## 获取技术支持与企业服务

遇到疑难故障或架构选型问题时，AWS 提供从社区到专属架构师的多层次支持通道：

- **社区与问答平台**：排查常见报错时，先检索 [AWS re:Post](https://repost.aws/)（已全面承接原 AWS 讨论论坛 [AWS Forums](https://forums.aws.amazon.com/index.jspa)）以确认是否为已知限制或产品缺陷。
- **付费技术支持计划（[AWS Support](https://aws.amazon.com/premiumsupport/)）**：
  - **传统分级结构**：入门级 `Developer Support` 提供 12 至 24 小时响应 SLA，月费起点 \$29，当月账单超过约 \$1,000 后按账单的 3% 计费；更高级别的 `Business Support` 与 `Enterprise Support` 费用显著攀升（Business 档首 \$10,000 按 10% 阶梯计费），而 Enterprise 级还配备专属技术客户经理（TAM）与 15 分钟紧急故障响应 SLA。
  - **2025–2027 支持体系升级**：AWS 已发布公告，计划于 2027 年 1 月 1 日停止传统 Developer、Business 与 Enterprise On-Ramp 计划（GovCloud 除外），全面过渡至新分级：**Business Support+**（单账号最低 \$29/月起并结合用量阶梯，集成 24/7 专家与 AI 辅助排查）以及门槛下调后的 **Enterprise Support**（最低月费门槛由原 \$15,000 下调至 \$5,000/月，包含指定 TAM 与 15 分钟关键故障响应）。
  - **务实看待付费支持**：很多规模可观且工程能力强的公司从未购买高价支持计划。付费支持的质量在社区一直存在争议，一线支持人员有时缺少直接定位底层故障的权限或上下文，问题推进效率往往取决于与客户团队的沟通关系。
  - **用弹性架构降低对工单的依赖**：绝不应指望 AWS Support 频繁替你救火。如果应用层设计支持随时重建 EC2 实例，就不必为单台宿主机偶发内核异常苦等工单；如果 EBS 卷保持定期快照，在支持团队定位旧卷故障前你就能直接恢复新卷；如果跨多可用区部署，单个 AZ 故障时业务应能自动切换而不必被动等待恢复。
- **客户经理（Account Manager）**：当月消费达到数千美元及以上时，通常会被分配（或可主动申请）一位专属客户经理。即使没有购买高级付费支持，客户经理依然是极具价值的沟通桥梁，能够协助协调技术架构师（SA）评审、额度审批与新特性内测。建议在公司内部指定单一对接人（SPOC），避免多人重复沟通分散精力。
- **官方联系入口**：账单、配额与商务咨询可通过 [AWS Contact Us](https://aws.amazon.com/contact-us/) 提交。
- **合作伙伴与专业服务**：需要落地交付协助时，可引入 [AWS Consulting Partners](https://aws.amazon.com/partners/consulting/)（咨询伙伴，擅长初始架构落地与安全加固，费用较高但长期常能帮你避开昂贵弯路）、[Managed Service Providers（MSP）](https://aws.amazon.com/partners/msp/)（长期代维托管）或官方 [AWS Professional Services](https://aws.amazon.com/professional-services/) 团队。

## 服务配额限制与服务条款说明

{{< callout warning "提前检查配额并阅读服务条款边界" >}}
上线大促或大规模扩容前，务必核对目标 Region 的服务软配额（Service Quotas），避免在流量高峰期触发限流或资源创建上限。
{{< /callout >}}

- **服务配额（Service Quotas / Limits）**：AWS 对绝大多数资源设有默认配额上限（详见 [AWS Service Quotas 文档](https://docs.aws.amazon.com/general/latest/gr/aws_service_limits.html)）。这本质上是一道保护机制，防止误配置或失控脚本在短时间内拉起巨额账单。软配额可通过 **AWS Service Quotas** 控制台/API 或提交支持工单申请提升；部分配额秒级自动审批，部分高敏配额（如 GPU 实例额度或 SES 发信额度）则需要人工审核，且并非所有内部限制都会公开发布。
- **自动化巡检配额使用率**：各服务的配额与当前用量查询方式并不统一，有的可通过 Service Quotas API 获取，有的集成在 Trusted Advisor 中，少数仍需联系 Support 查询。开源工具 [awslimitchecker](https://github.com/jantman/awslimitchecker)（及其 [配额获取方式汇总文档](https://awslimitchecker.readthedocs.io/en/latest/limits.html)）可用于自动化巡检各服务配额水位并提前告警。
- **AWS 服务条款（[AWS Service Terms](https://aws.amazon.com/service-terms/)）**：服务条款除常规法律声明外，还包含针对具体服务的关键合规限制。特别需要注意：多项 AWS 服务明确禁止直接用于危及生命安全的**安全关键型系统（Safety-critical Systems）**（例如核设施、空中交通管制或生命维持设备）。顺带一提，条款中著名的第 42.10 条曾专门为 Lumberyard 引擎写下「除非爆发由病毒引发的丧尸末日，否则不得用于生命关键系统」的例外声明，成为业内广为流传的法律彩蛋（详见 [相关报道](https://www.theguardian.com/technology/2016/feb/11/amazon-terms-of-service-zombie-apocalypse)）。

## 相关扩展主题

- **[OpenStack](https://www.openstack.org/)**：主流开源私有云基础设施平台，常被因数据主权、合规或规模成本考量而规避公有云的大型企业与电信运营商采用。
