---
title: Amazon EC2（弹性云服务器）
weight: 10
---

## 基础概念与核心机制

- **官方资源**：[EC2 主页](https://aws.amazon.com/ec2/) | [官方文档](https://docs.aws.amazon.com/ec2/) | [常见问答 (FAQ)](https://aws.amazon.com/ec2/faqs/) | [定价说明](https://aws.amazon.com/ec2/pricing/) | [实例规格对比工具 (Vantage / ec2instances.info)](https://instances.vantage.sh/)

**Amazon EC2**（Elastic Compute Cloud）是 AWS 最基础的云计算服务，提供按秒或按小时计费的虚拟服务器（Instance）与裸金属主机（Bare Metal），支持主流 Linux、BSD 与 Windows 操作系统（[支持的操作系统列表](https://aws.amazon.com/ec2/faqs/#What_operating_system_environments_are_supported)）。广义上的 EC2 生态还涵盖配套的负载均衡（CLB/ALB/NLB）、弹性公网 IP（EIP）、可启动镜像（AMI）、安全组（Security Group）以及块存储（EBS）。

### 虚拟化演进：从 Xen 到 AWS Nitro System

早期 EC2 实例基于高度定制的 Xen 虚拟化层，由宿主机 CPU 承担网络、存储与管理平面开销。自 C5/M5 代际起，AWS 全面转向自研的 **AWS Nitro System**（基于轻量级 KVM 衍生 Hypervisor 与专用硬件卸载卡，[Nitro 虚拟化背景解析](https://www.brendangregg.com/blog/2017-11-29/aws-ec2-virtualization-2017.html)）：

- **硬件卸载**：VPC 网络转发、EBS 块存储加密、本地 NVMe 存储与安全监控均卸载至专用 Nitro 芯片，几乎将宿主机 100% 的 CPU 与内存资源直接交付给实例，显著降低虚拟化抖动。
- **裸金属实例**：通过 Nitro 架构，AWS 提供 `i3.metal`、`m7i.metal-24xl`、`c8g.metal-24xl` 等裸金属实例（[EC2 裸金属实例发布说明](https://aws.amazon.com/about-aws/whats-new/2018/05/announcing-general-availability-of-amazon-ec2-bare-metal-instances/)），直接暴露底层物理处理器与硬件特性（例如早期仅 `i3.metal` 支持嵌套虚拟化运行 Android x86 模拟器，现行各代 `.metal` 实例均可用于嵌套虚拟化或特定许可证场景）。

### 处理器架构与 AWS Graviton4

除传统 x86_64（Intel Xeon 与 AMD EPYC）实例外，AWS 自研基于 ARM64 架构的 **AWS Graviton** 处理器已演进至 **Graviton4**（如 `R8g`、`M8g`、`C8g`、`X8g` 系列，[AWS Graviton 文档](https://aws.amazon.com/ec2/graviton/)）。对于容器化微服务、Java/Go/Python/Node.js/Rust 应用以及开源数据库，Graviton4 实例在同等算力下通常比同代 x86 实例性价比提升 20% 至 40%，且能耗更低。

### 实例购买选项（Purchasing Options）

[EC2 计费体系](https://aws.amazon.com/ec2/pricing/)按实例类型、区域与购买方式决定（Linux 绝大多数实例按秒计费，最低 60 秒；部分商业软件与 Windows 按秒或按小时计费），包含四种核心购买模式：

{{< table title="EC2 四种核心购买选项与适用场景" >}}
| 购买选项 | 折扣幅度 | 承诺周期 | 适用工作负载 |
| --- | --- | --- | --- |
| **On-Demand（按需）** | 基准价 | 无承诺，随开随停 | 短期测试、不可中断的新业务探索、无法预测的突发流量 |
| **Savings Plans（节省计划）** | 最高约 72% | 1 年或 3 年按小时承诺消费额 | 推荐作为长期稳态负载首选：Compute Savings Plans 跨实例族/区域/Fargate/Lambda 自动生效；EC2 Instance Savings Plans 绑定单区域单实例族以换取更高折扣 |
| **Reserved Instances（预留实例, RI）** | 最高约 72% | 1 年或 3 年 | 需要区域内特定 AZ **容量预留**（Zonal RI）或存量合同延续场景；弹性不如 Savings Plans |
| **Spot Instances（竞价实例）** | 最高约 90% | 无承诺，可能提前 2 分钟通知回收 | 无状态 Web 节点、批处理、CI/CD 构建、可容忍中断的大数据与分布式 ML 训练 |
{{< /table >}}

### 置放群组（Placement Groups）与网络性能

- **Placement Groups**：可通过三种策略控制实例在底层物理硬件上的分布，均无额外费用（[Placement Groups 文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/placement-groups.html)）：
  - `Cluster`：将实例紧密部署在单个 AZ 的高速低延迟网络分区内，适合 HPC 与紧密耦合计算，但单点故障风险更高。
  - `Spread`：将实例严格分散至不同底层机架（单 AZ 最多 7 台），适合小型关键高可用组件。
  - `Partition`：将实例分散至多个逻辑硬件分区（单 AZ 最多 7 个分区），适合 HDFS、Cassandra、Kafka 等感知机架拓扑的大规模分布式集群。
- **网络性能**：早期部分实例类型仅用 `Low`、`Moderate`、`High` 描述网络吞吐（社区曾做过[实测基准汇总](https://stackoverflow.com/questions/18507405/ec2-instance-typess-exact-network-performance)）。当前 Nitro 代际实例均已明确标注具体带宽（如 `Up to 12.5 Gbps`、`25 Gbps` 或 `400 Gbps` EFA 带宽），其中 `Up to` 表示依赖网络积分的突发带宽，持续高吞吐负载需选择带固定基准带宽的大规格实例。

## 选型替代与锁定风险

运行静态 EC2 实例本质上等同于租用云主机，只要不深度耦合 AWS 专属编排能力，迁移至其他云厂商或独立服务器的难度较低。

- **直接替代方案**：Google Cloud Compute Engine、Microsoft Azure Virtual Machines、DigitalOcean、Rackspace 以及 AWS 自家简化版固定月费 VPS 服务 **Amazon Lightsail**（适合轻量级个人站点与小型项目）。
- **操作系统选型与 Amazon Linux 的权衡**：
  - AWS 官方维护 [Amazon Linux](https://aws.amazon.com/linux/)（早期基于 RHEL/CentOS 演进，历经 Amazon Linux AMI、支持本地虚拟化部署的 [Amazon Linux 2](https://aws.amazon.com/about-aws/whats-new/2017/12/introducing-amazon-linux-2/)，目前最新一代为基于 Fedora 演进的 **Amazon Linux 2023 (AL2023)**，同时提供官方 [Amazon Linux 容器镜像](https://docs.aws.amazon.com/AmazonECR/latest/userguide/amazon_linux_container_image.html) 用于本地开发测试）。
  - **锁定权衡**：Amazon Linux 在 EC2 虚拟化驱动与 AWS 工具链（SSM Agent、CloudWatch Agent）上经过充分测试并获得官方直接支持；但部分工程师持谨慎态度（参考社区讨论 [Why not Amazon Linux](https://www.exratione.com/2014/08/do-not-use-amazon-linux/)）。如果业务需要多云部署或在开发者本地复刻完全一致的操作系统环境，选择标准发行版（如 Ubuntu LTS、Debian 或 RHEL）可进一步降低环境差异与平台锁定风险。

## 实战技巧与最佳实践

### 强制启用 IMDSv2 防止 SSRF 凭证窃取

EC2 实例元数据服务（IMDS，访问地址 `169.254.169.254`）向实例内部提供 IAM Role 临时凭证与实例属性。传统 IMDSv1 仅需一次简单 HTTP GET 请求即可读取凭证，一旦应用存在 SSRF（服务端请求伪造）漏洞或反向代理配置失误，攻击者即可窃取实例角色权限。

**生产环境必须强制要求 IMDSv2**（基于 `PUT` 会话令牌与默认跳数限制 `HttpPutResponseHopLimit=1`；容器宿主若需子容器访问则设为 `2`），并可在账户/区域维度开启默认强制策略（[配置 IMDSv2 文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html)）。

### 区域选型与实例规格比价

- **区域选择**：不要默认盲选 `us-east-1`（弗吉尼亚北部）。应综合评估三项指标：[区域服务覆盖表](https://aws.amazon.com/about-aws/global-infrastructure/regional-product-services/)（部分新特性并非全区可用）、区域成本差异（同款实例在不同区域价格可相差 10% 至 30%，`us-east-1`/`us-west-2` 通常基准价最低）以及数据合规与延迟要求（[区域与可用区文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-regions-availability-zones.html#concepts-available-regions)）。
- **规格筛选与比价**：AWS 官方[实例类型列表](https://aws.amazon.com/ec2/instance-types/)（及[历史演进回顾](https://aws.amazon.com/blogs/aws/ec2-instance-history/)）参数繁多且与价格分离，建议使用第三方聚合工具 [instances.vantage.sh](https://instances.vantage.sh/)（原 `ec2instances.info`）或比价站（如原 `ec2price.com` 思路）横向筛选 CPU、内存、网络与区域单价。有时升级至更新一代（如 `m5` -> `m7i` / `m8g`）甚至略高一档内存/CPU 规格，单价反而更低。
- **架构与虚拟化**：现代负载应统一选择 **64 位架构**（`x86_64` 或 `arm64`，摒弃仅剩极少数老旧机型支持的 32 位 `i386`）与 **HVM（Hardware Virtual Machine）** 虚拟化（[虚拟化类型文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/virtualization_types.html)与[实例类型矩阵](https://aws.amazon.com/amazon-linux-ami/instance-type-matrix/)）；老旧 PV（Paravirtual）镜像无法在新一代实例上启动（参考 [PV 迁移至 HVM 说明](https://www.opswat.com/blog/aws-2015-why-you-need-switch-pv-hvm)）。

### 非生产环境定时启停与防误删保护

- **闲置关机降本**：开发、测试与预发布环境无需 7×24 小时开机，关机状态下不产生 EC2 计算费（仍产生 EBS 卷与公网 IP 费用）。可使用 [AWS Instance Scheduler](https://aws.amazon.com/solutions/implementations/instance-scheduler-on-aws/)、[Lambda + EventBridge/CloudWatch 定时任务](https://repost.aws/knowledge-center/start-stop-lambda-eventbridge) 或开源工具（如 [cloudcycler](https://github.com/fairfaxmedia/cloudcycler)）自动启停。注意：采用临时存储（Instance Store）作为根卷的实例无法 Stop，仅 EBS 根卷实例适合关机保留状态。
- **开启终止保护（Termination Protection）**：对于不属于 Auto Scaling Group 的长期核心实例，必须开启 [API 终止保护](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/terminating-instances.html#Using_ChangingDisableAPITermination)，防止控制台多选误删导致生产事故。

### 访问管理：优先 SSM Session Manager，严控 SSH 密钥

- **现代无密钥运维**：在生产环境中优先使用 **AWS Systems Manager Session Manager** 或 **EC2 Instance Connect Endpoint** 登录私有子网实例，无需开放 22 端口、无需维护堡垒机与静态私钥，且所有会话命令均可审计记录至 CloudTrail 与 S3/CloudWatch。
- **传统 SSH 密钥规范**：若确需使用 [EC2 SSH Key Pair](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-key-pairs.html)，仅将其作为首次引导凭据；团队协作时严禁共享同一私钥，应为每位成员或服务配置独立公钥（[多用户 SSH 密钥管理实践](https://security.stackexchange.com/questions/87480/managing-multiple-ssh-private-keys-for-a-team)），并在 `/etc/ssh/sshd_config` 中明确配置 `PasswordAuthentication no` 彻底禁用密码登录（参考 [SSH 密钥安全配置指南](https://www.digitalocean.com/community/tutorials/how-to-set-up-ssh-keys--2)）。

### GPU 与加速器实例选型

AWS 为深度学习训练、推理、科学计算与图形渲染提供多种加速实例（[EC2 加速计算文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/accelerated-computing-instances.html)）：

- **现代主力系列**：大规模 LLM 训练与 HPC 选用 `P5`/`P5e`（NVIDIA H100/H200）或 AWS 自研芯片 `Trn1`/`Trn2`（Trainium）；推理与图形渲染选用 `G6`/`G6e`（NVIDIA L4/L40S）、`G5`（A10G）或 `Inf2`（Inferentia2）。
- **历史代际说明**：早期常见的 `P3`（NVIDIA V100，1/4/8 GPU）、`P2`（NVIDIA K80，1/8/16 GPU，已逐步退役）与 `G3`（NVIDIA M60，1/2/4 GPU）现仅用于遗留工作负载兼容，新项目应直接选用 G5/G6/P5 等新一代实例以获取显著更高的性价比。
- **Deep Learning AMI（DLAMI）权衡**：AWS 提供基于 Amazon Linux 与 Ubuntu 的官方 [Deep Learning AMI](https://docs.aws.amazon.com/dlami/latest/devguide/what-is-dlami.html)（预装 NVIDIA 驱动、CUDA、cuDNN、PyTorch、TensorFlow 等）以及仅含基础驱动的 Base DLAMI。全量框架版镜像体积庞大、启动慢且软件版本升级受限于 AWS 打包节奏（存在一定配置锁定）；生产环境更推荐使用 Base 驱动 AMI 搭配自定义容器镜像（ECR + NVIDIA Container Toolkit）。对于可断点续训的 GPU 任务，结合 Spot 实例可大幅降低算力成本。

### IPv6 支持与公网 IPv4 计费优化

所有现代 EC2 实例均原生支持双栈 IPv6（前提是 VPC 与子网已分配 IPv6 CIDR）。自 2024 年 2 月起，AWS 对**所有公网 IPv4 地址**（无论是否绑定运行中的实例）统一收取 \$0.005/小时（约 \$3.65/月/个）。将后端实例放入私有子网、仅在 ALB/CloudFront 暴露公网入口，或逐步启用纯 IPv6 子网，可有效消除大规模集群的 IPv4 账单。

### 专用实例（Dedicated Instances）与专用主机（Dedicated Hosts）

当面临严苛的合规隔离、物理核心级性能隔离或自带许可证（BYOL，如 Windows Server / SQL Server / Oracle 按物理插槽或核心计费）需求时，可选用 [Dedicated Instances](https://aws.amazon.com/ec2/purchasing-options/dedicated-instances/) 或 [Dedicated Hosts](https://aws.amazon.com/ec2/dedicated-hosts/)。其中 Dedicated Hosts 允许直接查看物理插槽与核心数，并支持复用现有本地软件许可。

## 常见坑点、配额与计费限制

{{< callout warning "T3/T4g 突发实例的 Unlimited 隐性账单陷阱" >}}
EC2 分为**固定性能实例**（如 M7i、C7g、R8g）与**突发性能实例**（如 T2、T3、T3a、T4g，[突发实例文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances.html)）。
- **T2 默认 Standard 模式**：空闲时积攒 CPU 积分，高负载时消耗；积分耗尽后 CPU 会被硬限流至基准线（如 10%–20%），导致服务响应断崖式恶化。
- **T3/T3a/T4g 默认 Unlimited 模式**：积分耗尽后**不会限流**，而是自动透支并在 24 小时滚动窗口未补齐时按超额积分自动计费（Linux 约 \$0.05/vCPU-小时，Windows 约 \$0.096/vCPU-小时）。持续高 CPU 负载若误用 T3/T4g Unlimited，账单可能反而高于同规格固定性能实例（如 `c7g`/`m7g`）。持续高 CPU 场景（视频转码、高并发网关、HPC）必须选用固定性能实例。
{{< /callout >}}

- **SSH 密钥权限错误**：新建私钥文件权限过宽会导致 `Permission denied (publickey)`（参考 [SSH 权限排错](https://stackoverflow.com/questions/1454629/aws-ssh-access-permission-denied-publickey-issue)），Linux/macOS 客户端必须执行 `chmod 400 key.pem` 且使用对应发行版的默认用户名（Amazon Linux 为 `ec2-user`，Ubuntu 为 `ubuntu`，Debian 为 `admin`）。
- **实例硬件退化与计划退役（Instance Retirement）**：底层物理机出现硬件故障预警时，AWS 会提前约两周发送退役通知。对于 EBS 根卷实例，手动执行一次 **Stop 再 Start**（非 Reboot）即可将实例迁移至健康宿主机，主动掌控切换窗口；但需注意：
  1. 挂载的本地临时盘（[Instance Store / Ephemeral Drives](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/InstanceStorage.html)）数据会在 Stop 时**彻底丢失**。
  2. 未绑定 Elastic IP 的动态公网 IP 会在重启后发生变化。
- **公网 IP 残留历史流量**：动态分配的公网 IP 属于 AWS 地址池循环复用，新实例或负载均衡器偶尔会收到指向前任租户的遗留扫描或业务请求；通常由安全组与 WAF 拦截即可，必要时可更换实例或 EIP。
- **EC2 API 限流与大规模枚举超时**：EC2 控制面 API 采用令牌桶[请求限流机制](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/query-api-troubleshooting.html#api-request-rate)（具体阈值未完全公开且动态调整）。若自研弹性调度器重度依赖 EC2 API，必须实现指数退避重试（Exponential Backoff with Jitter）；在大规模账号下调用 `describe-instances` 等列表接口时，务必使用 `--filters` 与分页参数（[CLI describe-instances 文档](https://docs.aws.amazon.com/cli/latest/reference/ec2/describe-instances.html)），避免无条件全量拉取触发超时或限流。
- **纯 EBS 与本地 NVMe 存储规划**：现代主流实例均默认仅配 EBS 存储，或仅在特定机型（如 `i4i`、`c7gd`）附带重启即丢的本地 NVMe 盘。规划容量与成本时必须将 EBS 卷费用、IOPS 与吞吐配额一并纳入核算。
- **User Data 大小硬限制**：实例启动脚本 `User Data` 的原始内容上限为 **16 KB**（按 Base64 编码前的原始字节计算，[实例元数据与 User Data 文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/instancedata-add-user-data.html)）。超长脚本应存放至 S3，并在 User Data 中拉取执行。
- **账号 vCPU 配额与 GPU 零配额限制**：AWS 按实例族分类实施 vCPU 维度的默认[服务配额](https://docs.aws.amazon.com/general/latest/gr/ec2-service.html)（取代了早期单纯按实例台数的限制，详见 [EC2 FAQ 实例数量限制](https://aws.amazon.com/ec2/faqs/#How_many_instances_can_I_run_in_Amazon_EC2)）。新注册账号对于 GPU（`G`/`P` 系列）或大规格 Spot 实例的默认 vCPU 配额通常为 **0**，需提前在 Service Quotas 控制台提交工单申请提额。
- **Noisy Neighbor 与 Dedicated Tenancy 的可用性反噬**：共享宿主机环境下偶尔会观察到 CPU `steal time` 升高（所谓 [Noisy Neighbor 问题](https://www.techtarget.com/searchcloudcomputing/definition/noisy-neighbor-cloud-computing-performance)，但 Linux 内核对 steal 时间的统计方式往往被过度解读，需结合架构冗余综合看待）。部分团队试图通过 [Dedicated Tenancy](https://aws.amazon.com/blogs/aws/amazon-ec2-dedicated-instances/) 将多台实例独占在同一台物理主机上以规避邻居干扰，但这会引入**反向灾难风险**：在共享租户下 20 台实例分散于多台宿主机，单台宿主机维护仅影响 1 台实例；而在专用租户下若 20 台实例落在同一物理主机，该宿主机维护将导致全部 20 台实例同时离线。

## 应用示例：典型场景与落地配置

### 适用业务场景

在生产私有子网中启动一台基于 **AWS Graviton4（`t4g.medium` 或 `c8g.large`）**的无状态应用实例，启用强制**IMDSv2**防护、**EBS 卷默认加密**、**终止保护**，并通过 IAM Instance Profile 接入 Systems Manager Session Manager（无需公网 IP 与 SSH 密钥）。

### 最小可运行 AWS CLI 配置示例

```bash
# 1. 在账户当前区域默认强制新实例使用 IMDSv2（一次性安全基线配置）
aws ec2 modify-instance-metadata-defaults \
  --http-tokens required \
  --http-put-response-hop-limit 1 \
  --http-endpoint enabled

# 2. 通过 SSM Parameter Store 动态获取最新的 Amazon Linux 2023 ARM64 AMI ID
AMI_ID=$(aws ssm get-parameter \
  --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64 \
  --query "Parameter.Value" --output text)

# 3. 启动生产级 Graviton 实例（强制 IMDSv2 + 终止保护 + gp3 加密根卷 + 无公网 IP）
aws ec2 run-instances \
  --image-id "${AMI_ID}" \
  --instance-type c8g.large \
  --subnet-id subnet-0123456789abcdef0 \
  --security-group-ids sg-0123456789abcdef0 \
  --iam-instance-profile Name=EC2AppSSMRoleProfile \
  --no-associate-public-ip-address \
  --disable-api-termination \
  --metadata-options "HttpTokens=required,HttpPutResponseHopLimit=1,HttpEndpoint=enabled" \
  --block-device-mappings '[{"DeviceName":"/dev/xvda","Ebs":{"VolumeSize":30,"VolumeType":"gp3","Iops":3000,"Throughput":125,"Encrypted":true,"DeleteOnTermination":true}}]' \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=prod-api-graviton},{Key=Env,Value=production}]'
```

上述命令启动的实例无公网 IP 暴露，杜绝了公网 IPv4 费用与 22 端口暴力破解风险；运维人员可直接通过 `aws ssm start-session --target <instance-id>` 建立审计加密终端连接。
