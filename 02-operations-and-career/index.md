---
title: AWS 基础设施管理、运维哲学与认证体系
weight: 20
part_id: part-overview
---

## 基础设施状态与变更治理

在 AWS 上构建和维护复杂生产系统时，最大的工程挑战并非第一次把服务跑起来，而是如何在数月乃至数年间持续、安全地管理基础设施状态与配置演进。这可以归结为三个核心工程目标：

- **可观测性（Visibility）**：你是否清楚当前运行着哪些 AWS 资源及其精确配置？团队成员执行配置变更时能否被完整记录与审计？系统出现误配置或故障时能否第一时间发现？
- **自动化（Automation）**：你能否在不依赖某位工程师「脑中记忆」的前提下，一键复现历史环境或按需扩容？面对突发故障时能否触发自动化响应？
- **灵活性（Flexibility）**：能否用同一套工具链平稳演进配置、承载更高复杂度，并支持团队成员通过代码评审（Code Review）协作改进基础设施？

围绕这三个目标，企业在 AWS 上的管理演进通常经历从控制台手工点击，到 CLI 脚本化、SDK 定制工具，再到声明式基础设施即代码（IaC，如 CloudFormation、AWS CDK、Terraform / OpenTofu）以及多账号集中治理的完整路径。

下图展示了中大型团队典型的多账号 IaC 治理架构：通过 `IAM Identity Center` 统一人员登录与权限集分发，结合 `AWS Organizations` 与 `CloudFormation StackSets` 将基线安全策略与网络配置自动下发到开发、测试与生产成员账号，同时将全账号 API 审计日志集中汇聚至独立的日志归档账号（`CloudTrail` + `S3`）。

{{< figure src="arch-multi-account-iac.svg" caption="多账号治理、IAM Identity Center、CloudFormation StackSets 与 CloudTrail 审计联动架构" >}}

## AWS 配置管理方式选型

### AWS 管理控制台（AWS Console）

[AWS Management Console](https://aws.amazon.com/console/) 提供了覆盖 AWS 绝大多数（但非全部）功能的 Web 图形界面，也是新手探索服务的起点。但在生产工程中，控制台的使用应当严格限定在以下三种场景：

- **只读排查与状态浏览**：快速检查资源拓扑、查看图表指标或排查告警现场。
- **极小规模静态系统**：例如单名工程师维护一台极少变更的服务器。
- **极低频一次性操作**：执行频率低于每月一次、短期不会重复的配置（如首次搭建基础网络结构）。

{{< callout caution "点击控制台前先三思" >}}
AWS 控制台上手便捷，却天然对抗自动化、可复现性与团队协同。只要某项变更未来可能重复执行第二次，就应避开控制台而采用脚本或 IaC。手工点击不仅会导致后续运维耗时倍增，更会破坏变更文档化、评审透明度与环境一致性。
{{< /callout >}}

### 命令行工具（AWS CLI）

[AWS Command Line Interface（AWS CLI）](https://aws.amazon.com/cli/) 通过统一的 `aws` 命令调用几乎所有 AWS 服务 API，由 AWS 官方持续高频维护，覆盖度高且与新特性同步最快（当前生产环境应统一使用 **AWS CLI v2**，不再依赖 Python 运行时且内置 SSO 登录与 `--cli-auto-prompt` 交互补全）。

{{< callout tip "命令行与脚本化实战建议" >}}
- **优先使用 CLI 而非控制台**：即使团队尚未引入 Terraform 或 CloudFormation，也可以把带固定参数的 `aws` 命令整理为简短的 Bash 脚本并提交到 Git 仓库。这是成本最低的变更文档化与代码评审方式，也能为后续工程化铺路。
- **交互式命令行辅助**：若以交互式探索为主而非脚本批处理，可以使用 AWS 开源的 [aws-shell](https://github.com/awslabs/aws-shell)（提供自动补全与命令提示；早期使用 [SAWS](https://github.com/donnemartin/saws) 的用户官方已建议迁移至 `aws-shell`），或直接使用 AWS CLI v2 内置的交互补全以及控制台集成的浏览器端终端 **AWS CloudShell**。
{{< /callout >}}

### API 与官方 SDK

AWS 为主流编程语言提供了完善的官方 SDK，使用最广泛的包括 [Python（Boto3）](https://github.com/boto/boto3)、[Go（aws-sdk-go-v2）](https://github.com/aws/aws-sdk-go-v2)、[Java（aws-sdk-java-v2）](https://github.com/aws/aws-sdk-java-v2)、[JavaScript / TypeScript（aws-sdk-js-v3）](https://github.com/aws/aws-sdk-js-v3)、[Ruby](https://github.com/aws/aws-sdk-ruby)、[PHP](https://github.com/aws/aws-sdk-php)、[.NET](https://github.com/aws/aws-sdk-net)、[C++](https://github.com/aws/aws-sdk-cpp)、[Rust](https://github.com/awslabs/aws-sdk-rust) 以及移动端 SDK（完整列表见 [AWS Developer Tools](https://aws.amazon.com/tools/#sdk) 与社区维护的 [awesome-aws](https://github.com/donnemartin/awesome-aws#sdks-and-samples)）。

- **不要手写原生 HTTP API 调用**：尽管 AWS 文档公开了底层 HTTP/SigV4 签名细节，但官方 SDK 在请求签名、连接池复用、凭证刷新与分页处理上远比自研封装健壮。
- **重视重试与退避策略**：高频调用 AWS API 时，编程错误、账号级限流（Throttling）和偶发服务端抖动都属于常态。官方 SDK 内置了带随机抖动的 **[指数退避（Exponential Backoff）](https://docs.aws.amazon.com/general/latest/gr/api-retries.html)** 机制（推荐使用 `standard` 或 `adaptive` 重试模式）。在关键业务里仍需显式区分可重试错误与不可恢复错误，避免把正常限流抖动误报为紧急故障告警。

### 使用 Boto3 编排运维自动化

[Boto3（AWS SDK for Python）](https://aws.amazon.com/sdk-for-python/) 是编写定制化 AWS 自动化工具的首选库（早期 [Boto2](https://github.com/boto/boto) 已停止维护，新项目务必使用 Boto3）。Boto3 提供两层抽象接口：

- **低层 Client API**：与 AWS 底层服务 API 一一对应，基于官方 JSON 服务定义自动生成，覆盖全部服务操作与最新特性（AWS 官方已明确仅持续为 Client API 补充新服务支持）。
- **高层 Resource API**：面向对象的封装（如 `s3.Bucket`、`ec2.Instance`），隐藏了部分底层分页与请求细节，代码更简洁，但仅覆盖 S3、EC2、DynamoDB、SQS 等少数经典服务。

Boto3 还内置了 [Waiters、Paginators 等实用特性](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/index.html)。例如调用 EC2 启动实例后，使用 `waiter` 阻塞等待实例真正进入 `running` 状态再执行后续操作，避免自己手写脆弱的 `sleep` 轮询。

{{< callout tip "何时从 Bash 切换到 Boto3" >}}
只要一个运维 Bash 脚本包含超过一两条 `aws` CLI 命令，通常就意味着该停下来改写为 Python `boto3` 脚本了。使用 Boto3 可以可靠地校验每一步返回状态码、直接解析 JSON 响应中的实例 ID 或 DNS 名称，并顺手注入上下文标签（例如把当前 Git Commit SHA 或 CI Build ID 写入新建资源标签）。
{{< /callout >}}

以下示例演示如何使用 `boto3` 配置自适应重试、安全等待 EC2 实例就绪，并自动补齐环境与构建版本标签：

```python
import subprocess
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

# 启用 adaptive 重试模式，自动应对 AWS API 限流抖动
retry_config = Config(retries={"max_attempts": 5, "mode": "adaptive"})
ec2 = boto3.client("ec2", region_name="us-east-1", config=retry_config)

git_sha = subprocess.check_output(
    ["git", "rev-parse", "--short", "HEAD"], text=True
).strip()

def tag_running_instance(instance_id: str, owner: str) -> None:
    # 使用内置 Waiter 等待实例真正进入 running 状态
    waiter = ec2.get_waiter("instance_running")
    waiter.wait(InstanceIds=[instance_id])

    ec2.create_tags(
        Resources=[instance_id],
        Tags=[
            {"Key": "Owner", "Value": owner},
            {"Key": "GitRevision", "Value": git_sha},
            {"Key": "ManagedBy", "Value": "ops-automation"},
        ],
    )
    resp = ec2.describe_instances(InstanceIds=[instance_id])
    private_ip = resp["Reservations"][0]["Instances"][0]["PrivateIpAddress"]
    print(f"Instance {instance_id} is running ({private_ip}), tagged with {git_sha}")

if __name__ == "__main__":
    try:
        tag_running_instance("i-0123456789abcdef0", owner="platform-team")
    except ClientError as exc:
        print(f"AWS API error: {exc.response['Error']['Code']}")
        raise
```

### 全局资源可见性与标签治理（Tagging）

随着资源规模扩大，系统化地为资源打上 **[标签（Tags）](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Using_Tags.html)** 是维持资产可见性与成本归属的基础手段。建议通过自动化工具或组织规范强制落地的标签维度包括：

- **归属人或团队（Owner / Team）**：明确该资源由哪个组织或研发负责人维护。
- **业务产品线（Product / Service）**：标识资源所支撑的具体业务模块。
- **生命周期（Lifecycle / TTL）**：标记临时测试环境或计划下线清理的过期时间。
- **生产级别（Environment / Tier）**：区分核心在线服务（Serving）与离线批处理（Backend Pipeline）。
- **安全与合规等级（Compliance / DataClassification）**：标记存放 PII、金融或合规审计数据的资源。
- **成本分摊标签（[Cost Allocation Tags](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/cost-alloc-tags.html)）**：在账单控制台激活后，可在 Cost Explorer 与 CUR 账单中按标签维度拆分费用。

关于标签治理，有数项容易踩坑的历史演进与边界限制：

{{< callout warning "资源标签（Tags）的 5 个常见坑点" >}}
1. **成本分摊标签不可追溯**：激活 Cost Allocation Tag 后，仅对激活之后产生的新账单生效，无法回溯拆分历史账单。
2. **每资源上限为 50 个标签**：早期 AWS 臭名昭著的「每资源最多 10 个标签且不可提升」限制已于 2016 年提升至每资源最多 50 个用户自定义标签。
3. **强制创建时打标**：AWS 支持在创建 EC2 实例与 EBS 卷时同步打标并结合 IAM 策略做强校验（Tag-on-Creation），可替代早期依靠第三方工具（如 [Cloud Custodian](https://github.com/cloud-custodian/cloud-custodian)）事后扫描清理的部分场景；在多账号体系中还可配合 **AWS Organizations Tag Policies** 统一约束标签键名与合法取值。
4. **严格区分大小写且警惕尾部空格**：`environment` 与 `Environment` 会被识别为两个完全不同的标签键；此外，控制台（例如历史 ASG 控制台）及部分 SDK 会原样保留标签键末尾误输入的空格（如 `"Name "`），导致自动化查询或筛选规则静默失效。在大规模环境中必须用自动化代码写入标签，严禁手工拼写。
5. **跨账号共享资源不继承源账号标签**：通过 AWS RAM 等机制跨账号共享资源（例如共享 Transit Gateway 或 AMI）时，源账号上设置的标签不会同步展示在目标接收账号中，目标账号需独立维护本地标签。
{{< /callout >}}

## 服务器与应用层管理哲学

本手册聚焦 AWS 云基础设施本身，而非泛泛的 DevOps 教程。但在深入各项 AWS 服务之前，必须清晰区分两层配置管理：**AWS 外部资源编排**（VPC、负载均衡、数据库、安全组）与**服务器内部操作系统及应用配置**。

### 核心运维哲学

- **十二要素应用（[The Twelve-Factor App](https://12factor.net/)）**：Heroku 总结的云原生应用部署准则（配置与代码分离、无状态进程、日志流输出到标准输出等），至今仍是 AWS 架构设计的通用基石。
- **宠物与牲口（[Pets vs. Cattle](https://www.engineyard.com/blog/pets-vs-cattle)）**：把每一台云服务器都当作可随时丢弃、按批次重建的「牲口」，而非精心手工照料、不可替代的「宠物」。架构目标应当是：任何一台实例突然宕机或被终止，都不会引发人工恐慌或业务中断。
- **不可变基础设施（[Immutable Infrastructure](https://www.oreilly.com/radar/an-introduction-to-immutable-infrastructure/)）**：上述理念的进一步延伸。上线新版本或打系统补丁时，不登录旧服务器就地修改，而是构建全新镜像（AMI 或容器镜像）、拉起新节点验证通过后切换流量并销毁旧节点。
- **最小化 EC2 本地状态**：切勿将持久化业务状态留在 EC2 实例本地盘中。应尽快将状态迁移至 `RDS`、`S3`、`DynamoDB` 或 `EFS` 等独立存储服务。虽然外挂 `EBS` 卷可以独立于实例生命周期存在，但不应依赖系统根卷保存关键数据，且跨实例恢复 EBS 仍需手工或自动化重新挂载。

### 服务器配置管理工具

针对操作系统层面的软件安装与配置文件同步，存在丰富的跨云开源配置管理工具（详见 [开源配置管理工具对比](https://en.wikipedia.org/wiki/Comparison_of_open-source_configuration_management_software)），主流代表包括 [Puppet](https://github.com/puppetlabs/puppet)、[Chef](https://github.com/chef/chef)、[Ansible](https://github.com/ansible/ansible) 与 [SaltStack](https://github.com/saltstack/salt)。它们不绑定特定云厂商，适用于各类 Linux 与多操作系统环境。在 AWS 生态内部，现代实践通常结合 **AWS Systems Manager（SSM）** 的 State Manager、Run Command 与 Session Manager 实现无 SSH 堡垒机的批量运维与补丁管理。

### 容器化与 AWS

[Docker](https://docs.docker.com/) 与容器化彻底改变了应用打包与交付方式。容器将应用程序及其除操作系统内核外的全部依赖库与二进制文件封装为确定性镜像，确保研发本地测试环境与生产运行环境高度一致，从根本上消除了大量「在我机器上能跑」的环境漂移问题。

容器化对 AWS 运维带来的直接红利是大幅减少了自定义 AMI 与复杂启动脚本的维护负担：在多数场景下，基础宿主机只需一个精简通用镜像和拉取运行指定容器镜像的引导脚本。转向 [微服务架构（Microservices）](https://martinfowler.com/articles/microservices.html) 的团队普遍采用容器部署。AWS 提供了两种主流托管容器编排服务：

- **[Amazon ECS](https://aws.amazon.com/ecs/)**：AWS 于 2014 年底推出的原生容器编排服务，架构轻量、与 IAM / ALB / CloudWatch 深度集成。
- **[Amazon EKS](https://aws.amazon.com/eks/)**：AWS 于 2018 年中推出的托管 Kubernetes 控制平面，适合希望保持标准 Kubernetes 生态可移植性的团队。

两者均可搭配无服务器容器引擎 `AWS Fargate` 运行，同时你依然可以选择直接在 EC2 上自建 Docker 节点（详见第 8 章容器与无服务器专题）。

### 实例级可观测性：元数据、日志与指标

- **采集实例元数据与发布版本**：在应用日志与监控上报中注入实例上下文（如 `instance-id`、所在 `Availability Zone`）以及发布信息（构建号 Build ID、Git Commit Revision）。可通过 EC2 内置的 **[实例元数据服务（IMDS）](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-metadata.html)** 获取 AWS 侧元数据（生产环境务必强制启用基于短期令牌的 **IMDSv2** 以防范 SSRF 凭证窃取攻击）。
- **外部集中式日志管理**：绝对不要把排查故障的唯一希望寄托在登录单台服务器查看本地日志文件上（实例一旦被 Auto Scaling 回收，本地日志随之消失）。
  - **托管 SaaS 日志平台**：如 [Sumo Logic](https://www.sumologic.com/)、[Splunk Cloud](https://www.splunk.com/en_us/products/splunk-cloud-platform.html)、Scalyr（现 Dataset）、LogDNA（现 Mezmo）与 [Loggly](https://www.loggly.com/)。接入成本最低，但日志量暴涨时账单增长非常显著。
  - **开源自建方案**：主流组合为 Elastic Stack（Elasticsearch / Logstash / Kibana，或开源分支 OpenSearch Stack）与 [Graylog](https://www.graylog.org/)。
  - **选型建议**：只要预算允许（日志量尚小或团队人手紧缺）且无特殊合规限制，优先选用托管日志服务或 `CloudWatch Logs`；自主维护高可用、可扩展的大规模日志检索集群极其耗费工程精力。
- **指标采集与可视化**：AWS 控制台自带的 CloudWatch 图表较为基础，生产环境通常需要汇总 CloudWatch 底层指标与应用自定义业务指标。
  - **商用监控平台**：[Datadog](https://www.datadoghq.com/)、Librato、KeenIO 等提供更丰富的关联分析、告警降噪与开箱即用仪表盘，能显著节省排障时间。
  - **开源监控栈**：采用 [Prometheus](https://prometheus.io/) 或 [Graphite](https://github.com/graphite-project/graphite-web) 作为时序指标数据库，搭配 [Grafana](https://github.com/grafana/grafana) 构建统一可视化大盘（AWS 亦提供全托管的 Amazon Managed Service for Prometheus 与 Amazon Managed Grafana）。

### 服务器日常运维关键技巧

{{< callout caution "服务器时区与时间同步是分布式系统的隐形雷区" >}}
1. **统一使用 UTC 时区**：除非有极其特殊的遗留系统硬性约束，所有服务器操作系统时区必须统一设置为 **[UTC](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/set-time.html)**。UTC 不受夏令时（DST）跳变影响，能为分布式锁、证书有效期校验以及跨区域日志审计提供唯一一致的时间轴，避免排查极难复现的时区偏移 Bug。
2. **强制校验 NTP 时间同步**：Amazon Linux 默认已配置连接 AWS 免费的内部高精度时间同步源 **Amazon Time Sync Service**（链路本地地址 `169.254.169.123`）；若使用 Ubuntu、RHEL 等其他发行版，必须在初始化脚本中确认 `chrony` / NTP 配置正确。严重的时钟漂移不仅会导致日志时间线错乱，还会直接引发 AWS API SigV4 签名时间偏差校验失败。注意：如果服务器时钟已经大幅漂移（通常超过 1000 秒），传统 `ntpd` 守护进程会自动拒绝平滑拉回并退出，必须人工强制步进校时（例如使用 `chronyc makestep`）。
{{< /callout >}}

- **主动演练不可变基础设施（混沌工程）**：不要等到深夜故障才检验系统的容错能力。在工作日工程师在线期间主动随机终止部分生产实例，能尽早暴露隐藏的本地状态依赖或启动竞态缺陷。经典开源工具包括 Netflix 的 [Simian Army / Chaos Monkey](https://github.com/Netflix/chaosmonkey) 以及 BBC 开源的轻量级 Lambda 工具 [chaos-lambda](https://github.com/bbc/chaos-lambda)；在现代 AWS 环境中，也可以直接使用原生托管的 **AWS Fault Injection Service（FIS）** 安全编排受控的故障注入演练（如模拟实例终止、AZ 网络黑洞或数据库故障转移）。

## AWS 认证体系与职业发展

[AWS 认证（AWS Certification）](https://aws.amazon.com/certification/) 用于系统化验证从业者的云架构、研发、运维与安全能力。官方培训入口见 [AWS Training and Certification](https://aws.amazon.com/training/)，报考政策与续期规则见 [认证官方 FAQ](https://aws.amazon.com/certification/faqs/)，备考经验综述可参考社区整理的 [实用指南](https://gist.github.com/leonardofed/bbf6459ad154ad5215d354f3825435dc)。

### 最新 AWS 认证体系全景（2025/2026 更新）

AWS 早在多年前就取消了「必须先考取 Associate 才能报考 Professional」的前置限制，考生可直接按能力报考任意级别。2024 至 2026 年间，AWS 对认证体系进行了大幅重构：新增 AI 与数据工程方向，将原 SysOps Administrator 升级更名为 **CloudOps Engineer**，并逐步退役了早期的 Data Analytics、Database 与 Machine Learning 等旧版 Specialty 认证。

{{< table title="AWS 当前有效认证体系与历史演进对照（2025/2026）" >}}
| 认证级别 | 当前官方认证名称与代码 | 核心考核定位与演进说明 |
|---|---|---|
| Foundational（基础级） | [Cloud Practitioner (CLF-C02)](https://aws.amazon.com/certification/certified-cloud-practitioner/) | 云计算基础认知、计费模型、责任共担与核心服务概览 |
| Foundational（基础级） | [AI Practitioner (AIF-C01)](https://aws.amazon.com/certification/certified-ai-practitioner/) | 人工智能、机器学习基础概念及 Amazon Bedrock / SageMaker 核心服务 |
| Associate（助理级） | [Solutions Architect – Associate (SAA-C03)](https://aws.amazon.com/certification/certified-solutions-architect-associate/) | 高可用、安全与成本优化的通用云架构设计，含金量与普及度最高 |
| Associate（助理级） | [Developer – Associate (DVA-C03)](https://aws.amazon.com/certification/certified-developer-associate/) | 云原生应用开发、CI/CD、Serverless 与排查调试（由 DVA-C02 升级） |
| Associate（助理级） | [CloudOps Engineer – Associate (SOA-C03)](https://aws.amazon.com/certification/certified-cloudops-engineer-associate/) | 由原 SysOps Administrator 更名升级，聚焦规模化云运维、监控与自动化 |
| Associate（助理级） | [Data Engineer – Associate (DEA-C01)](https://aws.amazon.com/certification/certified-data-engineer-associate/) | 数据管道、ETL 与数据湖/数仓工程（承接已退役的 Data Analytics Specialty） |
| Associate（助理级） | [Machine Learning Engineer – Associate (MLA-C02)](https://aws.amazon.com/certification/certified-machine-learning-engineer-associate/) | MLOps、基础模型部署与生成式 AI 工程（承接已退役的 ML Specialty） |
| Professional（专业级） | [Solutions Architect – Professional (SAP-C03)](https://aws.amazon.com/certification/certified-solutions-architect-professional/) | 复杂企业级多账号架构、大规模上云迁移与容灾治理 |
| Professional（专业级） | [DevOps Engineer – Professional (DOP-C02)](https://aws.amazon.com/certification/certified-devops-engineer-professional/) | 大规模 CI/CD、安全自动化、合规监控与高可用运维体系 |
| Professional（专业级） | [Generative AI Developer – Professional (AIP-C01)](https://aws.amazon.com/certification/certified-generative-ai-developer-professional/) | 生产级生成式 AI 系统架构、Agent 工作流与安全护栏落地 |
| Specialty（专项级） | [Security – Specialty (SCS-C03)](https://aws.amazon.com/certification/certified-security-specialty/) | 企业级云安全架构、IAM 治理、KMS 密码学与事件响应 |
{{< /table >}}

{{< callout note "历史旧版 Specialty 认证退役说明" >}}
早期的 `Certified Database – Specialty`、`Certified Data Analytics – Specialty` 与 `Certified Machine Learning – Specialty` 等专项认证已陆续退役或被上述 Associate / Professional 新路线取代；`Certified Advanced Networking – Specialty` 等专项考试亦随 AWS 向角色导向路线演进而持续调整，报考前请以 [AWS Certification 官网最新目录](https://aws.amazon.com/certification/) 为准。
{{< /callout >}}

### 备考资源与认证的真实职场价值

- **培训与备考渠道**：AWS 官方提供 AWS Skill Builder 在线课程与讲师面授培训；第三方主流视频与实验平台包括 Pluralsight（已整合原 A Cloud Guru 与 Linux Academy）以及 QA（原 Cloud Academy）。
- **你真的需要考证吗？** 这个问题在不同行业答案截然不同：
  - **高价值场景**：在云咨询公司、AWS 合作伙伴（APN 伙伴级别硬性考核持证人数）、传统大型非科技企业（金融、制造、零售）的云架构与运维岗位中，AWS 认证是极具说服力的准入凭证。
  - **低权重甚至反效果场景**：在许多一线互联网公司与硅谷科技初创企业，招聘更看重真实系统设计与编码实战，认证往往不被视为必要条件；无论公平与否，部分面试官甚至会把过度堆砌认证头衔而缺乏实际生产深度的简历视为负向信号。
- **官方大会实用福利**：持有有效 AWS 认证即可进入 [AWS Summits](https://aws.amazon.com/events/summits/) 与年度盛会 [AWS re:Invent](https://reinvent.awsevents.com/) 现场的专属认证休息室（Certification Lounge），那里通常提供充足的电源插座、安静座位和比会场普通区域品质更好的咖啡。
