---
title: Amazon SES（简单邮件服务）
weight: 30
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/ses/) · [开发者指南](https://docs.aws.amazon.com/ses/latest/dg/Welcome.html) · [常见问题（FAQ）](https://aws.amazon.com/ses/faqs/) · [定价页面](https://aws.amazon.com/ses/pricing/)
- **服务定位**：Amazon SES（Simple Email Service）是 AWS 提供的云原生高送达率邮件收发服务。应用程序既可以通过标准 **SMTP 接口**无缝对接现有框架（如 Django、Spring Mail、Postfix、WordPress），也可以直接调用高吞吐 **SES v2 HTTPS API**（支持 `SendEmail`、`SendBulkEmail` 模板群发与 IAM Role 无密钥鉴权）。此外 SES 还支持入站邮件接收（直接落盘至 S3、触发 Lambda 或转发至 SNS）。
- **沙箱机制（Sandbox）与生产准入**：
  - 所有新创建的 AWS 账号在每个 Region 默认均处于 **SES Sandbox（沙箱模式）**，受到严格限制：仅允许向已手动验证的邮箱地址或域名发送邮件、24 小时上限 200 封、最大发送速率 1 封/秒。
  - 正式上线前必须在控制台提交 **Production Access（生产访问申请）**，明确说明邮件业务类型（事务通知/营销）、收件人来源（Opt-in 合规性）以及退信/投诉自动处理机制，审核通过后方可向任意互联网邮箱发信并逐步获得自动提升的每日发信配额与速率上限。
- **邮件身份认证三大基石（Easy DKIM / SPF / DMARC）与自定义 MAIL FROM**：
  - **Easy DKIM**：SES 自动生成 3 条 CNAME 记录托管至 Route 53（或外部 DNS），使用 2048 位密钥对每封外发邮件进行数字签名并自动轮换，防止发件人伪造。
  - **Custom MAIL FROM Domain（自定义退信域）**：默认情况下 SES 使用 `amazonses.com` 作为信封发件域（`Return-Path`），会导致 DMARC 的 SPF 对齐失败。配置子域名（如 `mail.example.com`）的 MX 与 SPF TXT 记录（`v=spf1 include:amazonses.com ~all`）后，可实现 **SPF 与 DKIM 双重 DMARC 对齐**，大幅降低进垃圾箱概率。
  - **DMARC 记录**：在主域名 DNS 配置 `_dmarc.example.com`（从 `p=none` 监控起步，逐步收紧至 `p=quarantine` 或 `p=reject`），并在 Gmail/Yahoo 等主流收件箱强合规要求下确保高送达率。
- **Configuration Sets（配置集）与 Virtual Deliverability Manager（VDM）**：
  - **Configuration Sets**：在发信时绑定配置集，可将每封邮件的生命周期事件（`Send`、`Delivery`、`Bounce`、`Complaint`、`Reject`、`Open`、`Click`、`Rendering Failure`）实时发布至 **Amazon SNS、CloudWatch、EventBridge 或 Amazon Data Firehose**，同时可强制要求 `TLS` 传输加密以及启用账号级 **Suppression List（自动抑制列表）** 拦截历史硬退信地址。
  - **Virtual Deliverability Manager（VDM）**：SES 内置的送达率观测与优化套件，提供各 ISP（Gmail、Outlook、Yahoo 等）维度的送达率、打开率、退信率仪表盘与自动化建议（Advisor），助力快速排查域名信誉下滑问题。
- **IP 池选型（Shared Pool vs Dedicated IPs）**：
  - **Shared IP Pool（共享 IP 池，默认免费）**：由 AWS 统一维护信誉，适合月发信量低于 10 万封或发信不规律的中小业务。
  - **Dedicated IPs（专用 IP）**：分为 **Standard Dedicated IP**（按每个 IP 约 \$24.95/月 计费，适合大流量且具备专职运维团队手动控制 IP 预热的业务）与 **Managed Dedicated IPs（托管专用 IP 池）**（由 AWS 自动按发信量弹性扩缩 IP 数量并自动执行 Warm-up 预热，仅按发信量加收少量处理费，大幅降低专用 IP 维护门槛）。

## 选型替代与锁定风险

- **主流第三方云邮件服务替代品**：
  - **[SendGrid](https://sendgrid.com/)**（Twilio 旗下）、**[Postmark](https://postmarkapp.com/)**（以极高事务邮件送达率与低延迟著称）、**[Mailgun](https://www.mailgun.com/)**、**[Resend](https://resend.com/)**（面向现代开发者的 React 模板体验与简洁 API）。
- **成本与功能权衡**：上述第三方服务通常提供更友好的可视化拖拽邮件编辑器、详尽的 Web 日志检索界面与更长的投递历史留存，但单价往往比 SES 高出 5 至 10 倍。对于月发信量达数十万乃至千万级的业务，**Amazon SES 的极致低成本（\$0.10 / 1,000 封）** 具有压倒性优势，只需自建或借助 VDM + Firehose/Athena 补齐日志查询面板即可。
- **锁定风险评估**：若应用层采用标准 **SMTP 协议**发信，更换邮件服务商仅需替换主机名、端口与账号密码，几乎零代码锁定；若采用 SES v2 SDK API，只需将发信调用封装在独立 `EmailSender` 接口内即可保持良好可移植性。

## 实战技巧与最佳实践

- **尽早落地退信（Bounce）与投诉（Complaint）自动闭环**：切勿等到生产流量放大后再补齐反馈处理！如果 SES 监测到过高的硬退信或垃圾邮件投诉，AWS 会将账号置入审查期甚至**直接暂停外发权限**（详见 [Bounce & Complaint Best Practices](https://docs.aws.amazon.com/ses/latest/dg/monitor-sending-activity-using-notifications.html)）。上线前务必通过 Configuration Set 将 `Bounce` 与 `Complaint` 事件投递至 **SNS -> Lambda / SQS**，自动将触发硬退信（`Permanent`）或投诉的收件人写入业务黑名单，同时开启 SES 账号级 **Account-level Suppression List** 作为第二道防线。
- **切勿混淆 SMTP 凭证与 AWS IAM API 密钥**：这是开发者接入 SES 时最高频的报错来源（详见 [SES Credentials](https://docs.aws.amazon.com/ses/latest/dg/using-credentials.html) 与 [SMTP Credentials](https://docs.aws.amazon.com/ses/latest/dg/smtp-credentials.html)）：
  - 调用 **SES v2 HTTPS API** 时，使用标准 IAM Role 临时凭证（ECS Task Role / Lambda Role / EC2 Instance Profile）或 IAM Access Key（推荐优先采用 API + IAM Role，彻底告别静态密钥）。
  - 使用 **SMTP 接口**发信时，必须使用通过 SES 控制台生成的专用 **SMTP Username / Password**（底层是通过特定 HMAC-SHA256 算法由 IAM Secret Key 派生而成，直接填 IAM Secret Key 会持续报 `535 Authentication Credentials Invalid`）。
- **事务邮件与营销邮件物理隔离**：务必将验证码/密码重置/订单通知等高优**事务邮件**与促销/周报等**营销邮件**拆分到不同的子域名（如 `notify.example.com` 与 `news.example.com`）、不同的 Configuration Set 甚至独立的专用 IP 池，防止一次营销活动触发投诉波及核心登录验证码的送达率。
- **使用 SES Simulator 邮箱安全做集成测试**：开发与压测阶段切勿向虚假随机邮箱发信（会直接污染账号真实退信率！），应使用 AWS 官方提供的免费模拟器地址（如 `success@simulator.amazonses.com`、`bounce@simulator.amazonses.com`、`complaint@simulator.amazonses.com`、`ooto@simulator.amazonses.com`）验证退信与投诉回调链路。

## 常见坑点、配额与计费限制

{{< callout caution "严守退信率 < 5% 与投诉率 < 0.1% 生死红线" >}}
Amazon SES 对发件人信誉实行极其严格的自动风控监控：
- **硬退信率（Bounce Rate）**：达到 **5%** 触发账号预警进入审查观察期；达到 **10%** 可能直接面临**暂停发送权限**。健康生产系统应长期控制在 **2% 以下**。
- **垃圾邮件投诉率（Complaint Rate）**：达到 **0.1%**（千分之一）即触发预警；达到 **0.5%** 面临暂停风控。健康生产系统应控制在 **0.05% 以下**。
此外，Gmail 与 Yahoo 等主流邮箱商也要求批量发件人保持投诉率低于 0.1%（严禁超过 0.3%）并提供一键退订头（`List-Unsubscribe`）。
{{< /callout >}}

- **私有子网无公网访问时的连接方案（历史中继 vs 现代 PrivateLink）**：
  - 早期版本中，SES SMTP 端点仅位于公网，处于无 NAT Gateway 私有子网中的应用无法直连，当时必须在公有子网自建一台 SMTP 中继服务器并将所有邮件[转发至 SES](https://docs.aws.amazon.com/ses/latest/dg/send-email-smtp-existing-server.html)（若通过代理出网，还必须确认代理支持 SMTP 协议而非仅支持 HTTP）。
  - **2025/2026 现代解法**：Amazon SES 现已正式支持 **AWS PrivateLink Interface VPC Endpoint**（`com.amazonaws.<region>.email-smtp` 与 SES API 端点，详见 [VPC Endpoints with Amazon SES](https://docs.aws.amazon.com/ses/latest/dg/send-email-set-up-vpc-endpoints.html)）。私有子网应用无需暴露公网、无需 NAT Gateway、也无需运维脆弱的自建 SMTP 中继节点，即可经 AWS 骨干私网加密直连 SES（按标准 PrivateLink 每 AZ 小时费与 GB 流量费计费）。
- **单封邮件大小与端口限制**：
  - 单封邮件（含 Base64 编码后的全部附件与头信息）最大 **40 MB**（部分旧 API 或 SMTP 默认限制为 10 MB，且多数收件箱服务商拒收超过 20–25 MB 的邮件，大附件应改用 S3 下载链接）。
  - EC2 默认封禁 **25 端口**出站防止垃圾邮件滥用，接入 SES SMTP 务必使用加密端口 **`587`（STARTTLS）**或**`465`（TLS Wrapper）**（或备选端口 `2587`/`2465`）。
- **计费参考**：标准发信约 **\$0.10 / 1,000 封**，附件出站数据约 **\$0.12 / GB**；若从托管在 EC2 或 Elastic Beanstalk 的应用发送（且符合免费套餐条件），新账户在首年包含每月免费发信额度；VDM 与托管专用 IP 按套餐/发信量额外计费。

## 应用示例：典型场景与落地配置

**适用业务场景**：电商平台为订单系统启用生产级事务邮件投递，完成域名 **Easy DKIM + Custom MAIL FROM** 配置，创建带 **SNS 退信/投诉事件追踪** 与自动抑制列表的 Configuration Set，并通过 **Python 3.12 `boto3` SES v2 API**（免静态 SMTP 密码，直接复用 IAM Role）发送订单确认邮件。

### 创建开启 Easy DKIM、Custom MAIL FROM 与退信追踪的 SES 配置

```bash
# 1. 验证发件域并启用 2048 位 Easy DKIM（返回 3 条需配置到 DNS 的 CNAME 令牌）
aws sesv2 create-email-identity \
  --email-identity example.com \
  --dkim-signing-attributes NextSigningKeyLength=RSA_2048_BIT

# 2. 绑定自定义 MAIL FROM 域（提升 DMARC/SPF 对齐率）
aws sesv2 put-email-identity-mail-from-attributes \
  --email-identity example.com \
  --mail-from-domain mail.example.com \
  --behavior-on-mx-failure USE_DEFAULT_VALUE

# 3. 创建 Configuration Set 并启用账号级硬退信/投诉自动抑制
aws sesv2 create-configuration-set \
  --configuration-set-name prod-transactional-set \
  --delivery-options TlsPolicy=REQUIRE \
  --reputation-options ReputationMetricsEnabled=true \
  --suppression-options SuppressedReasons=BOUNCE,COMPLAINT

# 4. 将 BOUNCE / COMPLAINT / DELIVERY 事件实时推送至 SNS Topic 供 Lambda 闭环处理
aws sesv2 create-configuration-set-event-destination \
  --configuration-set-name prod-transactional-set \
  --event-destination-name sns-bounce-complaint-alerts \
  --event-destination '{
    "Enabled": true,
    "MatchingEventTypes": ["BOUNCE", "COMPLAINT", "REJECT", "DELIVERY"],
    "SnsDestination": {
      "TopicArn": "arn:aws:sns:us-east-1:123456789012:ses-reputation-events"
    }
  }'
```

### 使用 Python 3.12 `boto3` SES v2 API 发送事务邮件（`send_receipt.py`）

```python
import boto3
from botocore.exceptions import ClientError

# 直接使用 ECS Task Role / Lambda Role 鉴权，无需维护静态 SMTP 凭证
sesv2 = boto3.client("sesv2", region_name="us-east-1")


def send_order_receipt(to_email: str, order_id: str, total_usd: str) -> str:
    """绑定 Configuration Set 发送带纯文本与 HTML 双版本的事务邮件。"""
    try:
        response = sesv2.send_email(
            FromEmailAddress="Order Support <no-reply@example.com>",
            Destination={"ToAddresses": [to_email]},
            ConfigurationSetName="prod-transactional-set",
            Content={
                "Simple": {
                    "Subject": {"Data": f"订单确认 #{order_id}", "Charset": "UTF-8"},
                    "Body": {
                        "Text": {
                            "Data": f"您的订单 {order_id} 已支付成功，实付金额：{total_usd}。",
                            "Charset": "UTF-8",
                        },
                        "Html": {
                            "Data": (
                                f"<p>您好，您的订单 <strong>{order_id}</strong> 已支付成功，"
                                f"实付金额：<strong>{total_usd}</strong>。</p>"
                            ),
                            "Charset": "UTF-8",
                        },
                    },
                }
            },
            EmailTags=[{"Name": "category", "Value": "order_receipt"}],
        )
        return response["MessageId"]
    except ClientError as err:
        print(f"SES send_email failed: {err.response['Error']['Message']}")
        raise
```
