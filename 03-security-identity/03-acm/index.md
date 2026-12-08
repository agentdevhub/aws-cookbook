---
title: AWS Certificate Manager（ACM 证书管理）
weight: 30
---

## 基础概念与核心机制

- **官方文档**：[ACM 主页](https://aws.amazon.com/certificate-manager/) · [用户指南](https://docs.aws.amazon.com/acm/latest/userguide/acm-overview.html) · [FAQ](https://aws.amazon.com/certificate-manager/faqs/) · [定价说明](https://aws.amazon.com/certificate-manager/pricing/)

**AWS Certificate Manager（ACM）** 用于在 AWS 服务中集中签发、导入与自动化续期 SSL/TLS 证书，消除手工采购、上传和忘续证书引发 HTTPS 全站中断的运维风险。

### 证书类型与域所有权验证

ACM 支持三种主要使用模式：

- **公有 DV 托管证书（Public Certificates）**：由 Amazon Trust Services 签发免费域名验证型（Domain Validated，DV）公网证书，直接绑定至 `ALB` / `NLB`、`CloudFront`、`API Gateway`、`Elastic Beanstalk`、`App Runner`、`Amplify` 等托管服务。按最新 CA/Browser Forum 缩短证书生命周期的规范，ACM 公有证书当前标准有效期已调整为 **198 天**（到期前 45 天自动续期）。此外，ACM 现已支持签发**可导出公有证书（Exportable Public Certificates）**，允许下载私钥用于 EC2、容器、本地机房或多云节点（更新定价后同样免收额外证书费，仅每月前 10,000 次 `export-certificate` API 调用免费）。
- **导入第三方证书（Imported Certificates）**：支持将从外部 CA 购买的 OV / EV 或自有证书导入 ACM 统一挂载到 ALB 或 CloudFront，但 ACM **不会**自动续期导入证书。
- **私有证书颁发机构（[AWS Private CA](https://aws.amazon.com/private-ca/)）**：面向企业内部 PKI、微服务双向认证（mTLS）以及非公网域名的全托管私有 CA 服务（注意：Private CA 为独立付费服务，与免费公有 ACM 证书计费完全不同）。

申请公有证书时，[域名验证（Validation）](https://docs.aws.amazon.com/acm/latest/userguide/gs-acm-validate.html) 有两种机制：

1. **[DNS 验证（强烈推荐）](https://docs.aws.amazon.com/acm/latest/userguide/gs-acm-validate-dns.html)**：ACM 为每个域名生成一条唯一的 CNAME 记录。若域名托管在 `Route 53` 且具备写权限，可在控制台一键写入或由 Terraform / CLI 自动创建；托管在第三方 DNS 时手工添加该 CNAME 即可。只要这条 CNAME 记录长期保留，ACM 就能实现**全程零人工干预的永久自动续期**，且同一 CNAME 令牌可复用于同一主域名在跨 Region 的证书签发。
2. **邮件验证（Email Validation）**：ACM 会向该域名 WHOIS 中的 3 个联系邮箱以及 5 个常见管理邮箱（`admin@`、`administrator@`、`hostmaster@`、`postmaster@`、`webmaster@`）发送确认邮件，证书中包含的每一个域名都必须逐一点击确认链接。

关于 [自动续期（Automatic Renewal）](https://docs.aws.amazon.com/acm/latest/userguide/how-domain-validation-works.html) 流程：对于 DNS 验证证书，只要 CNAME 持续可解析即可无缝续期；对于早期通过邮件验证且关联在 AWS 服务上的证书，ACM 会优先通过 HTTPS 访问目标域名检查其是否正在使用待续期证书，其次校验历史 DNS 验证记录，若均失败才回退至人工邮件确认。

## 选型替代与锁定风险

- **证书导出与锁定边界**：传统默认签发的 ACM 托管公有证书私钥严禁导出，只能绑定到支持 ACM 集成的 AWS 托管服务上，无法直接给裸 EC2 上的 Nginx 或其他云厂商使用（如果需要在 EC2 上使用托管证书，历史上需配合 **AWS Nitro Enclaves for ACM**，或改用最新的 **ACM 可导出公有证书**）。导入型外部证书则不受此限制，可同时在 AWS 与外部系统使用。
- **主要替代方案**：
  - **Let's Encrypt / ACME 生态**：通过 `certbot`、`Caddy` 或 Kubernetes 上的 `cert-manager` 免费签发并自动续期 DV 证书，适合自建 Nginx/Envoy、裸 EC2 与跨云 Kubernetes Ingress。
  - **商业 CA（DigiCert、Sectigo、GlobalSign 等）**：当合规或企业客户强制要求组织验证（OV）或扩展验证（EV）证书时，需向商业 CA 采购后再导入 ACM。
  - **Cloudflare Universal / Origin SSL**：若入口 CDN 采用 Cloudflare 而非 CloudFront，可直接利用 Cloudflare 边缘免费证书并搭配 Origin CA 保护回源链路。

## 实战技巧与最佳实践

{{< callout tip "ACM 生产配置关键技巧" >}}
1. **无条件优先使用 DNS 验证**：不仅实现完全无人值守自动续期，还能完美解决「测试子域名根本没有配置邮件服务器（MX 记录）」的验证难题，同时也避开了邮件验证被垃圾邮件网关拦截的风险（若不得不使用邮件验证，务必第一时间检查垃圾箱）。
2. **正确理解通配符（Wildcard）证书匹配范围**：申请通配符证书 `*.bar.example.com` **只**对单级子域名（如 `foo.bar.example.com`）生效，**不会**匹配裸父域名 `bar.example.com`，也**不会**匹配多级子域名 `www.bar.foo.example.com`。生产中申请根域名证书时，务必在同一次请求中同时包含 `example.com` 与 `*.example.com`。
3. **为导入证书配置过期告警**：ACM 不会自动续期你手动导入的第三方证书。务必订阅 **EventBridge** 中的 `ACM Certificate Approaching Expiration` 事件（默认提前 45 天触发，可自定义天数），将告警路由至 SNS / Slack / PagerDuty。
4. **明确支持的集成服务范围**：ACM 托管证书原生支持 ELB（ALB / NLB / CLB）、CloudFront、API Gateway、Elastic Beanstalk、App Runner 与 Amplify；若直接部署在 EC2 内部 Web 服务器上，需选用可导出公有证书、Nitro Enclaves 或 Let's Encrypt。
{{< /callout >}}

## 常见坑点、配额与计费限制

{{< callout warning "ACM 区域隔离与不可变配额坑点" >}}
1. **CloudFront 证书必须创建在 `us-east-1`**：凡是绑定到 Amazon CloudFront 分发（Distribution）的证书，无论是 ACM 签发还是外部导入，**必须位于 `us-east-1`（美国东部，弗吉尼亚北部）区域**，放在其他 Region 的证书在 CloudFront 控制台不可见。
2. **ELB / API Gateway 证书严格区域隔离且不可跨区复制**：绑定给 ALB 或 NLB 的证书必须签发在负载均衡器所在的同一 Region。ACM 证书不支持跨 Region 复制或迁移；如果同一域名在多个 Region 部署了 ALB，必须在每个 Region 分别申请独立证书（借助 DNS 验证时，相同域名的 CNAME 记录可跨区复用）。
3. **AWS IoT Core 使用独立证书体系**：物联网设备双向认证不走 ACM 公有证书，而是使用 [AWS IoT 自有的设备 X.509 证书管理机制](https://docs.aws.amazon.com/iot/latest/developerguide/create-device-certificate.html)。
4. **已签发证书无法增删域名（不可变 SAN 列表）**：一旦证书签发完成，无法向现有证书追加或移除任何域名（SAN）。变更域名列表必须重新申请一张包含完整新列表的新证书，完成全部域名验证后，再在 ALB / CloudFront 上平滑切换新证书并删除旧证书。
5. **每张证书默认上限 10 个域名**：单张 ACM 证书默认最多包含 10 个域名（SAN），可通过 AWS Support 申请提升至最多 100 个。若采用邮件验证，每增加一个不同域名就必须手动点击一封确认邮件（例如 42 个域名需点击 42 个链接）。向 AWS Support 申请提升该配额时，为避免客服来回二次确认浪费时间，可在工单正文直接附上声明：
   > `"I acknowledge at the moment, there is no method to add or remove a name from a certificate. Instead, you must request a new certificate with the revised namelist and you must then re-approve all of the names in the certificate, even if they'd been previously approved."`
{{< /callout >}}

### 配额与计费说明

- **公有证书免费**：通过 ACM 申请并绑定至 AWS 集成服务的公有 DV 证书以及现代可导出公有证书本身均**免费**；单账号每区域默认配额为 **2,500 张活跃证书**（软配额，可通过 Service Quotas 申请提高）。企业如需跨组织多账号集中证书治理，可选购付费治理档位（如 Essentials / Pro）。
- **切勿误开 AWS Private CA**：**AWS Private CA** 并非免费服务。每个通用型私有 CA 收费高达 **\$400/月**（短生命周期证书模式为 **\$50/月**），另加按签发证书数量收取的阶梯费用。在测试账号中实验私有证书时务必确认费用并在测试结束后及时删除 CA。

## 应用示例：典型场景与落地配置

**适用场景**：为生产 Web 服务 `app.example.com` 及其全部一级子域 `*.app.example.com` 申请免费 ACM 公有证书，通过 Route 53 自动完成 DNS 验证，并将其绑定到 `us-east-1` 的 ALB HTTPS 443 监听器（若用于 CloudFront，只需保持 `--region us-east-1` 并在 CloudFront 分发配置中引用同一 `CERT_ARN`）。

```bash
REGION="us-east-1"
HOSTED_ZONE_ID="Z0123456789ABCDEFGHIJ"

# 1. 申请同时覆盖根子域与通配符子域的 DNS 验证公有证书
CERT_ARN=$(aws acm request-certificate \
  --region "$REGION" \
  --domain-name "app.example.com" \
  --subject-alternative-names "*.app.example.com" \
  --validation-method DNS \
  --query 'CertificateArn' --output text)

echo "Requested Certificate ARN: $CERT_ARN"

# 2. 等待 ACM 生成 DNS 验证所需的 CNAME 键值对
sleep 5
read -r CNAME_NAME CNAME_VALUE < <(aws acm describe-certificate \
  --region "$REGION" \
  --certificate-arn "$CERT_ARN" \
  --query 'Certificate.DomainValidationOptions[0].ResourceRecord.[Name,Value]' \
  --output text)

# 3. 将验证 CNAME 自动写入 Route 53（使用 UPSERT 实现幂等）
aws route53 change-resource-record-sets \
  --hosted-zone-id "$HOSTED_ZONE_ID" \
  --change-batch "{
    \"Changes\": [{
      \"Action\": \"UPSERT\",
      \"ResourceRecordSet\": {
        \"Name\": \"${CNAME_NAME}\",
        \"Type\": \"CNAME\",
        \"TTL\": 300,
        \"ResourceRecords\": [{\"Value\": \"${CNAME_VALUE}\"}]
      }
    }]
  }"

# 4. 阻塞等待证书完成 DNS 校验并进入 ISSUED 状态
aws acm wait certificate-validated \
  --region "$REGION" \
  --certificate-arn "$CERT_ARN"

# 5. 将已签发证书绑定到 ALB 的 HTTPS 443 监听器（强制 TLS 1.3 现代加密套件）
aws elbv2 create-listener \
  --region "$REGION" \
  --load-balancer-arn "arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/prod-web-alb/0123456789abcdef" \
  --protocol HTTPS \
  --port 443 \
  --ssl-policy "ELBSecurityPolicy-TLS13-1-2-2021-06" \
  --certificates "CertificateArn=${CERT_ARN}" \
  --default-actions "Type=forward,TargetGroupArn=arn:aws:elasticloadbalancing:us-east-1:123456789012:targetgroup/prod-web-tg/0123456789abcdef"
```
