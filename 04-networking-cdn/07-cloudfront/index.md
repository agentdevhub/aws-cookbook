---
title: Amazon CloudFront（全球内容分发网络）
weight: 70
---

## 基础概念与核心机制

- **官方文档**：[CloudFront 主页](https://aws.amazon.com/cloudfront/) ∙ [开发者指南](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/) ∙ [FAQ](https://aws.amazon.com/cloudfront/faqs/) ∙ [定价说明](https://aws.amazon.com/cloudfront/pricing/) ∙ [OAC 配置指南](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html) ∙ [CloudFront Functions vs Lambda@Edge](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/edge-functions.html)
- **Amazon CloudFront** 是 AWS 的全球内容分发网络（CDN），通过遍布全球的 **600+ 边缘接入点（Edge Locations / PoPs）** 及区域边缘缓存（Regional Edge Caches，早期 2016 年仅有 60+ 节点），将可缓存静态资源与动态 API 请求在离终端用户最近的边缘节点完成 TLS 终止、缓存响应或经 AWS 私有骨干网优化回源。
- **核心架构演进（现代 CloudFront 配置模型）**：
  - **Origin Access Control（OAC）全面取代 OAI**：使用 S3 作为源站时，现代最佳实践应创建 **OAC** 而非遗留的 Origin Access Identity（OAI）。OAC 基于 SigV4 短期签名机制，支持全区域 S3 存储桶、**SSE-KMS 加密对象直接分发**以及 `PUT`/`POST` 等动态写入回源，同时允许彻底关闭 S3 存储桶的公开访问（Block Public Access）。
  - **Cache Policies 与 Origin Request Policies 取代传统 ForwardedValues**：将「决定缓存键（Cache Key）的策略」与「回源时透传给源站的请求头/Cookie/查询参数」彻底解耦，避免因盲目转发 `Host` 或 `User-Agent` 导致缓存命中率归零。
  - **边缘计算双引擎（CloudFront Functions vs Lambda@Edge）**：

{{< table title="CloudFront Functions 与 Lambda@Edge 核心规格对比" >}}
| 维度 | CloudFront Functions | Lambda@Edge |
|---|---|---|
| 运行位置 | 全球全部 600+ Edge Locations（离用户最近） | Regional Edge Caches（区域边缘缓存） |
| 触发时机 | 仅 Viewer Request / Viewer Response | Viewer Request/Response + Origin Request/Response |
| 运行时 | 轻量级 JavaScript（runtime 2.0，ES6+） | Node.js、Python |
| 最大执行时长 / 内存 | < 1 毫秒 / 2 MB（代码包上限 10 KB） | 最长 5 秒（Viewer）或 30 秒（Origin）/ 最大 10 GB |
| 网络与外部状态访问 | 无公网网络访问；支持内置 **CloudFront KeyValueStore** 低延迟读取 | 支持发起外部 HTTP/HTTPS 网络调用、访问 AWS API |
| 计费参考 | 约 \$0.10/百万次调用（成本极低，含永久免费额度） | 约 \$0.60/百万次请求 + 按 GB-秒计算时长计费 |
| 典型场景 | URL 重写/重定向、安全响应头注入、JWT 轻量校验、A/B 路由 | 复杂动态 SSR、回源前查数据库/鉴权、图片实时裁剪 |
{{< /table >}}

- **协议与安全特性**：全面支持 **HTTP/2**（需客户端支持 TLS 1.2+ 与 SNI，见 [支持协议文档](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/distribution-web-values-specify.html#DownloadDistValuesSupportedHTTPVersions)）、**HTTP/3（QUIC）**、**IPv6**（新建分发默认开启，与 AWS WAF 联动生效）以及完整读写 HTTP 方法（`GET`、`HEAD`、`OPTIONS`、`PUT`、`POST`、`PATCH`、`DELETE`，参考 [允许方法配置](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/distribution-web-values-specify.html#DownloadDistValuesAllowedHTTPMethods)）。

## 选型替代与锁定风险

- **竞争格局**：CDN 属于高度充分竞争的细分市场（参考 [Datanyze CDN 占比](https://www.datanyze.com/market-share/cdn/)），主流替代方案包括 **Cloudflare**（免费/固定套餐带宽性价比极高、Workers 生态成熟、无按 GB 超额惊吓账单）、**Fastly**（毫秒级全球缓存即时失效、VCL 可编程能力极强）和 **Akamai**（超大企业传统节点覆盖深厚）。
- **AWS 栈内的独特成本优势**：**从 S3、EC2、ALB 等 AWS 源站回源到 CloudFront 的数据传输费完全免费（\$0/GB）**！如果把第三方 CDN 挂在 S3/ALB 前面，源站到第三方 CDN 的每 GB 回源流量都要按 AWS 公网出站费（约 \$0.09/GB）计费，缓存命中率不高时 CloudFront 往往整体更省钱。此外 CloudFront 永久免费套餐包含每月 **1 TB 边缘公网出站流量** 与 1,000 万次 HTTP/HTTPS 请求，中小项目几乎零成本。
- **锁定评估**：标准静态加速和 HTTP 反向代理迁移成本极低（切换 CNAME 即可）；若深度编写 **CloudFront Functions**、**Lambda@Edge** 或绑定 **S3 OAC / AWS WAF / Origin Shield**，迁往 Cloudflare/Fastly 时需对应改写边缘逻辑与源站鉴权方式。

## 实战技巧与最佳实践

- **优先采用「文件哈希版本化」替代缓存失效（Invalidation）**：CloudFront 支持按路径主动刷新边缘缓存（[Invalidation 文档](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/Invalidation.html)），但全网生效通常耗时数十秒至数分钟，且每个账号每月仅前 **1,000 条失效路径免费**，超出后每条路径收费 **\$0.005**（注意通配符如 `/*` 算 1 条路径）。更高效且零延迟的工程实践是在构建阶段给静态资源嵌入内容哈希（如 `app.8f3a2c.js`）或启用 [查询字符串缓存](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/QueryStringParameters.html) 携带版本号，并给带哈希的资源配置 1 年长缓存（`Cache-Control: public, max-age=31536000, immutable`），仅对入口 `index.html` 配置短缓存或发布时单条刷新。
- **开启自动 Gzip 与 Brotli 压缩**：若源站是 S3 或未预压缩的动态接口，务必在 Cache Policy 中开启 [自动压缩](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/ServingCompressedFiles.html)（支持 Gzip 和压缩率更高的 Brotli），同时缩小边缘出站账单并加快首屏渲染。
- **全站启用 HTTPS 与 SNI 免费证书**：CloudFront 通过标准 TLS [SNI 扩展](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/cnames-and-https-requirements.html) 原生支持绑定免费的 ACM 证书（证书必须签发在 **`us-east-1`** 区域）。仅当必须兼容极其古老、不支持 SNI 的遗留终端时才需要购买专属独立 IP SSL 证书（高达 \$600/月）。TLS 性能特征可参考 [Ilya Grigorik 的 TLS 基准汇总](https://istlsfastyet.com/#cdn-paas)。
- **动态上传同样可经 CloudFront 加速**：不仅下载可走 CDN，用户上传文件（`POST`/`PUT`）开启对应允许方法后同样能经由就近边缘节点沿 AWS 骨干网回源，显著降低跨洋上传丢包率，且 CloudFront 接收上传流量的计费单价通常低于下载流量（详见 [定价表](https://aws.amazon.com/cloudfront/pricing/)）。
- **防止源站被绕过直连**：S3 源站使用 **OAC + Block Public Access** 锁死直连；ALB 源站则可结合 CloudFront 托管前缀列表（`com.amazonaws.global.cloudfront.origin-facing`）放行安全组，并让 CloudFront 注入一个自定义密钥头（如 `X-Origin-Verify`），在 ALB Listener Rule 或 AWS WAF 中校验该请求头，彻底阻断绕过 CDN 的直接扫描与源站 DDoS。

## 常见坑点、配额与计费限制

- **S3 标准 REST 端点 vs S3 静态网站托管端点**：这是最常见的配置错误。标准端点（如 `my-bucket.s3.us-east-1.amazonaws.com`）支持 **OAC 私有访问与 HTTPS 回源**，但**不支持**目录默认索引（如 `/docs/` 自动找 `/docs/index.html`）和 S3 桶级重定向规则；若要直接依赖 S3 自身的重定向和子目录默认页，必须把源站设为 S3 静态网站端点（如 `my-bucket.s3-website-us-east-1.amazonaws.com`），但该端点只支持明文 HTTP 且无法配合 OAC。现代最优解是：**保持 S3 私有 REST 端点 + OAC，并用一段 10 行 CloudFront Function 自动将 `/path/` 重写为 `/path/index.html`**。
- **默认不透传 `Host` 请求头**：为最大化缓存命中率，CloudFront 默认把回源请求中的 `Host` 头替换为源站域名（如 ALB 域名），这会导致托管多虚拟主机（Virtual Hosts）的源站无法识别原始访问域名。若源站依赖原始域名分流，必须在 **Origin Request Policy** 中显式包含 `Host` 头（历史对应配置见 [自定义源站请求头行为文档](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/RequestAndResponseBehaviorCustomOrigin.html#request-custom-headers-behavior)）。
- **不支持 4096 位 RSA 证书**：截至目前，CloudFront 对外部导入或签发的 RSA 证书仍限制最大密钥长度为 **2048 位**（不支持 4096 位 RSA，另支持性能更好的 ECDSA P-256 / P-384 证书）。申请或导入自定义 TLS 证书时务必确认密钥规格，避免绑定失败。
- **源站 IPv6 连接演进说明**：早期 2016 年 [IPv6 发布公告](https://aws.amazon.com/about-aws/whats-new/2016/10/ipv6-support-for-cloudfront-waf-and-s3-transfer-acceleration/) 中，CloudFront 仅在客户端到边缘节点支持 IPv6，边缘回源仍强制走 IPv4。如今 CloudFront 已支持对接双栈自定义源站与 S3 Dual-stack 端点实现端到端 IPv6，但若源站仅暴露 IPv4 地址则自动回退 IPv4。
- **Price Class 区域计费差异**：南美、澳大利亚与部分亚太区域的边缘出站带宽单价明显高于北美与欧洲。若业务受众仅限于欧美区域，可将分发的 **Price Class** 设为 `PriceClass_100`（仅北美与欧洲节点），避免被来自高价区域的爬虫刷爆带宽账单。

## 应用示例：典型场景与落地配置

### 适用业务场景

前端单页应用（SPA，如 React/Vue）静态产物存放在彻底关闭公开访问的私有 S3 存储桶中，通过 CloudFront + **OAC** 私有回源分发，并挂载轻量级 **CloudFront Function** 处理子目录默认页与安全响应头，后端 `/api/*` 请求则在同一分发下透明转发至 ALB（如本章开篇架构图所示）。

### 最小可运行 AWS CLI 与边缘函数配置示例

1. 创建用于子目录 `index.html` 重写的 CloudFront Function（`rewrite-index.js`）：

```javascript
function handler(event) {
    var request = event.request;
    var uri = request.uri;
    if (uri.endsWith('/')) {
        request.uri += 'index.html';
    } else if (!uri.includes('.')) {
        request.uri += '/index.html';
    }
    return request;
}
```

2. 使用 AWS CLI 创建 OAC、发布 CloudFront Function，并配置允许该 CloudFront 分发通过 OAC 读取私有 S3 桶的最小权限 Bucket Policy：

```bash
# 1. 创建 S3 专用的 Origin Access Control (OAC)
OAC_ID=$(aws cloudfront create-origin-access-control \
  --origin-access-control-config '{
    "Name": "prod-s3-static-oac",
    "Description": "SigV4 OAC for private static assets bucket",
    "SigningProtocol": "sigv4",
    "SigningBehavior": "always",
    "OriginAccessControlOriginType": "s3"
  }' \
  --query "OriginAccessControl.Id" --output text)

# 2. 创建并发布 CloudFront Function (runtime 2.0)
FUNC_ETAG=$(aws cloudfront create-function \
  --name "spa-uri-rewrite" \
  --function-config '{"Comment":"Append index.html for clean URLs","Runtime":"cloudfront-js-2.0"}' \
  --function-code fileb://rewrite-index.js \
  --query "ETag" --output text)

aws cloudfront publish-function \
  --name "spa-uri-rewrite" \
  --if-match "$FUNC_ETAG"

# 3. 发布前端版本后，若仅更新入口 index.html，执行单路径精确失效（计 1 次免费配额）
# aws cloudfront create-invalidation --distribution-id E1234567890ABC --paths "/index.html"
```

配套的私有 S3 存储桶策略（仅授权指定 CloudFront Distribution 通过 OAC 读取对象，保持 Block Public Access 全开启）：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "AllowCloudFrontServicePrincipalReadOnly",
      "Effect": "Allow",
      "Principal": {
        "Service": "cloudfront.amazonaws.com"
      },
      "Action": "s3:GetObject",
      "Resource": "arn:aws:s3:::prod-web-static-assets/*",
      "Condition": {
        "StringEquals": {
          "AWS:SourceArn": "arn:aws:cloudfront::123456789012:distribution/E1234567890ABC"
        }
      }
    }
  ]
}
```
