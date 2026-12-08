---
title: Amazon API Gateway（托管 API 网关）
weight: 50
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/api-gateway/) · [开发者指南](https://docs.aws.amazon.com/apigateway/latest/developerguide/) · [常见问题（FAQ）](https://aws.amazon.com/api-gateway/faqs/) · [定价页面](https://aws.amazon.com/api-gateway/pricing/)
- **服务定位**：Amazon API Gateway 是全托管、高弹性的 API 入口网关，能够将前端请求安全路由至 AWS Lambda、Amazon ECS/EKS、EC2、Elastic Beanstalk、私有 VPC 内部服务（经 VPC Link）或任意 AWS 服务 API（Direct Service Integration），也是构建无服务器 Web 与移动后端的核心入口。
- **三大 API 类型对比（HTTP API vs REST API vs WebSocket API）**：API Gateway 演进为三种独立协议栈。除非业务明确依赖 REST API 的高级企业特性（如 API Key Usage Plans、请求/响应 VTL 映射、内置响应缓存、AWS WAF 直接挂载或 Private VPC Endpoint），**新建无服务器 HTTP 接口应优先选用 HTTP API**，其每百万次请求价格比 REST API 便宜约 70%，且端到端转发延迟更低。

{{< table title="Amazon API Gateway 三种 API 类型核心特性与成本对比" >}}
| 维度 | HTTP API（v2） | REST API（v1） | WebSocket API（v2） |
| :--- | :--- | :--- | :--- |
| 适用场景 | 常规无服务器代理（Lambda / ALB / Private NLB）、追求低延迟低成本 | 企业级 API 管理、多租户计费限流、WAF 防护、私有内网 API | 聊天室、实时行情推送、协作白板等双向持久连接 |
| 端点类型 | Regional | Edge-Optimized、Regional、Private（VPC 内） | Regional |
| 鉴权机制 | OIDC / OAuth 2.0 原生 JWT Authorizer、Lambda Authorizer、IAM | Cognito User Pools、Lambda Authorizer、IAM、Resource Policy、mTLS | Lambda Authorizer、IAM（在 `$connect` 路由校验） |
| API Keys / Usage Plans | 不支持 | **原生支持**（按租户配额与速率限制） | 不支持 |
| 响应缓存与 AWS WAF | 不支持（需前置 CloudFront + WAF） | **原生支持**（内置边缘缓存与直接绑定 WAFv2） | 不支持 |
| 请求/响应转换（VTL） | 仅支持轻量参数映射 | 支持完整 Apache Velocity（VTL）模板与请求体 Schema 校验 | 支持 VTL 与直接集成 |
| 默认集成超时 | 30 秒（不可调高） | 默认 29 秒（Regional/Private **可申请配额提升**[^1]） | 29 秒 |
| 参考起步定价（`us-east-1`） | **\$1.00 / 百万请求**（前 3 亿次） | **\$3.50 / 百万请求**（前 3.33 亿次） | \$1.00 / 百万消息 + \$0.25 / 百万连接分钟 |
{{< /table >}}

[^1]: Regional 与 Private REST API 现已支持在 Service Quotas 申请提高 `Maximum integration timeout in milliseconds` 超过 29 秒，此外 REST API 也支持 Response Streaming 最长持续流式输出 15 分钟。

- **端点类型与多区域架构演进**：
  - 早期版本的 API Gateway 仅支持单 Region 部署且内置全球 Edge-Optimized 端点，无法在不同 Region 绑定相同自定义域名做 Route 53 流量分发。
  - **现状更新**：如今采用 **Regional 端点类型** 时，可在多个 AWS Region 分别部署相同的 API Gateway 与自定义域名，并通过 **Amazon Route 53 延迟路由或故障转移策略** 实现跨 Region 双活高可用架构；同时支持通过 **Custom Domain Name 的 API Mapping** 在同一域名下平滑切换不同后端 API 或 Stage，缓解旧版迁移切换困难的问题（仍需注意在跨 API 重构时预先设计前置 CloudFront 或统一域名路由层）。
- **认证授权与限流体系**：
  - 身份鉴权支持 **[Amazon Cognito](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-integrate-with-cognito.html)**（面向 C 端用户最简方案）、HTTP API 原生 **JWT Authorizer**（零 Lambda 耗时校验 Auth0/Okta/Cognito 颁发的标准 OIDC JWT）、**[Lambda Authorizer（原 Custom Authorizer）](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-use-lambda-authorizer.html)**（自定义令牌与权限策略，支持结果缓存以削减鉴权延迟与 Lambda 费用）以及 **IAM SigV4**。
  - 流量保护支持账户级默认节流（10,000 RPS 稳态 / 5,000 突发并发，可提额）、Stage/路由级细粒度限流，以及 REST API 的 **Usage Plans + API Keys** 实现多客户分层配额。

## 选型替代与锁定风险

- **AWS 内部替代方案**：
  - **Application Load Balancer（ALB）**：当高并发稳态流量（如持续数千 RPS）仅需简单路径转发给 Lambda 或容器时，ALB 按 LCU 计费通常比 API Gateway REST API 便宜一个数量级，但缺少 API Key、Schema 校验与直接集成 AWS 服务能力。
  - **Lambda Function URLs**：单函数轻量暴露 HTTPS 入口且无网关附加费。
  - **AWS AppSync**：面向 GraphQL API 与实时订阅的托管网关。
- **开源与跨云 API 网关替代品**：
  - **[Kong](https://konghq.com/)**：基于 NGINX 与 Lua 的开源微服务网关，拥有丰富插件生态，支持云端、Kubernetes Ingress 与本地私有化部署。
  - **[Tyk](https://tyk.io/)**：基于 Go 语言实现的开源 API 网关，支持云端、本地与混合部署。
  - 其他常见开源替代包括 **Apache APISIX**、**Envoy Gateway** 等。
- **锁定风险评估**：如果仅将 API Gateway 用作透明 HTTP/Lambda 代理（Proxy Integration），应用层迁移成本极低；一旦重度依赖 REST API 专属的 VTL 模板转换、Usage Plans 计费体系或 Direct Service Integration（跳过 Lambda 直连 DynamoDB/Step Functions），迁移至 Kong 等自建网关将需要重写对应的转换与编排逻辑。

## 实战技巧与最佳实践

- **遵循 OpenAPI（Swagger）契约驱动开发**：API Gateway 完整支持 [OpenAPI 3.0 / Swagger](https://swagger.io/) 规范，可将 API 路由、参数校验与集成定义纳入 Git 版本控制，并通过控制台或 `get-sdk` API 自动生成多语言客户端 SDK。
- **二进制数据传输支持**：自 2016 年 11 月起 API Gateway 已原生支持二进制载荷（[发布公告](https://aws.amazon.com/about-aws/whats-new/2016/11/binary-data-now-supported-by-api-gateway/)），无需在业务层手动 Base64 编解码；在 REST API 中需正确配置 `binaryMediaTypes`（如 `image/*`、`application/pdf`），客户端同时传递匹配的 `Accept` / `Content-Type` 头。
- **日志截断与客户端 Request ID 贯通**：
  - API Gateway 开箱即用对接 CloudWatch Logs（支持 Access Logs 与 Execution Logs），但执行日志会**截断超过 1,024 字节的请求与响应体**。若需完整审计请求载荷，应在后端集成（如 Lambda 或微服务）中按需脱敏记录。
  - 强烈建议客户端在调用日志中记录响应头返回的 `x-amzn-RequestId`（或 `Apigw-Requestid`），线上排障时可直接用该 ID 在 CloudWatch Logs Insights 中秒级定位网关与下游 Lambda 的完整调用链。
- **灵活选择 REST 风格或 RPC 风格**：虽然服务面向 RESTful 场景设计，但在偏内部或强动作语义的底层微服务中，通过 API Gateway 暴露简洁的 RPC 风格接口（例如 `POST /v1/orders:cancel`）同样可行且能降低客户端封装复杂度。
- **优先使用 SAM / CDK 解决 Deployment 遗漏问题**：使用原始 CloudFormation 定义 REST API 时，修改路由或集成配置不会自动生效，必须同时触发新的 `AWS::ApiGateway::Deployment` 资源（常需通过变更逻辑 ID 或自定义资源强制重部署）。使用 **[AWS SAM](https://github.com/aws/serverless-application-model)**、`AWS CDK` 或 HTTP API 的 `$default` Stage 开启 **`AutoDeploy: true`** 可彻底消除“改了配置却忘点 Deploy”的线上乌龙。

## 常见坑点、配额与计费限制

{{< callout warning "修改配置未 Deploy 导致线上不生效" >}}
REST API 的大量变更（路径、方法、集成参数、CORS 规则）仅保存在草稿态，不会自动推送到已发布 Stage，控制台也不会强提示存在未部署变更。若发现修改未生效，首先确认是否已执行 Deploy；自动化流水线中建议统一使用 HTTP API `AutoDeploy` 或 SAM/CDK 管理发布。
{{< /callout >}}

- **仅支持 HTTPS 加密访问**：API Gateway 强制使用 HTTPS（TLS 1.2/1.3），不支持明文 HTTP 接入（对安全性而言属于合理约束）。
- **10 MB 载荷上限与 29 秒集成超时**：
  - API Gateway 单次请求或响应体硬上限为 **10 MB**（且下游若直连同步 Lambda，实际受限于 Lambda 的 6 MB 载荷上限）；大文件上传/下载必须改用 **S3 Pre-signed URL（预签名链接）** 模式。
  - 默认集成超时为 29 秒（HTTP API 为 30 秒，详见 [API Gateway Quotas](https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html)）。早期该超时完全无法调高，如今 **Regional 与 Private REST API 已支持申请提高超时配额超过 29 秒**（可能需同步评估区域节流配额），或启用 **REST API Response Streaming** 最长持续输出 15 分钟；但从架构韧性出发，耗时超过数秒的重计算仍建议异步化（返回 `202 Accepted` + 任务 ID）。
- **504 内部错误排查（`Execution failed due to an internal error`）**：API Gateway 遇到任何底层网络故障或后端响应违反 HTTP 协议规范（如畸形 Chunked 编码）时，都会笼统返回 HTTP 504 并在 CloudWatch 日志打印 `Execution failed due to an internal error`。排障时可直接向后端源站执行 `curl --raw -S -i <backend-endpoint-url>` 检查原始 HTTP 响应头与分块编码是否合规。
- **AWS X-Ray 链路追踪差异**：REST API 支持原生开启 [X-Ray 主动追踪](https://docs.aws.amazon.com/xray/latest/devguide/xray-services-apigateway.html)，但 HTTP API 长期不原生生成 X-Ray 分段（仅透传 `X-Amzn-Trace-Id` 头部至下游 Lambda/ALB），跨服务追踪时容易在服务地图中看到上游直连缺失，需在下游统一关联 Trace ID。
- **OpenAPI 导出不完整与参数约束**：
  - 从控制台导出 OpenAPI/Swagger 模板时，部分 AWS 专属扩展（尤其是 CORS `OPTIONS` Mock 集成）容易缺失或格式不完整，推荐以代码库中的 OpenAPI YAML 为单一事实来源（Single Source of Truth）单向导入，而非从控制台反向导出。
  - REST API 方法请求不原生支持嵌套查询参数解析（如 `?filter[status]=paid` 需透传到后端框架自行解析）。
  - 单个 REST API 默认限制 **300 个 Resource**（软配额，可提工单扩展，详见 [API Gateway Limits](https://docs.aws.amazon.com/apigateway/latest/developerguide/limits.html)）。多团队共用单个 API Gateway 平台时极易撞限，建议按业务限界上下文拆分为独立 API，再通过同一自定义域名的 Base Path Mapping 统一对外暴露。

## 应用示例：典型场景与落地配置

**适用业务场景**：为前端 Web/App 暴露高性价比的订单查询与创建接口，采用 **API Gateway HTTP API（v2）+ Cognito JWT Authorizer + 自动部署（`AutoDeploy`）+ Lambda Proxy 集成**，兼顾约 70% 的网关成本节约与标准 OIDC 鉴权安全。

### 使用 AWS CLI 创建带 JWT 鉴权与自动部署的 HTTP API

```bash
# 1. 创建 HTTP API（开启 CORS 策略）
API_ID=$(aws apigatewayv2 create-api \
  --name prod-order-http-api \
  --protocol-type HTTP \
  --cors-configuration 'AllowOrigins=["https://app.example.com"],AllowMethods=["GET","POST","OPTIONS"],AllowHeaders=["Authorization","Content-Type"],MaxAge=3600' \
  --query 'ApiId' --output text)

# 2. 创建原生 JWT Authorizer（免 Lambda 耗时直接校验 Cognito User Pool 令牌）
AUTH_ID=$(aws apigatewayv2 create-authorizer \
  --api-id "$API_ID" \
  --authorizer-type JWT \
  --name cognito-jwt-auth \
  --identity-source '$request.header.Authorization' \
  --jwt-configuration 'Issuer="https://cognito-idp.us-east-1.amazonaws.com/us-east-1_AbCdEfGhI",Audience=["1a2b3c4d5e6f7g8h9i0j"]' \
  --query 'AuthorizerId' --output text)

# 3. 创建 Lambda Proxy 集成（Payload Format 2.0）
INTEGRATION_ID=$(aws apigatewayv2 create-integration \
  --api-id "$API_ID" \
  --integration-type AWS_PROXY \
  --integration-uri arn:aws:lambda:us-east-1:123456789012:function:prod-order-api \
  --payload-format-version 2.0 \
  --timeout-in-millis 15000 \
  --query 'IntegrationId' --output text)

# 4. 绑定受 JWT 保护的路由
aws apigatewayv2 create-route \
  --api-id "$API_ID" \
  --route-key "POST /v1/orders" \
  --authorization-type JWT \
  --authorizer-id "$AUTH_ID" \
  --target "integrations/$INTEGRATION_ID"

# 5. 创建开启 AutoDeploy 与精细限流的生产 Stage
aws apigatewayv2 create-stage \
  --api-id "$API_ID" \
  --stage-name '$default' \
  --auto-deploy \
  --default-route-settings "ThrottlingBurstLimit=500,ThrottlingRateLimit=200"

# 6. 授予 API Gateway 调用目标 Lambda 函数的资源权限
aws lambda add-permission \
  --function-name prod-order-api \
  --statement-id apigw-http-invoke \
  --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:us-east-1:123456789012:${API_ID}/*/*"
```
