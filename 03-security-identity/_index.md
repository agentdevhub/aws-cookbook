---
title: 安全、身份与合规服务
weight: 30
part_id: part-foundation
---

## 本章导读：构建云上纵深安全基石

在 AWS 上搭建任何生产系统之前，身份边界、传输加密、静态密钥管理与入口流量防护都应当最先就位。本章聚焦构成 AWS 纵深防御（Defense in Depth）主干的四个核心安全服务：

- **AWS IAM（身份与访问管理）**：控制「谁（人、服务、工作负载）在什么条件下可以对哪些资源执行什么操作」，贯穿整个 AWS 控制平面与数据平面授权，并与 AWS Organizations、IAM Identity Center 和 CloudTrail 共同形成多账号安全治理底座。
- **AWS KMS（密钥管理服务）**：以托管硬件安全模块（HSM）为基础管理对称与非对称主密钥，通过信封加密（Envelope Encryption）为 S3、EBS、RDS、Secrets Manager 及自定义应用提供可审计的静态加密能力。
- **AWS Certificate Manager（ACM）**：负责公有与私有 SSL/TLS 证书的签发、DNS 自动化校验与生命周期续期，消除手工维护证书过期导致全站 HTTPS 中断的运维隐患。
- **AWS WAF（Web 应用防火墙）**：部署在 CloudFront、ALB、API Gateway 等七层入口处，基于托管规则、速率限制与 Bot 防护在恶意流量抵达业务计算层前完成过滤拦截。

下图展示了这四个服务在典型公网 Web 系统中的端到端协同路径：外部用户 HTTPS 请求首先在边缘节点或负载均衡层通过 `ACM` 托管证书完成 TLS 卸载，并由 `AWS WAF` Web ACL 过滤 SQL 注入、XSS、高频爬虫与异常 IP 流量；通过校验的请求进入 `CloudFront` / `ALB` 转发至后端计算节点；后端应用通过 `IAM Role` 与 `STS` 获取自动轮换的短期凭证，再调用 `AWS KMS` 完成业务敏感数据与 S3/数据库层的信封加解密，所有控制面与密钥调用行为同步写入 `CloudTrail` 留存审计。

{{< figure src="arch-security-defense.svg" caption="AWS 纵深安全防护体系：WAF、ACM、CloudFront/ALB、IAM Role 与 KMS 信封加密联动架构" >}}
