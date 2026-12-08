---
title: Elastic IPs（弹性公网 IP）
weight: 20
---

## 基础概念与核心机制

- **官方文档**：[Elastic IP 文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html) ∙ [EC2 FAQ（Elastic IP）](https://aws.amazon.com/ec2/faqs/#Elastic_IP) ∙ [定价说明](https://aws.amazon.com/ec2/pricing/on-demand/#Elastic_IP_Addresses) ∙ [公网 IPv4 计费公告](https://aws.amazon.com/blogs/aws/new-aws-public-ipv4-address-charge-public-ip-insights/) ∙ [BYOIP 指南](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-byoip.html)
- **Elastic IP（EIP）** 是面向 AWS 账号分配的静态公网 IPv4 地址。与 EC2 默认自动分配的临时公网 IP（实例停止再启动后即变化）不同，EIP 归属于您的 AWS 账号而非具体实例，可在实例、弹性网卡（ENI）、NAT Gateway 或 Network Load Balancer（NLB）之间快速重新绑定。
- **跨故障快速切换机制**：当运行中的 EC2 实例发生故障时，可以将 EIP 重新关联（Reassociate）到同一 Region 内的备用实例或 ENI，在无需等待客户端 DNS 缓存过期的情况下将公网流量切换到新实例。
- **作用边界**：EIP 属于 Region 级资源（绑定后可在同 Region 任意 AZ 的实例间重绑），且仅用于 IPv4；IPv6 地址本身全局唯一且静态归属于 ENI，无需类似 EIP 的机制。

## 选型替代与锁定风险

- **多数公网 Web 入口优先用负载均衡器替代 EIP**：对于单实例应用，直接绑定 EIP 并配置 DNS A 记录虽然简单，但生产环境通常应优先在实例前置放 **ALB / NLB** 或 **CloudFront**。原因包括：在负载均衡器后端增删实例比重新绑定 EIP 更快且支持优雅排空；DNS 可直接配置 Route 53 Alias 指向负载均衡器，无需人工维护静态 IP；ALB 还能顺带提供 ACM 免费 TLS 终止与 WAF 防护。
- **确实需要固定公网 IP 的场景**：
  - 外部合作伙伴防火墙强制要求固定出口 IP 白名单：将私有子网应用经由绑定 EIP 的 **NAT Gateway** 访问外部系统，向对方提供 2 至 3 个 AZ 的 NAT Gateway EIP 即可，无需给业务 EC2 直接挂 EIP。
  - 外部客户端要求固定入口 IP 白名单：优先使用 **NLB**（每个 AZ 可绑定指定 EIP）或 **AWS Global Accelerator**（提供全球任播的 2 个固定 Anycast 静态 IP，后端对接动态 IP 的 ALB）。
- **锁定风险**：AWS 分配的 EIP 无法随业务迁出 AWS，外部已加入白名单的 IP 在跨云迁移时必须通知所有合作方变更。若对 IP 资产所有权与跨云可移植性有硬性要求，应自行向 RIR（如 ARIN、APNIC、RIPE）申请 `/24` 及以上 IPv4 段，通过 **AWS BYOIP** 广播至 AWS，且 BYOIP 地址免收 AWS 公网 IPv4 小时费。

## 实战技巧与最佳实践

- **使用 Amazon VPC IPAM Public IP Insights 盘点地址消耗**：AWS 提供免费的 **Public IP Insights** 面板，可按资源类型（EC2、EIP、NAT Gateway、ALB/NLB、RDS、Fargate）列出账号内全部正在计费的公网 IPv4 地址及未关联的闲置 EIP，便于集中回收。
- **消除不必要的公网 IPv4**：将应用服务器、数据库、ECS/EKS 节点全部移入私有子网并关闭子网的 `MapPublicIpOnLaunch` 属性，通过 ALB/CloudFront 承接入站流量、通过共享 NAT Gateway 或 VPC Endpoint 处理出站流量，大幅削减公网 IPv4 数量。
- **推进 IPv6 迁移降低 IPv4 成本**：在 VPC 中启用双栈或 IPv6-only 子网，搭配免费 **Egress-Only Internet Gateway** 实现只出不进的公网访问；CloudFront、ALB、NLB、S3 Dual-stack 均已原生支持 IPv6，可逐步减少对公网 IPv4 地址的依赖。
- **使用 Reverse DNS 与白名单合规**：若自建邮件中继或合规接口需要固定反向解析（PTR 记录），可在控制台或 CLI 为 EIP 配置自定义反向 DNS 记录（需先通过 AWS 支持审批解除 25 端口限制）。

## 常见坑点、配额与计费限制

{{< callout caution "2024 年 2 月 1 日起：所有公网 IPv4 地址全面收费（无论是否已绑定）" >}}
早期旧文档记载「已绑定到运行中 EC2 实例的 Elastic IP 免费，仅闲置未绑定时收费」，该政策已全面失效。自 **2024 年 2 月 1 日** 起，AWS 对账号下 **每一个公网 IPv4 地址** 统一收取 **\$0.005/小时**（约 **\$3.60/月**，即每地址约 **\$43.80/年**），无论该地址是**已绑定还是未绑定**的 Elastic IP，或是 EC2、RDS、EKS、Fargate、NAT Gateway、ALB/NLB 自动分配的公网 IPv4 地址（仅 BYOIP 自带 IP 段免收此费；新账号前 12 个月 Free Tier 包含每月 750 小时 EC2 公网 IPv4 免费额度）。闲置未绑定的 EIP 依然持续按 \$0.005/小时计费，且同一实例绑定多个 EIP 时每一个均计费。
{{< /callout >}}

- **默认配额限制**：每个 AWS 账号在每个 Region 默认最多可申请 **5 个 Elastic IP**。业务需要更多时，可通过 Service Quotas 控制台或 [支持工单](https://console.aws.amazon.com/support/home#/case/create?issueType=service-limit-increase) 申请提额，申请时需说明具体业务用途与架构合理性。
- **无法官方申请连续 IPv4 地址段**：AWS [官方明确不支持](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/elastic-ip-addresses-eip.html) 通过常规 EIP 分配接口获取连续的 CIDR 块。虽然一次性批量分配多个 EIP 偶尔可能碰巧落在同一网段内，但不可依赖。如果必须向外部客户提供连续 IP 段用于防火墙放行，标准做法是使用 **BYOIP**（[Bring Your Own IP 文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-byoip.html)），导入自有最小 `/24` IPv4 网段。
- **企业支持的非官方连续段特例**：历史上部分 Enterprise Support 客户曾尝试通过客户经理提交商业理由申请专属连续 IP 块（例如早期 [Duo 的固定 IP 段](https://help.duo.com/s/article/1337?language=en_US) 中可见划归至 `AWS-DUOSECURITYINC` 的地址块 [ARIN RDAP 查询](https://search.arin.net/rdap/?query=54.241.191.128)），但这属于尽力而为的特殊审批，绝大多数情况下会被拒绝，不要将其纳入架构前提。
- **释放后不可保证找回（短窗口期恢复）**：EIP 一旦释放（Release）即回收到 AWS 地址池，虽然 `allocate-address --address <ip>` 在该 IP 未被其他账号重新分配前可能短暂支持找回，但无任何 SLA 保障。被外部系统写入白名单的核心 EIP 务必做好标签标识与 IAM 删除保护（禁止普通运维角色执行 `ec2:ReleaseAddress`）。

## 应用示例：典型场景与落地配置

### 适用业务场景

企业运维团队在 2024 年公网 IPv4 全面收费后，需要定期审计当前 Region 中所有闲置未绑定的 Elastic IP 并安全释放，同时为新增的跨可用区 NAT Gateway 规范分配带标签的固定出口 EIP（以便向外部支付网关报备白名单）。

### 最小可运行 AWS CLI 配置示例

```bash
export REGION="us-east-1"

# 1. 盘点当前 Region 所有未绑定任何实例或 ENI 的闲置 EIP（避免每月白付 $3.60/个）
aws ec2 describe-addresses \
  --region "$REGION" \
  --query "Addresses[?AssociationId==null].[AllocationId,PublicIp,Tags]" \
  --output table

# 2. 安全释放确认无用的闲置 EIP（替换 AllocationId）
# aws ec2 release-address --region "$REGION" --allocation-id eipalloc-0123456789abcdef0

# 3. 为生产 NAT Gateway 分配带明确用途标签的 EIP，并输出固定出口 IP 供合作方加白
ALLOC_ID=$(aws ec2 allocate-address \
  --region "$REGION" \
  --domain vpc \
  --tag-specifications 'ResourceType=elastic-ip,Tags=[{Key=Name,Value=prod-nat-az-a},{Key=Whitelist,Value=payment-gateway},{Key=Owner,Value=platform-net}]' \
  --query "AllocationId" --output text)

aws ec2 describe-addresses \
  --region "$REGION" \
  --allocation-ids "$ALLOC_ID" \
  --query "Addresses[0].[AllocationId,PublicIp]" \
  --output table
```

配合如下 IAM 拒绝策略可防止团队成员误释放已报备外部白名单的关键 EIP：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ProtectWhitelistedEIPsFromRelease",
      "Effect": "Deny",
      "Action": "ec2:ReleaseAddress",
      "Resource": "*",
      "Condition": {
        "StringEquals": {
          "ec2:ResourceTag/Whitelist": "payment-gateway"
        }
      }
    }
  ]
}
```
