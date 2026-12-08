---
title: AWS KMS（密钥管理服务）
weight: 20
---

## 基础概念与核心机制

- **官方文档**：[KMS 主页](https://aws.amazon.com/kms/) · [开发者指南](https://docs.aws.amazon.com/kms/latest/developerguide/) · [FAQ](https://aws.amazon.com/kms/faqs/) · [定价说明](https://aws.amazon.com/kms/pricing/) · [密码学细节白皮书](https://d0.awsstatic.com/whitepapers/KMS-Cryptographic-Details.pdf)

**AWS Key Management Service（KMS）** 是用于安全创建、存储、轮换与审计加密密钥的托管服务。底层依托通过 FIPS 140-3 认证的多租户硬件安全模块（HSM）集群，主密钥材料永不以明文形式离开 KMS 硬件边界。

### 密钥类型与多区域支持

KMS 将对称与非对称密钥按管理权责分为三类：

{{< table title="AWS KMS 三类密钥管理权责与适用场景对比" >}}
| 密钥类型 | 创建与管理方 | 策略与跨账号共享 | 轮换控制 | 密钥存储月费 |
|---|---|---|---|---|
| AWS Owned Key | AWS（多客户共享基础设施） | 不可查看、不可编辑策略 | 由 AWS 内部管理 | 免费 |
| AWS Managed Key（如 `aws/s3`、`aws/ebs`） | AWS 为你的账号自动创建 | 只读默认策略，不可跨账号共享 | 固定每 1 年自动轮换 | 免费（仅收超额 API 调用费） |
| Customer Managed Key（CMK） | 客户自主创建与全生命周期控制 | 可自定义 Key Policy、跨账号共享与 Grant | 支持 90–2,560 天自定义自动轮换及按需轮换 | \$1/月/密钥（含轮换上限见下文） |
{{< /table >}}

此外，针对跨地域容灾与全球多活架构，KMS 提供了 **[多区域密钥（Multi-Region Keys）](https://docs.aws.amazon.com/kms/latest/developerguide/multi-region-keys-overview.html)**（Key ID 以 `mrk-` 开头）。主密钥（Primary Key）与不同 Region 的副本密钥（Replica Keys）共享相同的 Key ID 与底层密钥材料，允许在一个 Region 加密的数据直接在另一个 Region 本地解密而无需跨区域网络往返。各区域副本的 Key Policy、Alias 与标签独立维护，但主密钥开启轮换时会自动同步到全部副本。

### 直接加密与信封加密（Envelope Encryption）

KMS 与上百项 [AWS 托管服务深度集成](https://docs.aws.amazon.com/kms/latest/developerguide/service-integration.html)（包括 EBS、S3、RDS、Redshift、EMR、DynamoDB、SQS、SES、WorkMail、WorkSpaces 以及历史上的 Elastic Transcoder 等）。在应用层直接调用 KMS 时，存在两套核心加密模型：

- **服务端直接加解密**：通过 [Encrypt](https://docs.aws.amazon.com/kms/latest/APIReference/API_Encrypt.html) 和 [Decrypt](https://docs.aws.amazon.com/kms/latest/APIReference/API_Decrypt.html) API 将明文发送至 KMS 服务端加解密，主密钥永不暴露。但单次负载严格受限于 **4 KB**，通常仅用于加密数据库连接串、API Token 等极小敏感片段。
- **信封加密（Envelope Encryption）**：针对大于 4 KB 的任意业务数据，调用 [GenerateDataKey](https://docs.aws.amazon.com/kms/latest/developerguide/concepts.html#data-keys) API，由 KMS 基于主密钥生成一把一次性对称**数据密钥（Data Key）**，同时返回**明文数据密钥**与**由主密钥加密后的密文数据密钥**。应用层在本地内存用明文数据密钥通过 AES-256-GCM 加密任意大小的文件或记录，随后立刻擦除内存中的明文数据密钥，仅将「业务密文 + 密文数据密钥」一起持久化。解密时，应用将密文数据密钥提交给 `kms:Decrypt` 换回明文数据密钥再做本地解密。**KMS 本身不存储、不跟踪也不管理任何 Data Key**，生命周期完全由应用层负责。

### 密钥策略（Key Policy）与 IAM 策略协同

KMS 授权同时依赖 **[Key Policy](https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html)**（绑定在单个密钥上的资源策略）与 **[IAM Policy](https://docs.aws.amazon.com/kms/latest/developerguide/iam-policies.html)**（绑定在用户或角色上的身份策略），并支持用于临时委托的 KMS Grants。

与 S3 等多数服务不同，**KMS 默认不信任本账号内的 IAM 策略**。只有当 Key Policy 中显式包含授予本账号 Root（`arn:aws:iam::<account-id>:root`）权限的语句时，IAM 策略才能生效（例如通过 IAM 策略限定某个角色仅能使用特定 CMK 执行加解密，见 [官方文档示例](https://docs.aws.amazon.com/kms/latest/developerguide/iam-policies.html#iam-policy-example-encrypt-decrypt-specific-cmks)）。开启 **CloudTrail** 后，所有 KMS 密钥管理与调用事件均会被完整审计记录。

## 选型替代与锁定风险

KMS 属于中等厂商锁定服务：如果你的业务数据全部以 KMS 密文数据密钥形态落盘，在跨云迁移时必须先在 AWS 侧通过 KMS 解密并重加密为目标平台密钥（或使用 BYOK 导入外部可控密钥材料）。

- **AWS CloudHSM / Custom Key Store**：若受金融或政务合规强制要求独占单租户 FIPS 140-3 Level 3 硬件模块且 AWS 员工完全无权触碰硬件管理面，可使用 **AWS CloudHSM**，或将 CloudHSM / 本地机房 HSM（**External Key Store，XKS**）挂载为 KMS 的自定义密钥存储。代价是成本显著上升（CloudHSM 按每台 HSM 每小时计费且需至少两台保障高可用）。
- **Bring Your Own Key（BYOK）**：支持将自备 HSM 生成的密钥材料导入 KMS，保留在外部销毁密钥副本的主动权，但导入密钥不支持 KMS 自动轮换且需自行保障持久性。
- **跨云开源方案（HashiCorp Vault）**：若采用多云架构并希望统一加密接口，可自建或使用托管 **HashiCorp Vault（Transit Secrets Engine）**，但团队需自行承担 Vault 集群高可用、自动解封（Auto-Unseal，通常仍依赖云 KMS）与安全审计运维成本。

## 实战技巧与最佳实践

{{< callout tip "KMS 生产落地核心最佳实践" >}}
1. **从第一天就用 KMS，避免自研密钥管理**：许多初创团队习惯在配置文件或自建数据库里手工维护 AES 主密钥，后期做轮换、权限隔离与合规审计极其痛苦。早期直接接入 KMS 能倒逼系统建立规范的密钥边界与审计流程（延伸阅读：[AWS 加密架构演讲](https://www.slideshare.net/AmazonWebServices/encryption-and-key-management-in-aws) 与 [Convox 静态加密实践](https://convox.com/blog/encryption-at-rest)）。
2. **始终传递 Encryption Context（加密上下文）**：调用 `Encrypt` / `GenerateDataKey` 时附加明文键值对（如 `{"tenant_id": "t-1024", "purpose": "pii"}`）。它作为 AEAD 附加认证数据（AAD）参与密文完整性校验，解密时必须提供完全一致的上下文，既能防止密文跨租户篡改，也会明文记录到 CloudTrail 日志中方便安全追溯。
3. **区分密钥管理员与密钥使用者（职责分离）**：Key Policy 中将 `kms:Create*`、`kms:PutKeyPolicy`、`kms:ScheduleKeyDeletion` 等管理权限仅授予安全管理员角色，业务应用角色仅授予 `kms:Encrypt`、`kms:Decrypt` 与 `kms:GenerateDataKey`。
4. **开启 S3 Bucket Keys 降低高达 99% 的 KMS 费用**：在启用 SSE-KMS 的高并发 S3 桶上务必开启 **S3 Bucket Keys**，由 S3 在内部复用短期桶级密钥，避免每次对象读写都触发一次付费 KMS API 调用甚至打满 KMS 每秒请求配额。
5. **在应用层使用 AWS Encryption SDK 并开启 Data Key Caching**：高频加解密微服务不要每条记录都调用一次 `GenerateDataKey`，应使用官方 **AWS Encryption SDK** 开启本地数据密钥缓存（按时间与最大加密消息数双重限制重用同一 Data Key），大幅降低延迟与 API 费用。
6. **灵活配置自动轮换周期**：对称 CMK 现支持 **90 天至 2,560 天** 自定义自动轮换周期（默认 365 天），且支持按需手动触发轮换（On-Demand Rotation）。旧密钥材料会被永久安全保留用于解密历史密文，新加密自动使用最新版本密钥材料，应用代码无需任何改动。
{{< /callout >}}

## 常见坑点、配额与计费限制

{{< callout warning "KMS 高频踩坑点与不可逆风险" >}}
1. **Encrypt API 存在 4 KB 硬上限**：直接向 `kms:Encrypt` 传入大于 4,096 字节的数据会直接报错，大文件或业务负载必须采用基于 `GenerateDataKey` 的信封加密。
2. **S3 分片上传（Multipart Upload）必须同时授予 `kms:Decrypt`**：向开启 SSE-KMS 的 S3 桶执行分片上传时，调用方的 Key Policy / IAM Policy 除 `kms:Encrypt` 外，**还必须允许 `kms:Decrypt` 和 `kms:GenerateDataKey*`**，否则 S3 在服务端合并分片时会报 `AccessDenied`。
3. **标准 KMS 密钥严格绑定单 Region**：普通单区域密钥无法跨 Region 复制或迁移。若未来有跨区域加解密需求，必须在创建密钥时就选择 **Multi-Region Key**，已创建的单区域密钥无法就地转换为多区域密钥。
4. **切勿把密钥锁死成「无人可管」状态**：如果误改 Key Policy 移除了所有具备管理权限的主体且移除了账号 Root 委托，连账号管理员也无法再修改该密钥策略（详见 [防止密钥不可管理指南](https://docs.aws.amazon.com/kms/latest/developerguide/key-policies.html#key-policy-default-allow-root-enable-iam)），唯一恢复途径是提交 AWS Support 工单人工重置。
5. **删除并重建同名 IAM Role/User 后 KMS 授权自动失效**：KMS 在底层 Key Policy 中将 IAM Principal 解析并持久化为内部唯一 ID（如 `AROA...`），而非仅按 ARN 字符串匹配。一旦删除该 IAM Role/User，Key Policy 中对应条目会退化为旧唯一 ID；即使随后重建一个同名同 ARN 的新 Role，它也**不会**重新获得该 KMS 密钥的访问权限，必须显式更新 Key Policy。
6. **CloudTrail 历史审计查询限制**：`CloudTrail LookupEvents` API 仅保留最近 90 天管理事件且早期版本不包含 KMS 加密事件；高频 KMS 加密调用审计与长期合规取证必须检索投递至 S3 的原始 `.json.gz` CloudTrail 日志（通过 Athena 查询）或使用 CloudTrail Lake。
7. **密钥删除不可逆**：KMS 不允许立即删除密钥，强制设置 **7 至 30 天** 的等待期（Pending Deletion）。等待期一旦结束，密钥材料将被永久销毁，所有由该密钥加密的历史数据将彻底无法恢复。
{{< /callout >}}

### 配额与计费细节

- **密钥存储费用**：每个 Customer Managed Key 收费 **\$1/月**（按小时折算）。对于 Multi-Region Key，**主密钥与每个区域副本分别按 \$1/月 独立计费**（例如 1 个主密钥 + 2 个副本为 \$3/月）。
- **轮换附加费封顶规则**：每执行一次密钥轮换（无论自动或按需），都会额外增加 **\$1/月** 的历史密钥材料存储费，但 AWS 设定了**严格封顶上限：最多只计费 2 次轮换（即轮换附加费封顶 \$2/月）**。也就是说，一把长期自动轮换的单区域 CMK 最高存储月费永远不会超过 **\$3/月**。
- **API 调用费用**：账号每月前 20,000 次免费（Free Tier），超出后对称加解密 API 请求按 **\$0.03 / 10,000 次** 计费（非对称密钥与 HMAC 费率更高）。
- **关键配额**：每把 CMK 的按需手动轮换（On-Demand Rotation）存在 **25 次** 的硬性总上限（不可申请提升）；单区域默认加密 API 吞吐配额根据区域不同为 5,500 至 50,000 次/秒（软配额，可通过 Service Quotas 提升）。

## 应用示例：典型场景与落地配置

**适用场景**：电商或金融系统需要将包含用户敏感信息（如实名证件或结算信息）的超过 4 KB 的业务报文加密存入数据库或对象存储，同时满足合规要求的 180 天密钥自动轮换与跨区域容灾解密能力。

### 创建多区域对称 CMK 并配置 180 天自定义轮换（AWS CLI）

```bash
# 1. 在主区域创建 Multi-Region 对称加密主密钥
KEY_ID=$(aws kms create-key \
  --region us-east-1 \
  --multi-region \
  --description "Primary MRK for order PII envelope encryption" \
  --query 'KeyMetadata.KeyId' --output text)

# 2. 创建便于引用的别名
aws kms create-alias \
  --region us-east-1 \
  --alias-name alias/prod-order-pii \
  --target-key-id "$KEY_ID"

# 3. 开启自动轮换并设置自定义周期为 180 天（合法范围 90-2560 天）
aws kms enable-key-rotation \
  --region us-east-1 \
  --key-id "$KEY_ID" \
  --rotation-period-in-days 180

# 4. 在容灾区域创建共享同一密钥材料的副本密钥
aws kms replicate-key \
  --region us-east-1 \
  --key-id "$KEY_ID" \
  --replica-region us-west-2 \
  --description "DR Replica MRK for order PII"
```

### 应用层信封加密与解密实现（Python `boto3` + AES-256-GCM）

以下最小可运行示例演示如何调用 `kms:GenerateDataKey` 与 `kms:Decrypt`，配合 `EncryptionContext` 与 AES-256-GCM 在本地完成任意大小数据的安全信封加解密（依赖 `pip install boto3 cryptography`）：

```python
import base64
import json
import os
import boto3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KMS_KEY_ALIAS = "alias/prod-order-pii"
kms = boto3.client("kms", region_name="us-east-1")

def envelope_encrypt(plaintext: bytes, tenant_id: str) -> str:
    context = {"tenant_id": tenant_id, "purpose": "order-pii"}

    # 1. 向 KMS 申请一次性 AES-256 数据密钥（返回明文 + KMS 密文副本）
    resp = kms.generate_data_key(
        KeyId=KMS_KEY_ALIAS,
        KeySpec="AES_256",
        EncryptionContext=context,
    )
    plaintext_key = resp["Plaintext"]
    encrypted_key = resp["CiphertextBlob"]

    # 2. 在应用本地内存使用 AES-256-GCM 加密任意大小负载
    nonce = os.urandom(12)
    aad = json.dumps(context, sort_keys=True).encode("utf-8")
    ciphertext = AESGCM(plaintext_key).encrypt(nonce, plaintext, aad)

    # 3. 主动清理明文密钥引用，仅持久化密文与加密后的 Data Key
    del plaintext_key
    envelope = {
        "encrypted_key": base64.b64encode(encrypted_key).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
    }
    return json.dumps(envelope)

def envelope_decrypt(envelope_json: str, tenant_id: str) -> bytes:
    envelope = json.loads(envelope_json)
    context = {"tenant_id": tenant_id, "purpose": "order-pii"}

    # 1. 将加密后的 Data Key 提交给 KMS 解密（必须提供完全一致的 EncryptionContext）
    resp = kms.decrypt(
        CiphertextBlob=base64.b64decode(envelope["encrypted_key"]),
        EncryptionContext=context,
    )
    plaintext_key = resp["Plaintext"]

    # 2. 使用恢复的明文 Data Key 在本地解密业务数据
    nonce = base64.b64decode(envelope["nonce"])
    ciphertext = base64.b64decode(envelope["ciphertext"])
    aad = json.dumps(context, sort_keys=True).encode("utf-8")
    plaintext = AESGCM(plaintext_key).decrypt(nonce, ciphertext, aad)
    del plaintext_key
    return plaintext
```
