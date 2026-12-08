---
title: Amazon Route 53（权威 DNS 与流量路由）
weight: 60
---

## 基础概念与核心机制

- **官方文档**：[Route 53 主页](https://aws.amazon.com/route53/) ∙ [开发者指南](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/) ∙ [FAQ](https://aws.amazon.com/route53/faqs/) ∙ [定价说明](https://aws.amazon.com/route53/pricing/) ∙ [Alias 与非 Alias 记录对比](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resource-record-sets-choosing-alias-non-alias.html) ∙ [路由策略指南](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy.html) ∙ [Route 53 Resolver 指南](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/resolver.html)
- **Amazon Route 53** 是 AWS 提供的全球高可用权威域名系统（DNS）服务（命名源于 DNS 标准 UDP/TCP 53 端口，同时也是 AWS 极少数提供 **100% 可用性 SLA** 的服务之一）。它同时整合了域名注册（Domain Registration）、公有/私有托管区解析（Public / Private Hosted Zones）、健康检查与流量调度以及混合云 DNS 解析器（Route 53 Resolver）。

### Alias 记录与 CNAME 的核心差异

- **Alias 记录**并非 RFC 标准 DNS 记录类型，而是 Route 53 提供的服务端解析扩展（其他 DNS 厂商常称作 ANAME 或 CNAME Flattening）：
  - **支持根域名（Zone Apex）**：标准 DNS 规范禁止根域名（如 `example.com`）设置 CNAME，但可通过 Route 53 **A/AAAA Alias 记录**直接指向 ALB、NLB、CloudFront、S3 静态网站、API Gateway 或同 Hosted Zone 内的其他记录。
  - **动态跟踪与免费查询**：当后端 ALB 或 CloudFront 底层 IP 扩缩变化时，Route 53 在权威节点侧直接返回最新 A/AAAA 地址，客户端无需多做一次 CNAME 递归查询；更重要的是，**指向受支持 AWS 资源的 Alias 查询完全免费**（普通 CNAME 查询则按次数计费）。
  - **支持多种记录类型**：视目标类型不同，Route 53 可创建 A、AAAA、CNAME 等多种 Alias 记录。

### 路由策略（Routing Policies）与健康检查

Route 53 支持覆盖单区到全球多活的完整调度策略：

{{< table title="Amazon Route 53 核心路由策略与适用场景" >}}
| 路由策略 | 调度机制 | 典型适用场景 |
|---|---|---|
| Simple（简单路由） | 单记录返回单个或多个值（客户端随机选一），不支持挂健康检查 | 单地域标准 Web 入口 |
| Weighted（加权路由） | 按权重比例（0–255）分配解析流量 | 蓝绿/金丝雀发布、跨集群灰度迁移 |
| Latency（延迟路由） | 根据终端用户到各 AWS Region 的实时网络延迟，自动路由至最低延迟区域 | 全球多区域部署、降低跨洋 RTT |
| Failover（故障转移） | 主（Primary）备（Secondary）模式，主端健康检查失败时自动切至备端 | 异地冷备/热备容灾、静态维护页降级 |
| Geolocation（地理位置） | 按用户所在大洲/国家/美国州精准路由 | 内容版权区域隔离、数据驻留合规、多语言站点 |
| Geoproximity（地理临近度） | 按资源与用户地理距离路由，并通过 Bias 偏移值动态扩大或缩小覆盖半径 | 跨区域容量动态微调（需搭配 Traffic Flow 或 API 配置） |
| Multivalue Answer（多值应答） | 最多随机返回 8 条健康记录（结合健康检查自动剔除故障 IP） | 轻量级客户端侧 DNS 负载均衡（不能替代 ELB） |
| IP-Based（基于来源 IP） | 按客户端源 IP CIDR 段精准映射目标端点 | ISP 线路精细调度、专线/大客户专属入口 |
{{< /table >}}

- **Health Checks（健康检查）**：支持三类检查方式：从全球多探测点直接发起 HTTP/HTTPS/TCP 端点探测（支持匹配响应体字符串）、聚合多个子检查的 **Calculated Health Check**（如 N 个端点中至少 M 个健康），以及绑定 **CloudWatch Alarm** 的健康检查（适用于监测私有子网内无法公网探测的数据库或队列积压状态）。
- **Private Hosted Zones 与 Route 53 Resolver**：Private Hosted Zone 用于在关联的 VPC 内部提供私有域名解析（如 `db.internal.corp`）；**Route 53 Resolver** 通过在 VPC 内创建 **Inbound Endpoint**（接收本地 IDC 转发来的 AWS 私有域名查询）与 **Outbound Endpoint + Forwarding Rules**（将 VPC 内对企业内网域名的查询转发回本地 IDC DNS 服务器），原生打通混合云双向私有 DNS。

## 选型替代与锁定风险

- **市场地位与替代品**：早期 AWS 在 DNS 市场渗透较慢（传统企业更看重老牌供应商关系），如今 Route 53 已成为大多数 AWS 用户的默认权威 DNS（参考历史 [Datanyze 市场占比统计](https://www.datanyze.com/market-share/dns/)），价格相比传统商业 DNS 极为低廉，且内置地理路由、延迟路由等昔日高价企业功能。常见替代方案包括 **Cloudflare DNS**（免费层强、全球 Anycast 解析速度通常领先）、**NS1**，以及老牌商业 DNS 如 [UltraDNS](https://www.neustar.biz/services/dns-services)、[Dyn / Oracle DNS](https://www.oracle.com/cloud/networking/dns/) 和性价比方案 [DNSMadeEasy](https://dnsmadeeasy.com/)。
- **解析性能评估**：在第三方全球 DNS 基准测试（如历史 [SolveDNS 对比报告](http://www.solvedns.com/dns-comparison/) 及 DNSPerf 榜单）中，Route 53 通常处于中上游梯队；业内共识是 DNS 服务市场价格与可靠性/延迟并不严格正相关，对于深度使用 AWS 的团队，Route 53 与 ALB/CloudFront/ACM 的原生集成收益远高于微小的几毫秒解析差异。
- **锁定风险**：仅存放标准 A/AAAA/CNAME/MX/TXT 记录时，几乎无任何锁定（随时导出 Zone 文件即可迁移）；但深度使用 **Alias 记录**、**延迟/地理路由策略**、**Private Hosted Zone** 及 **ACM 自动 DNS 验证联动**后，迁移至外部 DNS 需重写对应流量策略与自动化脚本。

## 实战技巧与最佳实践

- **域名注册与托管区账号分离（安全架构核心模式）**：务必区分 Route 53 内部两个独立模块：**Domain Registration（域名注册商）** 与 **Hosted Zones（DNS 解析托管区）**。在 Route 53 注册或转入域名后，系统会分配 4 台权威 Name Server（例如 `ns-2.awsdns-00.com`），但您完全不必在同一个 AWS 账号管理解析记录。生产最佳实践是将极具战略安全价值的**域名注册集中存放在严格锁定的管理/堡垒账号（Management / Bastion Account）** 中（参考 [单账号架构风险分析](https://cloudonaut.io/your-single-aws-account-is-a-serious-risk/)），再通过委派 NS 记录把具体子域或业务域的 Hosted Zone 交由各业务生产账号的 CI/CD 自动化维护。
- **优先用 Alias 替代指向 AWS 资源的 CNAME**：除免收查询费和支持根域名外，通过 API 修改 Alias 目标时由权威节点即时生效，不受传统 CNAME 中间层额外解析跳转拖累。
- **善用 Latency-Based Routing 降低全球访问延迟**：在多个 AWS Region（如 `us-east-1`、`eu-west-1`、`ap-northeast-1`）同时部署业务栈时，使用 [延迟路由策略](https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/routing-policy-latency.html) 并挂载健康检查，可自动把全球用户引导至实测 RTT 最低且健康的区域。
- **变更核心记录前提前调低 TTL**：计划做跨区域或负载均衡器割接时，提前 24 小时把旧记录 TTL 从 3600 秒降至 60 秒，待全球递归解析器缓存刷新后再执行切换，可将回滚生效时间缩短到 1 分钟以内。
- **导出 Zone 文件需注意非标准 ALIAS 行**：由于 Alias 是 Route 53 的扩展语法，使用第三方工具或 CLI 导出标准 BIND [Zone File](https://en.wikipedia.org/wiki/Zone_file) 迁往其他 DNS 厂商时，必须把其中的非标准 `ALIAS` 行手工转换为标准 A/CNAME 或目标厂商的等效语法。

## 常见坑点、配额与计费限制

{{< callout warning "Private Hosted Zone 默认无法直接响应来自 VPN / Direct Connect 的查询" >}}
Route 53 **Private Hosted Zone** 仅响应源自其所关联 VPC 内部的 DNS 查询，本地数据中心通过 Site-to-Site VPN 或 Direct Connect 无法直接查询 VPC 的保留解析地址（`VPC_CIDR + 2`）。历史上需要自行在 VPC 内搭建 DNS Forwarder EC2 或借助 AWS Simple AD（参考官方 [Hybrid Cloud DNS 白皮书](https://d1.awsstatic.com/whitepapers/hybrid-cloud-dns-options-for-vpc.pdf)）；现代生产环境应直接启用托管的 **Route 53 Resolver Inbound/Outbound Endpoints** 实现高可用混合云双向 DNS 解析（每个 Resolver Endpoint ENI 收费约 \$0.125/小时，至少跨 2 AZ 部署，月固定约 \$182）。
{{< /callout >}}

- **子域名委派遗漏或悬空 DNS（Subdomain Takeover）风险**：当您删除了 S3 静态网站桶、CloudFront 分发或 Elastic Beanstalk 环境，却忘了清理 Route 53 中指向它们的 CNAME/Alias 记录时，攻击者可能抢注同名资源从而接管您的子域名。清理资源前务必同步删除对应 DNS 记录。
- **计费细项容易忽略的叠加项**：
  - **Hosted Zone 月费**：前 25 个 Hosted Zone 每个 \$0.50/月（超过 25 个后每个 \$0.10/月）；若每个微服务都拆建独立 Hosted Zone，测试账号残留数百个空 Zone 会持续扣费。
  - **查询费**：标准查询 \$0.40/百万次（前 10 亿次），延迟路由 \$0.60/百万次，地理位置/地理临近度路由 \$0.70/百万次；**指向 AWS 资源的 Alias 查询免费**。
  - **健康检查与 Traffic Flow**：对 AWS 端点的基础健康检查 \$0.50/个/月（非 AWS 端点 \$0.75/个/月，启用 HTTPS/字符串匹配/快速 10 秒探测需额外叠加）；**Route 53 Traffic Flow** 可视化策略记录每个按 \$50/月 计费（误开极易产生意外高额账单，普通需求直接用标准 Routing Policy API 即可）。

## 应用示例：典型场景与落地配置

### 适用业务场景

全球化业务在美东（`us-east-1`）与东京（`ap-northeast-1`）双活部署 ALB，通过 Route 53 为根域名 `api.example.com` 配置**基于延迟的路由（Latency-Based Routing）**，同时开启 `EvaluateTargetHealth=true`，当任一区域 ALB 无健康后端时自动将全球流量无缝摘除并切往另一健康区域。

### 最小可运行 AWS CLI 配置示例

准备变更集文件 `r53-latency-change.json`：

```json
{
  "Comment": "Configure multi-region Latency-Based Alias records with target health evaluation",
  "Changes": [
    {
      "Action": "UPSERT",
      "ResourceRecordSet": {
        "Name": "api.example.com.",
        "Type": "A",
        "SetIdentifier": "us-east-1-primary",
        "Region": "us-east-1",
        "AliasTarget": {
          "HostedZoneId": "Z35SXDOTRQ7X7K",
          "DNSName": "dualstack.prod-us-alb-123456789.us-east-1.elb.amazonaws.com.",
          "EvaluateTargetHealth": true
        }
      }
    },
    {
      "Action": "UPSERT",
      "ResourceRecordSet": {
        "Name": "api.example.com.",
        "Type": "A",
        "SetIdentifier": "ap-northeast-1-primary",
        "Region": "ap-northeast-1",
        "AliasTarget": {
          "HostedZoneId": "Z14GRHDCWA56QT",
          "DNSName": "dualstack.prod-ap-alb-987654321.ap-northeast-1.elb.amazonaws.com.",
          "EvaluateTargetHealth": true
        }
      }
    }
  ]
}
```

使用 AWS CLI 提交变更并等待全球权威节点同步（`INSYNC`）：

```bash
export HOSTED_ZONE_ID="Z0123456789ABCDEFGHIJ"

CHANGE_ID=$(aws route53 change-resource-record-sets \
  --hosted-zone-id "$HOSTED_ZONE_ID" \
  --change-batch file://r53-latency-change.json \
  --query "ChangeInfo.Id" --output text)

# 等待变更在全球所有 Route 53 边缘权威节点生效
aws route53 wait resource-record-sets-changed --id "$CHANGE_ID"
echo "Route 53 multi-region latency records are now INSYNC."
```
