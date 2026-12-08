---
title: AWS Direct Connect（混合云物理专线）
weight: 80
---

## 基础概念与核心机制

- **官方文档**：[Direct Connect 主页](https://aws.amazon.com/directconnect/) ∙ [用户指南](https://docs.aws.amazon.com/directconnect/latest/UserGuide/) ∙ [FAQ](https://aws.amazon.com/directconnect/faqs/) ∙ [定价说明](https://aws.amazon.com/directconnect/pricing/) ∙ [合作运营商目录](https://aws.amazon.com/directconnect/partners/) ∙ [高可用韧性指南](https://docs.aws.amazon.com/directconnect/latest/UserGuide/Resiliency.html)
- **AWS Direct Connect（DX）** 在企业本地数据中心、托管机房（Colocation）或办公网与 AWS 全球接入点（Direct Connect Locations）之间建立**私有的物理光纤以太网专线**，绕过不可预测的公共互联网，提供确定性的低延迟、低抖动与高吞吐连接，并显著降低从 AWS 向本地传出数据的流量单价。

### 接入形态、虚拟接口（VIF）与汇聚网关

- **Dedicated Connection（独享物理端口）**：直接向 AWS 申请独占物理端口，规格涵盖 **1 Gbps、10 Gbps、100 Gbps**（部分核心接入点已支持 **400 Gbps**），适合大流量、需要自控多条 VLAN 或启用 **MACsec（二层硬件链路加密，10G/100G 支持）** 的大型企业。
- **Hosted Connection（托管连接）**：通过 [AWS Direct Connect 合作运营商](https://aws.amazon.com/directconnect/partners/)（如 Equinix、Megaport、中国电信国际等）快速开通，带宽档位灵活覆盖 **50 Mbps 至 25 Gbps**。如果企业机房与 AWS 合作运营商已有互联，开通周期可从数周缩短至数天甚至数分钟。
- **三类虚拟接口（Virtual Interfaces，VIF，均基于 802.1Q VLAN 与 eBGP 动态路由）**：
  1. **Private VIF**：直连单个 VPC 的 Virtual Private Gateway（VGW），或经由 **Direct Connect Gateway（DXGW）** 访问同一账号/跨账号、跨全球 Region 的多个 VPC（最多 20 个 VGW）。
  2. **Public VIF**：直接经专线访问 AWS 公网服务端点（如 Amazon S3、DynamoDB、KMS、EC2 公网 IP 段），无需绕行公网或搭建 NAT，适合海量本地备份直传 S3。
  3. **Transit VIF**：专用于对接 **Direct Connect Gateway + AWS Transit Gateway（TGW）**，在多账户、数十上百个 VPC 的企业 Landing Zone 中实现集中式混合云路由汇聚。
- **AWS Direct Connect SiteLink**：开启后允许分布在世界各地的两个 Direct Connect 物理接入点之间直接经由 AWS 全球私有骨干网互通，无需先进入某个 AWS Region 的 VPC 绕行。

## 选型替代与锁定风险

- **Direct Connect vs Site-to-Site VPN**：
  - **Site-to-Site VPN**：分钟级开通、无物理施工、自带 IPsec 端到端加密、月固定费极低（约 \$36.50/月），但走公共互联网存在延迟波动，单隧道吞吐上限约 1.25 Gbps（开启 ECMP 跨多隧道对接 TGW 可叠加）。
  - **Direct Connect**：提供 1G–100G 级稳定带宽和极低抖动，AWS 出站流量费从公网 \$0.09/GB 骤降至约 \$0.02/GB（美东参考价），但存在端口月租、运营商电路费以及数周的物理交付周期。
- **典型混合云适用场景**：
  - 将企业本地核心身份系统（如 **Corporate LDAP / Active Directory / Kerberos**）平滑延伸至 AWS VPC 内的 EC2/EKS 节点。
  - 出于金融监管、合规审计或遗留主机限制，必须留在本地机房的核心交易系统或大型数据库，需要被 VPC 内云上微服务低延迟稳定调用。
  - 每天从本地向 AWS 同步数 TB 至数百 TB 的视频素材、科研数据或容灾日志。
- **锁定评估**：Direct Connect 在客户端侧运行标准 **IEEE 802.1Q VLAN** 与 **BGP-4** 路由协议，属于完全通用的网络标准，物理光纤接入到 Equinix/Megaport 等中立互联机房（Cloud On-Ramp）后，可同时分接 AWS Direct Connect、Google Cloud Interconnect 与 Azure ExpressRoute，跨云架构自由度极高。

## 实战技巧与最佳实践

- **绝不依赖单条 Direct Connect 专线承载生产核心业务**：物理光纤施工误挖、本地接入机房断电或端口硬件故障均可能导致单线中断。官方 [Direct Connect 韧性模型](https://docs.aws.amazon.com/directconnect/latest/UserGuide/Resiliency.html) 将高可用分为三档：
  - **开发/测试（单线）**：1 条 DX + 1 条 **Site-to-Site VPN** 公网加密备线（BGP 路由优选 DX，断线自动切 VPN）。
  - **高韧性（High Resiliency）**：在不同 Direct Connect Location 各接入 1 条专线（共 2 条）。
  - **最高韧性（Maximum Resiliency，SLA 99.99%）**：在至少 2 个不同 Direct Connect Location 各接入 2 条专线（共 4 条，双设备双端口冗余）。
- **原生 Direct Connect 默认不加密，合规场景需补齐加密层**：物理专线仅保证链路私有隔离，不自动加密载荷。若业务受金融/医疗法规要求全链路加密，有三种标准做法：
  1. 在 10G/100G 独享端口启用硬件级 **MACsec** 加密（本地路由器至 AWS 接入点段零性能损耗）；
  2. 在 **Public VIF** 之上建立 **AWS Site-to-Site VPN**（IPsec 跑在物理专线内部，兼具专线低抖动与端到端 IPsec 加密）；
  3. 在应用层全面强制 TLS 1.3 / mTLS。
- **开启 BFD（Bidirectional Forwarding Detection）加速故障收敛**：默认 BGP Keepalive/Hold Timer 检测断线可能需要长达 90 秒。在本地路由器与 AWS VIF 上开启 **BFD** 后，链路中断可在毫秒至秒级触发 BGP 撤回，迅速将流量切换至备用专线或 VPN 隧道。
- **用 Direct Connect Gateway + Transit Gateway 避免 VIF 爆炸**：早期每接入一个 VPC 都要在本地路由器上单独建一个 VLAN 和 BGP 会话（Private VIF），VPC 超过 10 个后路由运维极其繁琐。现代多 VPC 架构统一只建 1 个 **Transit VIF -> Direct Connect Gateway -> Transit Gateway**，后续新增任意数量业务 VPC 均在云端完成挂载，本地路由器零变更。

## 常见坑点、配额与计费限制

- **交付周期长且需提前规划物理拉线**：申请独享端口后需下载 **LOA-CFA（授权委托书与机房接入设施分配单）** 并交由本地运营商完成机房内跳纤（Cross-Connect）与最后一公里电路拉通，全流程常耗时 2 至 8 周；项目上线前务必先用 Site-to-Site VPN 跑通联调，再平滑切换至 DX。
- **成本由三部分叠加构成**：除 AWS 侧收取的 **端口小时费**（如 `us-east-1` 1 Gbps 独享约 \$0.30/小时 ≈ \$219/月，10 Gbps 约 \$2.25/小时 ≈ \$1,642/月）和 **AWS 出站流量费**（约 \$0.02/GB，入站免费）外，企业还必须向第三方电信运营商或托管机房支付昂贵的**本地电路月租与跳纤费**，预算评估切勿遗漏运营商侧报价。
- **BGP 路由前缀数量上限**：每条 Private VIF / Transit VIF 从本地向 AWS 宣告的 BGP 路由前缀上限默认仅为 **100 条**（超过限制会直接触发 BGP 会话重置断网！），从 AWS 向本地宣告的上限为 200 条（Transit VIF 对 DXGW 的允许前缀汇总上限为 200 条）。本地侧务必在边界路由器上做好 **CIDR 路由汇总（Summarization）**，严禁把细碎的 `/28`、`/32` 路由直接灌入 DX。
- **Hosted Connection 的 VIF 限制**：通过合作伙伴开通的 Hosted Connection 每条连接仅支持创建 **1 个 VIF**（且单条连接不支持自行调整带宽，扩容需新建更高规格连接），而独享端口支持多达 50 个 VIF（搭配 1 个 Transit VIF）以及 **LAG（链路聚合组）** 捆绑多条物理链路扩容。

## 应用示例：典型场景与落地配置

### 适用业务场景

金融/制造企业本地 IDC 运行核心交易数据库与内网 LDAP，需通过物理专线低延迟、高可用地接入云上的生产集群 VPC（VPC A）与数据平台 VPC（VPC B），同时以公网 Site-to-Site VPN 作为自动故障切换备线，并通过 Route 53 Resolver 打通云上与本地私有域名解析。

{{< figure src="arch-hybrid-direct-connect.svg" caption="企业 IDC 经 Direct Connect 专线与 Site-to-Site VPN 备线接入多 VPC 混合云架构" >}}

数据与路由流向说明：

1. **主链路（物理专线）**：本地 IDC 边界路由器（Customer Router）通过光纤直连 AWS Direct Connect Location（1G/10G/100G 端口），经 **Transit VIF** 与 **Direct Connect Gateway** 建立 eBGP 会话，再聚合接入区域内的 **AWS Transit Gateway（TGW）**。
2. **备链路（IPsec VPN 自动切换）**：同一台本地路由器通过公网与 TGW 建立冗余的 **Site-to-Site VPN** 隧道。由于 TGW 路由选择默认优先 Direct Connect（或通过 BGP Local Preference / AS-Path Prepend 显式控制），正常流量全走专线，专线中断时由 BFD/BGP 自动秒级切至 VPN 备线。
3. **多 VPC 与混合 DNS 互通**：TGW 将私有网段路由分发至 VPC A（运行 ECS/EC2 与 Route 53 Resolver）与 VPC B（运行 Redshift/RDS 与 PrivateLink Endpoint），实现本地核心系统与多套云上集群的全私网双向通信。

### 最小可运行 AWS CLI 配置示例

以下命令演示在已有 Direct Connect 物理连接（`dxcon-xxxx`）与 Transit Gateway（`tgw-xxxx`）的前提下，创建 Direct Connect Gateway、关联 TGW 并配置 Transit VIF：

```bash
export REGION="us-east-1"
export DX_CONN_ID="dxcon-01234567"
export TGW_ID="tgw-0abcdef1234567890"
export DXGW_ASN=64512
export CUSTOMER_ASN=65000

# 1. 创建全球级 Direct Connect Gateway（指定云端私有 BGP ASN）
DXGW_ID=$(aws directconnect create-direct-connect-gateway \
  --direct-connect-gateway-name "prod-hybrid-dxgw" \
  --amazon-side-asn "$DXGW_ASN" \
  --query "directConnectGateway.directConnectGatewayId" --output text)

# 2. 将 Direct Connect Gateway 关联至 Transit Gateway，并声明允许宣告回本地的汇总网段
aws directconnect create-direct-connect-gateway-association \
  --region "$REGION" \
  --direct-connect-gateway-id "$DXGW_ID" \
  --gateway-id "$TGW_ID" \
  --add-allowed-prefixes-to-direct-connect-gateway \
    cidr=10.0.0.0/16 cidr=10.1.0.0/16

# 3. 在物理专线上创建 Transit VIF（VLAN 100，对接本地边界路由器 BGP）
aws directconnect create-transit-virtual-interface \
  --region "$REGION" \
  --connection-id "$DX_CONN_ID" \
  --new-transit-virtual-interface "{
    \"virtualInterfaceName\": \"prod-idc-transit-vif\",
    \"vlan\": 100,
    \"asn\": ${CUSTOMER_ASN},
    \"mtu\": 8500,
    \"addressFamily\": \"ipv4\",
    \"directConnectGatewayId\": \"${DXGW_ID}\",
    \"enableSiteLink\": false
  }"
```
