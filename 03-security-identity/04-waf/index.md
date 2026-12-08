---
title: AWS WAF（Web 应用防火墙）
weight: 40
---

## 基础概念与核心机制

- **官方文档**：[WAF 主页](https://aws.amazon.com/waf/) · [开发者指南](https://docs.aws.amazon.com/waf/latest/developerguide/waf-chapter.html) · [FAQ](https://aws.amazon.com/waf/faqs/) · [定价说明](https://aws.amazon.com/waf/pricing/)

**AWS WAF（Web Application Firewall）** 是运行在 HTTP/HTTPS 七层入口处的托管 Web 应用防火墙，通过可编程规则集检查并放行、拦截或质询（CAPTCHA / Challenge）恶意 Web 请求。AWS WAF 原生支持检测 **[IPv4 与 IPv6](https://aws.amazon.com/about-aws/whats-new/2016/10/ipv6-support-for-cloudfront-waf-and-s3-transfer-acceleration/)** 双栈流量，核心强项是针对 SQL 注入（SQLi）、跨站脚本（XSS）、路径穿越、撞库爆破、恶意爬虫以及七层 CC 洪泛攻击的模式匹配与速率遏制。

### 从 WAF Classic 演进至 WAF v2

生产环境必须统一使用新一代 **AWS WAF v2（CLI / API 命名空间为 `wafv2`）**，不再使用已废弃的旧版 WAF Classic。WAF v2 以**Web ACL（Web Access Control List）** 为核心容器，按优先级顺序逐条评估规则：

- **原生集成的入口资源**：已从早期的 `CloudFront` 与 `ALB` 扩展至覆盖 **Amazon CloudFront**（全球 `CLOUDFRONT` 作用域）、**Application Load Balancer（ALB）**、**Amazon API Gateway（REST API）**、**AWS AppSync**、**Amazon Cognito User Pools**、**AWS App Runner**、**AWS Verified Access** 与 **AWS Amplify**（均为区域 `REGIONAL` 作用域）。
- **WCU（Web ACL Capacity Units）容量模型**：每条自定义规则或托管规则组按计算复杂度消耗一定数量的 WCU。单个 Web ACL 的默认容量上限已从早期的 1,500 提升至 **2,500 WCUs**（可通过 Service Quotas 申请提升；单个自定义 Rule Group 最高支持 5,000 WCUs，且容量值在创建后不可修改）。
- **核心规则类型**：
  - **AWS Managed Rules（官方托管规则组）**：涵盖开箱即用的基础规则（如 `AWSManagedRulesCommonRuleSet`、`AWSManagedRulesSQLiRuleSet`、`AWSManagedRulesKnownBadInputsRuleSet`、`AWSManagedRulesAmazonIpReputationList`），以及面向高级威胁的 **AWS WAF Bot Control**（分为 Common 通用级与 Targeted 深度指纹/浏览器挑战级）和 Fraud Control（账号接管与撞库防护）。
  - **Rate-Based Rules（速率限制规则）**：按滑动时间窗口（支持 60 秒、120 秒、300 秒或 600 秒）基于源 IP、自定义请求头、URI 或 JA3/JA4 TLS 指纹统计请求速率，超阈值自动触发拦截或 CAPTCHA 质询，是防御暴力登录与七层 CC 攻击的首选利器。
  - **自定义规则（Custom Rules）**：基于 IP 集合、地理位置（Geo Match）、正则表达式、HTTP 头、URI、Query String 与 JSON Body 字段灵活组合条件。

### AWS WAF 与 AWS Shield 的协同分层

- **AWS Shield Standard**：面向所有 AWS 客户**免费自动开启**，专注在网络与传输层（L3/L4）吸收常见的 SYN Flood、UDP 反射放大等基础 DDoS 攻击。
- **AWS Shield Advanced**：企业级付费防 DDoS 服务（组织级月费 **\$3,000/月**，需签约 1 年，另计流量费），提供 24/7 AWS Shield Response Team（SRT）应急响应、**DDoS 费用保护**（因遭遇确认的 DDoS 导致弹性扩容与流量暴增可获账单抵扣）、自动下发 L7 WAF 缓解规则，并且对受 Shield Advanced 保护的资源**免收标准 AWS WAF Web ACL、规则与基础请求检查费**。

## 选型替代与锁定风险

AWS WAF 属于中等锁定服务：规则 JSON 结构为 AWS 专有格式，但七层安全策略语义（OWASP 核心规则、IP 封禁、限流）在业界高度通用，只要用 Terraform / CloudFormation 维护规则代码且不将复杂业务鉴权硬编码进 WAF，迁移成本完全可控。

- **第三方边缘 WAF + CDN（Cloudflare、Fastly、Akamai、Imperva）**：如果业务经常面临超大流量七层 DDoS 或高对抗自动化爬虫，Cloudflare WAF 与 Fastly Next-Gen WAF（原 Signal Sciences）通常在海量请求性价比、边缘规则实时生效速度与 Bot 指纹对抗体验上具备显著优势。
- **自建开源 WAF（ModSecurity / Coraza）**：可作为插件运行在自建 Nginx、HAProxy 或 Envoy 代理层，彻底避免云厂商锁定与按请求量计费，但团队必须自行承担 OWASP CRS 规则误报调优、集群弹性扩容与抗大流量洪泛的沉重运维压力。

## 实战技巧与最佳实践

{{< callout tip "AWS WAF 生产防误杀与纵深加固技巧" >}}
1. **新规则必须先以 `Count` 模式灰度观察**：直接将 `AWSManagedRulesCommonRuleSet` 设为 `Block` 上线极易误杀正常业务（例如富文本编辑器提交 HTML 触发 `CrossSiteScripting_BODY`，或大 JSON / 文件上传触发 `SizeRestrictions_BODY`）。正确流程是先全局或单条开启 `Count` 模式跑 3 至 7 天，结合日志定位误报子规则，通过 `RuleActionOverrides` 或精细化 `ScopeDownStatement` 豁免特定合法路径后再切为 `Block`。
2. **开启完整请求日志并脱敏敏感 Header**：通过 CloudTrail 审计 WAF 规则自身 API 变更，同时开启 **[AWS WAF 全量请求日志](https://aws.amazon.com/about-aws/whats-new/2018/08/aws-waf-launches-new-comprehensive-logging-functionality/)** 投递至 S3、CloudWatch Logs 或 Amazon Data Firehose。务必配置 **Redacted Fields** 对 `Authorization` 和 `Cookie` 请求头脱敏，防止用户会话令牌明文泄露进日志仓库；为压降海量日志费用，应启用 **Logging Filter** 仅记录 `BLOCK` 与 `COUNT` 命中的异常请求。
3. **封堵回源绕过路径（防止直连 ALB 绕开 CloudFront + WAF）**：将 WAF 部署在 CloudFront 上时，若后端 ALB 仍对 `0.0.0.0/0` 开放，攻击者只需直接请求 ALB 域名或 IP 就能完全绕过 WAF。必须将 ALB 的 Security Group 入站收紧至 AWS 官方托管的 **CloudFront Prefix List**，同时在 CloudFront 回源配置自定义加密 Header（如 `X-Origin-Verify`），在 ALB 监听器规则中强制校验该 Header 后才转发业务流量。
4. **合理编排规则优先级**：把开销极低、命中率高的规则（IP 白名单/黑名单、Geo 封禁、Rate-Based 限流）放在低优先级数字（如 `0`、`10`、`20`）最先执行；把计算成本高的正则规则、核心托管规则组和收费的 Bot Control 放在后面，既能减少延迟也能省去无效的付费高级规则检查。
{{< /callout >}}

## 常见坑点、配额与计费限制

{{< callout warning "WAF v2 区域、请求体大小与 API Gateway 集成坑点" >}}
1. **区域可用性与 `us-east-1` 约束**：历史上截至 2019 年 5 月，AWS WAF 仅支持 CloudFront 与 12 个商业区域（美东弗吉尼亚/俄亥俄、美西俄勒冈/北加州、爱尔兰、法兰克福、伦敦、斯德哥尔摩、东京、悉尼、新加坡、首尔）；如今 WAF v2 已覆盖绝大多数 AWS 商业区域。但需牢记：**关联至 CloudFront 的全局 Web ACL（`--scope CLOUDFRONT`）依然必须在 `us-east-1` 创建和管理**。
2. **API Gateway HTTP API 不支持直接挂载 WAF**：AWS WAF 只能直接关联 API Gateway **REST API**，无法直接绑定到更轻量的 **HTTP API**。若需为 HTTP API 加装 WAF，必须在前方套一层 CloudFront 分发并在 CloudFront 上挂载 WAF。
3. **HTTP 请求体（Body）检查大小限制**：WAF 默认仅检查请求体的前 **16 KB** 内容（在 ALB、API Gateway 与 CloudFront 上最高可配置扩展至 64 KB，超 16 KB 部分会按额外请求单元计费）。遇到大 JSON 或文件上传接口时，必须显式配置 `OversizeHandling`（`CONTINUE`、`MATCH` 或 `NO_MATCH`），避免意外放行超长恶意载荷或误拦截大文件上传。
4. **WAF Classic 与 WAF v2 完全不兼容**：两代服务的 API、CLI 命令（`waf` vs `wafv2`）与 Web ACL 资源互不互通，新建项目一律使用 `wafv2`。
5. **攻击期间的账单放大风险**：AWS WAF 按检查的请求量计费，且全量日志写入 CloudWatch Logs / S3 也会随流量暴涨。若未配置 Shield Advanced 或日志过滤，遭遇持续数亿次请求的 L7 攻击（尤其叠加 Bot Control Targeted）时，单日 WAF 检查费与日志费可能远超业务服务器本身开销。
{{< /callout >}}

### 计费模型与关键配额

- **计费结构**（以 [AWS WAF Pricing](https://aws.amazon.com/waf/pricing/) 最新费率为准）：
  - **受保护资源与基础检查费**：AWS 现行精简计费模型涵盖受保护资源按小时计费（约 **\$0.01/小时**，合每关联资源约 **\$7.30/月**；传统维度为每 Web ACL **\$5/月** + 每规则 **\$1/月**）以及基础请求检查费 **\$0.60 / 100 万次请求**（包含自定义规则、速率限制规则、AWS 核心托管规则及 Bot Control Common 通用级防护）。
  - **高级防护附加费**：启用 **Bot Control Targeted**、Fraud Control 等高级防护规则时，被评估的请求需在基础费之上额外收取 **\$5.00 / 100 万次请求**。
- **常见默认配额**：每账号每区域默认最多 **100 个 Web ACL**；单个 Web ACL 默认上限 **2,500 WCUs**；速率限制规则（Rate-Based Rule）最小触发阈值已低至每评估窗口 **10 次请求**（早期曾为 100 次）。

## 应用示例：典型场景与落地配置

**适用场景**：为公网生产 ALB 配置一套高防护基线 `Web ACL`，同时具备以下三层防御能力，并开启脱敏且仅记录异常请求的精简日志：

1. **防暴力破解与 CC 限流**：对 `/api/login` 路径实施单 IP 每 5 分钟（300 秒）超过 100 次请求自动拦截（返回自定义 `429` 状态码）。
2. **防常见 Web 漏洞（安全灰度模式）**：挂载 `AWSManagedRulesCommonRuleSet`，并将容易误杀大表单的 `SizeRestrictions_BODY` 子规则覆写为 `Count` 观察。
3. **防 SQL 注入**：挂载 `AWSManagedRulesSQLiRuleSet` 直接阻断。

首先准备规则集文件 `waf-rules.json`：

```json
[
  {
    "Name": "RateLimitLoginEndpoint",
    "Priority": 10,
    "Action": {
      "Block": {
        "CustomResponse": { "ResponseCode": 429 }
      }
    },
    "Statement": {
      "RateBasedStatement": {
        "Limit": 100,
        "EvaluationWindowSec": 300,
        "AggregateKeyType": "IP",
        "ScopeDownStatement": {
          "ByteMatchStatement": {
            "SearchString": "/api/login",
            "FieldToMatch": { "UriPath": {} },
            "TextTransformations": [{ "Priority": 0, "Type": "LOWERCASE" }],
            "PositionalConstraint": "STARTS_WITH"
          }
        }
      }
    },
    "VisibilityConfig": {
      "SampledRequestsEnabled": true,
      "CloudWatchMetricsEnabled": true,
      "MetricName": "RateLimitLoginEndpoint"
    }
  },
  {
    "Name": "AWSManagedRulesCommon",
    "Priority": 20,
    "OverrideAction": { "None": {} },
    "Statement": {
      "ManagedRuleGroupStatement": {
        "VendorName": "AWS",
        "Name": "AWSManagedRulesCommonRuleSet",
        "RuleActionOverrides": [
          {
            "Name": "SizeRestrictions_BODY",
            "ActionToUse": { "Count": {} }
          }
        ]
      }
    },
    "VisibilityConfig": {
      "SampledRequestsEnabled": true,
      "CloudWatchMetricsEnabled": true,
      "MetricName": "AWSManagedRulesCommon"
    }
  },
  {
    "Name": "AWSManagedRulesSQLi",
    "Priority": 30,
    "OverrideAction": { "None": {} },
    "Statement": {
      "ManagedRuleGroupStatement": {
        "VendorName": "AWS",
        "Name": "AWSManagedRulesSQLiRuleSet"
      }
    },
    "VisibilityConfig": {
      "SampledRequestsEnabled": true,
      "CloudWatchMetricsEnabled": true,
      "MetricName": "AWSManagedRulesSQLi"
    }
  }
]
```

使用 AWS CLI（`wafv2`）创建 Web ACL、关联目标 ALB，并启用对 `Authorization` / `Cookie` 脱敏且仅记录非放行流量的过滤日志：

```bash
REGION="us-east-1"
ALB_ARN="arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/prod-web-alb/0123456789abcdef"
LOG_GROUP_ARN="arn:aws:logs:us-east-1:123456789012:log-group:aws-waf-logs-prod-web"

# 1. 创建 Regional 作用域 Web ACL（若绑定 CloudFront，需改为 --scope CLOUDFRONT 且固定在 us-east-1）
WEB_ACL_ARN=$(aws wafv2 create-web-acl \
  --region "$REGION" \
  --name "prod-web-acl" \
  --scope REGIONAL \
  --default-action '{"Allow":{}}' \
  --rules file://waf-rules.json \
  --visibility-config '{"SampledRequestsEnabled":true,"CloudWatchMetricsEnabled":true,"MetricName":"prodWebAcl"}' \
  --query 'Summary.ARN' --output text)

# 2. 将 Web ACL 关联至生产 ALB
aws wafv2 associate-web-acl \
  --region "$REGION" \
  --web-acl-arn "$WEB_ACL_ARN" \
  --resource-arn "$ALB_ARN"

# 3. 开启精简审计日志（脱敏 Authorization 与 Cookie，仅保留 BLOCK / COUNT 事件以控成本）
# 注意：CloudWatch 日志组名称必须以 aws-waf-logs- 开头
aws wafv2 put-logging-configuration \
  --region "$REGION" \
  --logging-configuration "{
    \"ResourceArn\": \"${WEB_ACL_ARN}\",
    \"LogDestinationConfigs\": [\"${LOG_GROUP_ARN}\"],
    \"RedactedFields\": [
      {\"SingleHeader\": {\"Name\": \"authorization\"}},
      {\"SingleHeader\": {\"Name\": \"cookie\"}}
    ],
    \"LoggingFilter\": {
      \"DefaultBehavior\": \"DROP\",
      \"Filters\": [
        {
          \"Behavior\": \"KEEP\",
          \"Requirement\": \"MEETS_ANY\",
          \"Conditions\": [
            {\"ActionCondition\": {\"Action\": \"BLOCK\"}},
            {\"ActionCondition\": {\"Action\": \"COUNT\"}}
          ]
        }
      ]
    }
  }"
```
