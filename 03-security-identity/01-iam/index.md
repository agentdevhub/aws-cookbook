---
title: Security 与 IAM（身份与访问控制）
weight: 10
---

## 基础概念与核心机制

- **官方文档**：[IAM 主页](https://aws.amazon.com/iam/) · [用户指南](https://docs.aws.amazon.com/IAM/latest/UserGuide/introduction.html) · [FAQ](https://aws.amazon.com/iam/faqs/) · [AWS Security Blog](https://aws.amazon.com/blogs/security/)

**AWS Identity and Access Management（IAM）** 是控制所有 AWS 账号身份认证与资源授权的核心服务。由于创建账号后第一时间就要配置人员和程序访问权限，任何 AWS 管理员都必须在上线业务前扎实掌握 IAM。

### 核心身份实体与认证凭证

[IAM 身份（Identities）](https://docs.aws.amazon.com/IAM/latest/UserGuide/id.html) 分为三类基本对象，其 [权限（Permissions）](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_permissions.html) 均由 JSON 格式的 [策略（Policies）](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies.html) 定义（可使用 AWS 预置托管策略或自定义策略）：

- **IAM User（用户）**：代表单个需要长期凭证的人员或外部系统（现代多账号实践已推荐人类用户统一迁移至 `IAM Identity Center`）。
- **IAM Group（用户组）**：IAM User 的逻辑集合，用于按职能批量分配权限；注意 Group 不能嵌套，也不能作为资源策略的 `Principal`。
- **IAM Role（角色）**：不绑定固定密码或长期密钥的临时身份，通过 **AWS STS（Security Token Service）** 按需签发短期凭证，供 EC2、Lambda、ECS/EKS、跨账号访问以及联邦登录用户扮演（Assume）。

IAM 支持的认证凭证类型包括：

- **控制台密码（[Passwords](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_passwords.html)）**：供人类用户登录 AWS 管理控制台。
- **访问密钥（[Access Keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_access-keys.html)）**：供 CLI、SDK 与程序调用 API，由 `AccessKeyId`（大写字母数字串）和 `SecretAccessKey`（40 位混合大小写类 Base64 字符串）组成。
  - 区分凭证生命周期的实用技巧：以 `AKIA` 开头的为长期 IAM User 密钥；以 `ASIA` 开头的为 STS 签发的临时会话密钥，调用 API 时必须同时携带 `SessionToken`。完整前缀含义见 [IAM Unique Identifiers 前缀文档](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_identifiers.html#identifiers-prefixes)。
- **多因素认证（[MFA](https://aws.amazon.com/iam/details/mfa/)）**：在密码之外叠加第二重验证（手机 TOTP 验证器、FIDO2 安全密钥或 Passkey）。2024 至 2025 年间，AWS 已分阶段对 Organizations 管理账号（2024 年 5 月）、独立账号（2024 年 6 月）以及全部成员账号（2025 年 6 月）强制启用 **Root User MFA**，且单个 Root/IAM 用户最多可绑定 8 个 MFA 设备。

### 策略评估逻辑与治理体系

IAM JSON 策略语法繁琐且容错率低，建议先参考 [IAM Policies in a Nutshell](https://start.jcolemorrison.com/aws-iam-policies-in-a-nutshell/) 建立概念模型，并在编写时以经过验证的模板或 AWS [托管策略（Managed Policies）](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_managed-vs-inline.html) 为基础。

对于单个账号内的授权决策，IAM 严格遵循 [策略评估逻辑（Policy Evaluation Logic）](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html)：

1. **显式拒绝（Explicit Deny）最高优先**：只要生效链路中的任意一条策略（含 SCP、权限边界、资源策略、身份策略或会话策略）命中 `Deny`，请求立即被拒绝。
2. **显式允许（Explicit Allow）必须存在**：只有同时通过 `Organizations SCP`（若启用）、`Permissions Boundary`（若设置）、`Session Policy`（若存在）以及身份/资源策略的显式 `Allow` 交集，访问才会被放行。
3. **默认隐式拒绝（Implicit Deny）**：未匹配任何 `Allow` 规则的请求一律默认拒绝。

配合现代企业多账号治理，IAM 还衍生出四项关键配套能力：

- **AWS IAM Identity Center（原 AWS SSO）**：面向人类用户的统一登录入口，无缝对接 Okta、Microsoft Entra ID、Google Workspace 或 Active Directory，按权限集（Permission Sets）自动向各成员账号分发短期 STS 凭证。
- **AWS Organizations 与 SCP（Service Control Policies）**：在组织（OU）或成员账号层级设定权限「天花板」（护栏），例如全局禁止关闭 CloudTrail、禁止在未批准区域创建资源；2024 年 11 月起还支持集中式 Root 权限管理（可直接移除成员账号的 Root 凭证）。
- **AWS IAM Access Analyzer**：持续检测意外对外公开的资源（S3、KMS、IAM Role 等）、识别长期未使用的权限，并能基于 CloudTrail 真实调用记录自动生成最小权限策略草稿。
- **工作负载短期身份（EC2 Instance Profile、IRSA 与 EKS Pod Identity）**：容器与计算节点无需硬编码静态密钥；在 EKS 上，除传统基于 OIDC 的 **IRSA（IAM Roles for Service Accounts）** 外，AWS 推出了更简洁的 **EKS Pod Identity**，无需手工配置 OIDC Provider 与复杂 Trust Policy 即可将 Kubernetes ServiceAccount 直接映射至 IAM Role。

编写自定义策略时，可借助官方 [IAM Policy Simulator](https://policysim.aws.amazon.com/home/index.jsp) 做回归验证，并配合开源检索工具 [Complete AWS IAM Reference](https://iam.cloudonaut.io/) 快速核查各服务的 Action、Resource 与 Condition Key。

## 选型替代与锁定风险

IAM 本身属于 AWS 控制平面基础设施（免费使用），几乎所有 AWS 资源调用都强依赖 IAM 策略模型，因此在账号权限编排层面天然存在云平台语义绑定：

- **身份源解耦（降低锁定的关键）**：切勿把企业员工的唯一主账号目录直接建在 AWS IAM User 中。应当使用独立于云厂商的外部身份提供商（IdP，如 Okta、Microsoft Entra ID、JumpCloud、Keycloak 或企业自建 Active Directory），通过 SAML 2.0 / OIDC 与 **IAM Identity Center** 联合登录（单账号旧方案也支持直接配置 [ADFS SAML 2.0 联合登录](https://aws.amazon.com/blogs/security/enabling-federation-to-aws-using-windows-active-directory-adfs-and-saml-2-0/)）。员工入离职与多云权限回收均在单一 IdP 中完成。
- **策略即代码与跨云治理**：使用 Terraform / OpenTofu 或 CloudFormation 管理 IAM Role 与 Policy，并结合 OPA（Open Policy Agent）或 Checkov 在 CI 阶段做策略合规门禁，避免在控制台散落难以迁移的 Inline Policy。
- **与外部 Secrets / 凭证代理配合**：对于混合云或跨云服务访问 AWS 资源，可通过 **IAM Roles Anywhere**（基于 X.509 证书换取 STS 临时凭证）或 HashiCorp Vault AWS Secrets Engine 动态签发短期凭证，避免在本地机房或他云服务器上长期存放 `AKIA` 静态密钥。

## 实战技巧与最佳实践

在项目启动初期通读官方 [IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html) 往往能规避 80% 的云上安全事故。以下是一线工程团队总结的核心准则：

{{< callout tip "身份与权限治理核心实战清单" >}}
1. **指定专职 IAM Owner 与复核机制**：随着业务膨胀，IAM 策略会迅速变得复杂。务必正式指定一名主负责人（加一名备份人员）统筹 IAM 策略变更，所有管理员的策略修改均须经由代码评审与该负责人复核，防止误授 `*:*` 或过度放宽信任策略。
2. **严格贯彻最小权限原则（Principle of Least Privilege）**：无论是人员还是微服务，只授予完成职责所需的最小 Action、Resource 与 Condition 集合；定期用 IAM Access Analyzer 回收未使用的角色与权限。
3. **从第一天就为每人分配独立身份**：绝不为图省事多人共用一套凭证。现代团队首选 `IAM Identity Center` 统一登录；若单账号使用 IAM User，也必须每人独立建号并按职责归入 IAM Group，以便在人员离职或密钥泄露时精准秒级吊销。
4. **第一时间全面强制 MFA**：尽早为全部人类账号启用 MFA（人员规模扩大后补推阻力极大）。历史上 IAM 无法单靠按钮全局强制，必须通过管理制度与强制要求 `aws:MultiFactorAuthPresent` 的 IAM 拒绝策略落地，或直接在 IAM Identity Center / 外部 IdP 层全局强制 FIDO2/TOTP。
5. **封存 Root User**：除首次创建账号及极少数必须由 Root 执行的账单/关闭账号操作外，**严禁在日常运维或应用中使用 [Root User](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_root-user.html)**。切勿为 Root User 创建 Access Key，应绑定物理硬件 MFA 密钥并离线封存（在 Organizations 体系下建议启用集中式 Root 管理，直接移除成员账号 Root 凭证）。
6. **立刻开启全区域 CloudTrail**：建号第一件事就是 [开启多区域 CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-create-a-trail-using-the-console-first-time.html) 并将日志投递到独立受保护的 S3 桶，再接入集中日志检索系统以便事后取证。
7. **工作负载全部采用 IAM Role + 短期凭证**：为 EC2 配置 [IAM Role for EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html)（经由 IMDSv2 自动获取与轮换凭证），为 EKS 配置 Pod Identity / IRSA，为 GitHub Actions / GitLab CI 配置 OIDC Federation，彻底消灭静态 `AKIA` 密钥。同时按环境（`dev`、`staging`、`prod`）严格隔离 Role，杜绝测试环境实例连接生产数据库。
{{< /callout >}}

### 多账号隔离策略

不要把开发、测试、生产与审计日志塞进同一个 AWS 账号。设计多账号架构时需综合评估以下维度：

- **隔离边界与爆炸半径**：安全故障隔离、权限粒度清晰度、合规审计域（如 PCI/HIPAA 独立账号）。
- **API 限流与资源配额隔离**：AWS 在**账号维度**实施 [API 请求速率限流（Throttling）](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/query-api-troubleshooting.html#api-request-rate) 与软配额上限；将高频调用 AWS API 的独立业务拆分至独立账号，可避免单个批处理脚本把线上核心业务的 API 额度打满。
- **管理开销权衡**：人员规模、工作负载数量与基础设施复杂度较低时，可从 3 至 4 个基础账号起步（Management、Log Archive、Staging、Production），借助 **AWS Control Tower** 或 **AWS Organizations** 降低多账号治理成本。

### 配套安全审计服务与工具

- **AWS 原生安全评估**：使用 [Amazon Inspector](https://aws.amazon.com/inspector/) 持续扫描 EC2、ECR 镜像与 Lambda 漏洞；使用 [AWS Trusted Advisor](https://aws.amazon.com/premiumsupport/trustedadvisor/) 检查 IAM 密钥轮换、MFA 与开放安全组；在安全基线层面配合 **AWS Security Hub**、**KMS** 与 **AWS WAF** 形成闭环。
- **开源云安全姿态审计（CSPM）**：历史上社区常用 Netflix 的 [Security Monkey](https://github.com/Netflix/security_monkey)（现已归档）和 NCC Group 的 [Scout2](https://github.com/nccgroup/Scout2)（已演进为活跃维护的 **ScoutSuite**）；现代开源主力还包括 **Prowler**。即便没有复杂平台，也可用极简 Boto3 脚本（例如经典的 [SecConfig.py](https://gist.github.com/jlevy/cce1b44fc24f94599d0a4b3e613cc15d) 思路）定期导出 IAM 与安全组快照纳入 Git 变更监控。

## 常见坑点、配额与计费限制

{{< callout caution "IAM 生产环境高危陷阱" >}}
1. **严禁共享凭证，更严禁将密钥提交到 Git 仓库**：GitHub 公开仓库（乃至误设为公开的私有库）存在全天候自动扫描机器，一旦包含 `AKIA...` 密钥，往往在数秒内就会被盗刷挖矿并引发巨额账单。团队必须在本地与 CI 强制启用 [git-secrets](https://github.com/awslabs/git-secrets)、`gitleaks` 或 GitHub Secret Scanning，并从源头消灭长期静态密钥。
2. **实例元数据服务（IMDS）与 STS 限流**：[EC2 实例元数据服务](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-metadata.html) 与账号级 STS API 均存在速率限制。如果单机上的多个进程或高频短命脚本每次调用都直接请求元数据接口而不缓存凭证，极易触发限流失败。标准 AWS SDK 会自动在内存中缓存临时凭证并在到期前提前刷新；自定义脚本可短时缓存（如 2 分钟），但切勿缓存过久导致 [临时凭证过期](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html#instance-metadata-security-credentials)（其他 [动态元数据](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-instance-metadata.html#dynamic-data-categories) 同样不可长期缓存）。
3. **IAM 控制平面全局传播延迟**：IAM 是全球级服务（控制面主节点位于 `us-east-1`），创建 Role、修改策略等写操作需要数秒乃至十余秒才能最终一致地同步至全球各区域，自动化脚本创建 Role 后立即执行 `AssumeRole` 必须做好重试退避。
4. **切勿将 IAM 控制面 API 放在核心运行路径上**：IAM API 的历史可用性低于本地实例元数据接口。如果把实时调用 IAM API（例如在每次 SSH 登录或每个业务请求中实时查询用户所属 IAM Group）嵌入关键路径，且缺少本地缓存或应急后门，一旦 IAM 控制面出现抖动，就会导致运维人员或业务彻底被锁在系统之外。
{{< /callout >}}

### 配额与计费说明

- **计费模型**：IAM、IAM Identity Center 与 STS 本身均**免费**；但 **IAM Access Analyzer** 的基础外部访问检查免费，而**未使用访问分析（Unused Access）** 与自定义策略校验按监控资源数或 API 调用次数收费。
- **常见默认配额**（完整列表见 [IAM and STS Quotas](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_iam-quotas.html)）：
  - 每账号默认最多 **5,000 个 IAM User**、**1,000 个 IAM Role**（可申请提升至 5,000）、**300 个 IAM Group**。
  - 每个 IAM User / Role / Group 默认最多挂载 **10 个托管策略**（可申请提升至 20）。
  - 策略文本大小上限（不含空白符）：托管策略 **6,144 字符**；User 内联策略合计 **2,048 字符**；Role 内联策略合计 **10,240 字符**。

## 应用示例：典型场景与落地配置

**适用场景**：为运行在 EC2（或 EKS Pod）上的订单导出微服务分配最小权限 `IAM Role`，仅允许其读写指定 S3 桶前缀并使用特定 KMS 密钥加解密；同时在 AWS Organizations 层面下发一条 SCP 护栏，全局禁止关闭 CloudTrail 审计日志，避免高权限凭证失陷后被抹除入侵痕迹。

### 微服务最小权限策略与 Role 创建（AWS CLI）

首先准备信任策略 `ec2-trust-policy.json` 与最小权限策略 `order-export-policy.json`：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "ec2.amazonaws.com" },
      "Action": "sts:AssumeRole"
    }
  ]
}
```

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "ScopedS3PrefixAccess",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:PutObject"],
      "Resource": "arn:aws:s3:::prod-orders-archive-123456789012/exports/*"
    },
    {
      "Sid": "ScopedKMSAccess",
      "Effect": "Allow",
      "Action": ["kms:Decrypt", "kms:GenerateDataKey"],
      "Resource": "arn:aws:kms:us-east-1:123456789012:key/11112222-3333-4444-5555-666677778888",
      "Condition": {
        "StringEquals": {
          "kms:ViaService": "s3.us-east-1.amazonaws.com"
        }
      }
    }
  ]
}
```

使用 AWS CLI 创建 Role、绑定托管策略与 Instance Profile，并用 Policy Simulator 验证权限边界：

```bash
# 1. 创建 IAM Role 与客户托管策略
aws iam create-role \
  --role-name prod-order-export-role \
  --assume-role-policy-document file://ec2-trust-policy.json

POLICY_ARN=$(aws iam create-policy \
  --policy-name prod-order-export-policy \
  --policy-document file://order-export-policy.json \
  --query 'Policy.Arn' --output text)

aws iam attach-role-policy \
  --role-name prod-order-export-role \
  --policy-arn "$POLICY_ARN"

# 2. 创建并绑定 Instance Profile 供 EC2 启动模板引用
aws iam create-instance-profile --instance-profile-name prod-order-export-profile
aws iam add-role-to-instance-profile \
  --instance-profile-name prod-order-export-profile \
  --role-name prod-order-export-role

# 3. 使用 IAM Policy Simulator 离线验证允许与拒绝行为
aws iam simulate-principal-policy \
  --policy-source-arn arn:aws:iam::123456789012:role/prod-order-export-role \
  --action-names s3:PutObject s3:DeleteBucket \
  --resource-arns arn:aws:s3:::prod-orders-archive-123456789012/exports/2026.csv \
  --query 'EvaluationResults[*].[EvalActionName,EvalDecision]' --output table
```

### 组织级 SCP 安全护栏示例

将该 SCP 绑定至 AWS Organizations 下的生产 OU，即使成员账号内的管理员误操作或凭证泄露，也无法停止或删除 CloudTrail 审计轨迹：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyCloudTrailTampering",
      "Effect": "Deny",
      "Action": [
        "cloudtrail:DeleteTrail",
        "cloudtrail:StopLogging",
        "cloudtrail:UpdateTrail"
      ],
      "Resource": "*"
    }
  ]
}
```
