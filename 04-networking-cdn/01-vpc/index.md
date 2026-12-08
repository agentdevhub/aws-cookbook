---
title: Amazon VPC、网络安全、Security Group 与 PrivateLink
weight: 10
---

## 基础概念与核心机制

- **官方文档**：[VPC 主页](https://aws.amazon.com/vpc/) ∙ [用户指南](https://docs.aws.amazon.com/vpc/latest/userguide/) ∙ [FAQ](https://aws.amazon.com/vpc/faqs/) ∙ [Security Group 文档](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-groups.html) ∙ [定价说明](https://aws.amazon.com/vpc/pricing/) ∙ [AWS PrivateLink 主页](https://aws.amazon.com/privatelink/) ∙ [Interface Endpoint 指南](https://docs.aws.amazon.com/vpc/latest/privatelink/create-interface-endpoint.html) ∙ [PrivateLink 定价](https://aws.amazon.com/privatelink/pricing/)
- **Amazon VPC（Virtual Private Cloud）** 是 AWS 资源的虚拟网络隔离层。开发者自行规划私有 CIDR 网段、子网划分、路由表和网关，构建接近传统数据中心但由软件定义的网络拓扑。
- **从 EC2-Classic 到全量 VPC**：自 [2013 年 12 月 4 日起](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/using-vpc.html)，新建 AWS 账号全部默认为 EC2-VPC 模式并自动附带一个 Default VPC；AWS 已于 2023 年 8 月彻底退役 EC2-Classic，所有现代工作负载均运行在 VPC 内。历史迁移参考仍可查阅 [VPC 迁移文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/vpc-migrate.html)、[EIP 迁移说明](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html#using-eip-migration) 以及社区零停机案例 [PlayFab 迁移实践](https://blog.playfab.com/blog/how-playfab-migrated-ec2-classic-vpc-zero-downtime)。

### 核心组件与数据包路径

- **CIDR 与子网（Subnet）**：每个 VPC 绑定到单一账号和单一 Region，支持 `/16` 至 `/28` 的 IPv4 CIDR 块及最多 5 个附加 CIDR 块，并可关联 AWS 分配或 BYOIPv6 的 `/56` IPv6 CIDR 块。Subnet 严格绑定在单个可用区（AZ）内，子网是否「公有」并不由属性开关决定，而是取决于其关联的 **Route Table（路由表）** 是否存在指向 **Internet Gateway（IGW）** 的默认路由（`0.0.0.0/0` 或 `::/0`）。
- **出网通道（IGW、NAT Gateway 与 Egress-Only IGW）**：
  - **Internet Gateway（IGW）**：水平扩展、高可用的 VPC 级公网网关，负责具备公网 IP 实例的双向公网访问。
  - **NAT Gateway**：部署在公有子网并绑定 Elastic IP，使私有子网实例能够主动访问公网（拉取依赖、调用外部 API）同时拒绝公网主动入站。生产环境应按可用区分别部署 NAT Gateway 以消除跨 AZ 单点故障和跨 AZ 流量费。
  - **Egress-Only Internet Gateway**：专用于 IPv6 的单向出网网关（[文档](https://docs.aws.amazon.com/vpc/latest/userguide/egress-only-internet-gateway.html)），在 IPv6 环境下替代 IPv4 NAT Gateway 的出站隔离角色且免费使用。
- **双层访问控制（Security Group vs NACL）**：

{{< table title="Security Group 与 Network ACL 核心机制对比" >}}
| 对比维度 | Security Group（安全组） | Network ACL（网络访问控制列表） |
|---|---|---|
| 作用边界 | 弹性网卡（ENI）级，可跨子网附加到多个实例 | 子网级，作用于进出该子网的全部流量 |
| 状态模型 | **有状态（Stateful）**：允许的入站流量其返回出站流量自动放行，反之亦然 | **无状态（Stateless）**：入站与出站规则相互独立，必须显式放行回程临时端口 |
| 规则动作 | 仅支持 `Allow`（默认隐式拒绝一切未匹配入站） | 同时支持 `Allow` 与 `Deny` |
| 评估方式 | 合并评估所有关联规则后决定放行与否 | 按规则编号从小到大顺序匹配，命中即停止 |
| 典型用途 | 主力细粒度防火墙，支持引用其他 Security Group ID 作为源/目标 | 子网边界粗粒度隔离、显式拉黑恶意 IP 段 |
{{< /table >}}

- **VPC Endpoints 与 AWS PrivateLink**：
  - **Gateway Endpoints**：免费路由表条目级通道，支持 **Amazon S3** 和 **DynamoDB**。配置后，私有子网访问 S3/DynamoDB 的流量直接经由 AWS 内部网络转发，绕过 NAT Gateway，彻底免除 NAT 数据处理费。
  - **Interface Endpoints（AWS PrivateLink）**：在目标私有子网部署弹性网卡（ENI）并分配私有 IP，使超过 150 项 AWS 服务（KMS、SQS、ECR、STS、Secrets Manager 等）及第三方 SaaS 能够像本地私网地址一样访问，流量全程不经过公网。通过 [VPC Endpoint Service](https://docs.aws.amazon.com/vpc/latest/privatelink/create-endpoint-service.html) 还可将自有 NLB/GWLB 后端以单向私网方式暴露给其他 AWS 账号，避免 CIDR 冲突。

### 可观测性与排障工具

- **VPC Flow Logs**：捕获 VPC、子网或单个 ENI 的 IP 流量元数据（源/目标 IP、端口、协议、数据包数、`ACCEPT`/`REJECT` 状态），可投递至 CloudWatch Logs、Amazon S3 或 Amazon Data Firehose，用于安全审计、性能排查与取证分析（[VPC Flow Logs 指南](https://docs.aws.amazon.com/vpc/latest/userguide/flow-logs.html)，社区 CLI 检索工具 [flowlogs-reader](https://github.com/obsrvbl/flowlogs-reader)）。
- **VPC Reachability Analyzer**：静态配置分析工具，无需发送真实探测包即可分析源资源到目标资源之间的路由表、NACL、Security Group、IGW、VPC Peering 和 Transit Gateway 规则，直接定位被哪一条规则阻断。

## 选型替代与锁定风险

- **VPC 基础网络是强绑定层**：EC2、RDS、ElastiCache、EKS、Lambda（VPC 内模式）均运行在 VPC 之上，CIDR 规划、路由表和 Security Group 属于基础设施底层原语，跨云迁移时需在 Terraform/OpenTofu 等 IaC 层重映射为 GCP VPC 或 Azure VNet。
- **私网远程接入选型**：
  - **AWS Client VPN**：全托管 OpenVPN 兼容服务，免运维但按终端节点小时数与连接时长持续计费。
  - **AWS Systems Manager Session Manager / EC2 Instance Connect Endpoint**：现代生产环境优先用无堡垒机、无公网 SSH 端口的 IAM 鉴权通道替代传统 SSH 堡垒机。
  - **自建 OpenVPN / WireGuard**：成本敏感团队仍可在 EC2 部署 [OpenVPN](https://openvpn.net/)（[官方 AMI](https://docs.openvpn.net/how-to-tutorialsguides/virtual-platforms/amazon-ec2-appliance-ami-quick-start-guide/) 免费版限 2 并发连接；使用 Linux 原生 `openvpn` 包或开源脚本 [Nyr/openvpn-install](https://github.com/Nyr/openvpn-install) 无并发限制）或 WireGuard / Tailscale 实现点到站点访问。
- **NAT 出网选型**：托管 **NAT Gateway** 免运维、单 AZ 支持高达 100 Gbps 突发带宽，但按小时和每 GB 处理量收费；若私有子网存在数十 TB 以上公网出站流量且允许一定运维投入，可评估自维护 [NAT Instance](https://docs.aws.amazon.com/vpc/latest/userguide/VPC_NAT_Instance.html)（如 `fck-nat`）或优先启用 IPv6 搭配免费 Egress-Only IGW（对照见 [NAT 对比文档](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-nat-comparison.html)）。
- **多 VPC 互联选型**：少量 VPC 间点对点互通优先用 **VPC Peering**（无网关小时费，无额外数据处理费，仅付跨 AZ/跨 Region 流量费）；超过 5 个 VPC 或需要混合云路由汇聚时改用 **AWS Transit Gateway**；若仅需单向暴露特定微服务端口且存在网段重叠风险，优先选用 **AWS PrivateLink**。

## 实战技巧与最佳实践

{{< callout tip "安全组引用优于硬编码 CIDR" >}}
在多层架构中，始终将上游资源的 **Security Group ID** 作为下游 Security Group 入站规则的 Source（例如 Web 层 `sg-web` 仅允许来自 ALB 的 `sg-alb` 访问应用端口，数据库层 `sg-db` 仅允许来自 `sg-web` 访问 5432 端口），而不是填写子网 CIDR。实例弹性扩缩容或更换私有 IP 时规则自动生效，无需维护 IP 列表。
{{< /callout >}}

- **最小暴露面与端口卫生（Port Hygiene）**：Security Group 是服务器的第一道防线，默认拒绝所有入站流量。在 ALB/NLB 后端仅开放应用监听端口（且只对负载均衡器安全组开放），生产环境关闭公网 22 端口改用 SSM Session Manager。同时建议为不同内部服务分配清晰的非默认端口区间（如前端 3010、后端服务 3020/3021、PostgreSQL 5432），并为每类角色绑定独立 Security Group，这样即使后端节点误启动监听在 80 端口的 Nginx/Apache 也不会意外暴露。
- **通过 VPN 或私网收口管理面**：切勿将内部管理后台、监控面板或调试接口直接暴露到公网（即使带登录认证）。将管理后台置于私有子网并仅允许经由 [VPC VPN](https://docs.aws.amazon.com/vpn/latest/s2svpn/VPC_VPN.html) 或内网跳板访问，可大幅缩小攻击面；例如应用框架（如 Ruby on Rails YAML 解析器）出现高危漏洞时，仅私网可达的后台不会在第一时间被全网自动化扫描攻陷。大型团队或受合规监管场景可结合 VPN 与专用 [堡垒机模式](https://www.pandastrike.com/posts/20141113-bastion-hosts)（或升级为 SSM Session Manager 审计会话）统一管控。
- **提前规划多环境与多区域拓扑**：简单试验可使用 Default VPC，一旦进入生产应按「公有子网（ALB/NAT）/ 私有应用子网（EC2/ECS/EKS）/ 隔离数据子网（RDS/ElastiCache）」三层划分，并覆盖至少 2 至 3 个可用区，同时为所有非生产、生产、混合云 IDC 预留互不重叠的 RFC 1918 网段（拓扑规划参考 [VPC 最佳实践](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-security-best-practices.html)）。
- **VPC 中双栈 IPv6 与 BYOIPv6**：新旧 VPC 均可关联 IPv6 CIDR 块。早期 AWS 仅支持系统自动分配 IPv6 地址段，如今已支持 [Bring Your Own IP（BYOIP）](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-byoip.html) 导入自有 IPv6 地址块，结合 IPv6-only 子网与 Egress-Only IGW 可显著削减公网 IPv4 费用。
- **私有子网必配 S3 / DynamoDB Gateway Endpoint**：凡是私有子网内的 EC2/ECS/Lambda 需要读写 S3 或 DynamoDB，务必在路由表挂载免费的 Gateway Endpoint。该配置无需修改任何业务代码即可把海量 S3 流量从高价 NAT Gateway 上切走。

## 常见坑点、配额与计费限制

- **作用域严格隔离**：VPC 绑定在单一账号和单一 Region，Subnet 绑定在单一可用区，Security Group 绑定在单一 VPC（跨 VPC 仅在同一 Region 的 VPC Peering 场景下支持引用对端安全组）。多 VPC 部署工具（Terraform、CDK、Ansible）必须隔离各 VPC 的安全组标识。
- **Gateway Endpoint 与 Interface Endpoint 的边界**：历史文档常提及「VPC Endpoint 仅支持 S3 和 DynamoDB」，这仅指**免费路由表型 Gateway Endpoint**；其余 150 余项 AWS 服务需使用按小时与流量计费的 **Interface Endpoint（PrivateLink）**。若存在严格的私有子网出站域名白名单合规要求，可结合 **AWS Network Firewall**、**Route 53 Resolver DNS Firewall**，或在传统自建 NAT 场景下参考 [Squid DNS 过滤方案](https://aws.amazon.com/blogs/security/how-to-add-dns-filtering-to-your-nat-instance-with-squid/) 控制外联域名。
- **IPv4 与 IPv6 规则相互独立**：Security Group 和 Route Table 对 IPv4（`0.0.0.0/0`）与 IPv6（`::/0`）分别独立维护条目。开启双栈后，务必同步检查 IPv6 入出站规则，避免 IPv6 侧意外全放行或路由不通。
- **RDS 强制要求多可用区子网组**：新建 RDS 实例必须关联包含至少两个不同可用区子网的 [DB Subnet Group](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_VPC.WorkingWithRDSInstanceinaVPC.html#USER_VPC.Subnets)。Default VPC 默认每 AZ 均建有子网因此不会报错，但自定义 VPC 若仅建了单 AZ 子网将导致创建 RDS 失败。
- **误删 Default VPC 可重建**：若误删了 [Default VPC](https://docs.aws.amazon.com/vpc/latest/userguide/default-vpc.html)，可通过控制台或 AWS CLI `aws ec2 create-default-vpc` 重新创建（[文档](https://docs.aws.amazon.com/vpc/latest/userguide/default-vpc.html#create-default-vpc)）。
- **VPC Peering 流量成本与网段规划**：历史使用 [ClassicLink](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/vpc-classiclink.html) 时需避开 EC2-Classic 网段重叠（EC2-Classic 已退役）；现代架构使用 VPC Peering 或 Transit Gateway 时同样严禁 CIDR 重叠，且需评估跨 AZ / 跨 Region 流量费（[VPC Peering 计费 FAQ](https://aws.amazon.com/vpc/faqs/#Peering_Connections)），跨 AZ 互联流量每 GB 双向合计收取 \$0.02（出站 \$0.01/GB + 入站 \$0.01/GB），高吞吐微服务调用可能产生可观账单。
- **VPN 凭据泄露处理**：Site-to-Site VPN 的预共享密钥（PSK）一旦丢失或泄露，早期必须删除并重建 VPN 连接，如今可在维护窗口内修改隧道选项（`modify-vpn-tunnel-options`）轮换 PSK 或重建隧道，操作说明见 [替换泄露 VPN 凭据指南](https://docs.aws.amazon.com/vpn/latest/s2svpn/VPC_VPN.html#CompromisedCredentials)。

{{< callout caution "NAT Gateway 隐性账单与 Interface Endpoint 成本核算" >}}
在 `us-east-1` 区域，每个 **NAT Gateway** 固定收费 \$0.045/小时（约 \$32.85/月）外加 \$0.045/GB 数据处理费（另加所绑 EIP 的 \$0.005/小时）。若私有子网内大数据作业每月读写 50 TB S3 数据而未配置 S3 Gateway Endpoint，仅 NAT 数据处理费即高达 \$2,250/月。另一方面，**Interface Endpoint（PrivateLink）** 按每个可用区 ENI \$0.01/小时（约 \$7.30/月/AZ）和 \$0.01/GB 计费；如果开启了 10 项服务 × 3 个 AZ，仅空置小时费即约 \$219/月，小流量低敏感服务应权衡走集中式 NAT 还是专用 Interface Endpoint。
{{< /callout >}}

## 应用示例：典型场景与落地配置

### 适用业务场景

企业生产系统要求计算节点（EC2/ECS）完全部署在无公网 IP 的私有子网中，同时满足三项需求：多可用区高可用出网、大规模读写 S3/DynamoDB 零 NAT 处理费、调用 KMS/SQS/ECR 等敏感 API 全程走 AWS 私网骨干。

{{< figure src="arch-vpc-privatelink.svg" caption="多可用区 VPC 公私子网隔离、NAT Gateway、Gateway Endpoint 与 AWS PrivateLink 架构" >}}

数据与请求流向说明：

1. **公网出站路径**：AZ-A（`10.0.11.0/24`）与 AZ-B（`10.0.12.0/24`）私有子网中的 EC2/ECS 实例通过各自所在可用区的路由表将默认路由 `0.0.0.0/0` 指向同 AZ 公有子网（`10.0.1.0/24`、`10.0.2.0/24`）的 NAT Gateway（各绑定一个 Elastic IP），再经 Internet Gateway 访问外部公网，避免跨 AZ 流量费与单点故障。
2. **S3 / DynamoDB 免费私网通道**：私有子网路由表自动注入 S3/DynamoDB 的 Managed Prefix List，指向 Gateway Endpoint，海量对象读写流量绕过 NAT Gateway 直接进入 S3/DynamoDB。
3. **PrivateLink 私网直连**：私有子网中部署 KMS/SQS/ECR 的 Interface Endpoint ENI 并开启 Private DNS，业务代码继续使用标准服务域名即可自动解析到 ENI 私有 IP，流量全程不离 AWS 骨干网。

### 最小可运行 AWS CLI 配置示例

以下命令演示如何在现有 VPC 中创建 S3 Gateway Endpoint、KMS Interface Endpoint，并配置基于安全组引用的最小权限规则与 VPC Flow Logs：

```bash
# 变量替换为您环境中的实际 ID
export REGION="us-east-1"
export VPC_ID="vpc-0123456789abcdef0"
export PRIV_SUBNET_A="subnet-0aaaa1111bbbb2222"
export PRIV_SUBNET_B="subnet-0cccc3333dddd4444"
export PRIV_RT_A="rtb-01111aaaa2222bbbb"
export PRIV_RT_B="rtb-03333cccc4444dddd"
export APP_SG_ID="sg-0app123456789abcd"

# 1. 创建免费的 S3 Gateway Endpoint 并注入两个私有子网路由表
aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Gateway \
  --service-name "com.amazonaws.${REGION}.s3" \
  --route-table-ids "$PRIV_RT_A" "$PRIV_RT_B"

# 2. 为 PrivateLink Interface Endpoint 创建专用安全组（仅允许应用安全组访问 HTTPS 443）
VPCE_SG_ID=$(aws ec2 create-security-group \
  --region "$REGION" \
  --group-name "sg-vpce-privatelink" \
  --description "Allow HTTPS from app workloads to PrivateLink ENIs" \
  --vpc-id "$VPC_ID" \
  --query "GroupId" --output text)

aws ec2 authorize-security-group-ingress \
  --region "$REGION" \
  --group-id "$VPCE_SG_ID" \
  --protocol tcp \
  --port 443 \
  --source-group "$APP_SG_ID"

# 3. 创建 KMS Interface Endpoint 并启用 Private DNS
aws ec2 create-vpc-endpoint \
  --region "$REGION" \
  --vpc-id "$VPC_ID" \
  --vpc-endpoint-type Interface \
  --service-name "com.amazonaws.${REGION}.kms" \
  --subnet-ids "$PRIV_SUBNET_A" "$PRIV_SUBNET_B" \
  --security-group-ids "$VPCE_SG_ID" \
  --private-dns-enabled

# 4. 开启 VPC Flow Logs 并将拒绝与放行日志投递到指定 S3 存储桶
aws ec2 create-flow-logs \
  --region "$REGION" \
  --resource-type VPC \
  --resource-ids "$VPC_ID" \
  --traffic-type ALL \
  --log-destination-type s3 \
  --log-destination "arn:aws:s3:::my-org-vpc-flow-logs-bucket/vpc-prod/"
```
