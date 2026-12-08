---
title: Application Load Balancer（ALB 应用层负载均衡）
weight: 40
---

## 基础概念与核心机制

- **官方文档**：[ALB 主页](https://aws.amazon.com/elasticloadbalancing/application-load-balancer/) ∙ [用户指南](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/introduction.html) ∙ [FAQ](https://aws.amazon.com/elasticloadbalancing/faqs/) ∙ [定价说明](https://aws.amazon.com/elasticloadbalancing/pricing/) ∙ [配额与限制](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-limits.html)
- **Application Load Balancer（ALB）** 工作在 OSI 第七层（应用层），专为现代 HTTP/HTTPS、HTTP/2、gRPC 与 WebSocket 流量以及容器化微服务设计。ALB 仅支持部署在 **VPC** 中，不支持已退役的 EC2-Classic。
- **核心对象模型**：
  - **Listener（监听器）**：按协议（HTTP/HTTPS）和端口接收客户端请求，挂载默认与 SNI 多域名 TLS 证书（通过 ACM 免费托管），并支持按优先级评估多条 **Listener Rules**。
  - **Listener Rules（七层路由规则）**：除支持按 [Host 域名路由](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/listener-update-rules.html)（如 `api.example.com` -> `tg-api`，`blog.example.com` -> `tg-blog`）与按路径路由（如 `/api/*` -> `tg-api`）外，还支持基于 **HTTP Header、Query String、HTTP Method（GET/POST）与客户端 Source IP CIDR** 进行组合匹配；规则动作不仅支持单/多权重目标组转发（Forward），还支持原生的 **HTTP 301/302 重定向**（如全站 HTTP 80 强制跳转 HTTPS 443）、**Fixed Response（静态响应）** 以及 **OIDC / Amazon Cognito 身份认证**。
  - **Target Group（目标组）**：逻辑后端池，支持三类目标：**Instance**（EC2 实例，含动态端口映射）、**IP**（容器 ENI 或经 VPN/Direct Connect 接入的本地 RFC 1918 私有服务器）以及 **AWS Lambda**（无服务器函数直接承接 HTTP 请求）。
- **现代协议与安全特性**：
  - 原生支持 **WebSockets**、**HTTP/2**、**gRPC** 与 **IPv6 Dual-stack**。在 ALB 诞生前，若需支持 SPDY/HTTP/2 或 WebSocket，不得不把负载均衡器退回 TCP 四层模式并借助较为冷门的 [Proxy Protocol](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/enable-proxy-protocol.html)（如 [Nginx 配置 Proxy Protocol](https://chrislea.com/2014/03/20/using-proxy-protocol-nginx/)）透传客户端真实 IP；ALB 原生解析 HTTP/2 与 WebSocket 并自动注入 `X-Forwarded-For`、`X-Forwarded-Proto`、`X-Forwarded-Port`。
  - 原生集成 **AWS WAF**（直接在 ALB 上挂接 WebACL 拦截 SQL 注入、XSS、高频 CC 攻击）与 **Mutual TLS（mTLS，双向 TLS 认证）**，并支持在监听器层完成 **OIDC / Cognito** 登录鉴权，未认证请求直接拦截在应用后端之外。

## 选型替代与锁定风险

- **ALB vs API Gateway**：高吞吐、长连接、微秒/毫秒级稳定内网延迟或已有容器/EC2 微服务的场景优先用 **ALB**（LCU 计费在高 QPS 下显著低于 API Gateway 的按请求数计费）；若需要现成的 API Key 配额限流、Usage Plan、请求体 JSON Schema 校验、SDK 生成或与 AWS 服务直连集成，则选择 **Amazon API Gateway**。
- **ALB vs 自建 Ingress Controller（Nginx / Envoy）**：在 Amazon EKS 中使用 **AWS Load Balancer Controller** 可以直接通过 Kubernetes `Ingress` 资源自动编排 ALB，免去维护边缘代理节点高可用与补丁的负担；但若业务高度依赖复杂正则 URL 重写、Lua 脚本或自定义代理插件，可在 NLB 后端部署 Nginx Ingress / Envoy Gateway。
- **锁定评估**：标准 HTTP/HTTPS/gRPC 反向代理和路径/域名分发可平滑迁移至 Nginx、HAProxy 或其他云厂商的 L7 Load Balancer；但一旦在 ALB Listener 上深度使用 **Lambda 目标**、**Cognito/OIDC 内置鉴权** 或 **AWS WAF 托管规则组**，跨云迁移时需在网关层重建对应鉴权与安全逻辑。

## 实战技巧与最佳实践

- **适配容器动态端口映射（Dynamic Port Mapping）**：在 ECS、EKS 或 Mesos 共享宿主机集群上，多个同类服务容器可能运行在同一台 EC2 的不同随机高端口上。ALB 的 Target Group 允许按「实例 ID + 端口」或直接按容器 ENI IP 注册，从而在一个负载均衡器下以极低成本复用到数十个微服务，避免为每个服务单独购买一个负载均衡器（可省去可观的固定小时费）。
- **启用端到端 HTTP/2 与 gRPC**：历史早期版本中 ALB 仅在客户端至 ALB 侧支持 HTTP/2，后端转发仍回退为 HTTP/1.1。当前版本在创建 Target Group 时可将 `protocol-version` 指定为 `HTTP2` 或 `GRPC`，实现从公网客户端到后端微服务的全链路 HTTP/2 多路复用与 gRPC 健康检查。
- **精细化多权重灰度发布**：单条 ALB 转发规则支持将流量按权重分配给多个 Target Group（如 95% 流量进 `tg-v1`、5% 进 `tg-v2`），并支持开启 **Target Group Stickiness** 保证同一用户在灰度期间稳定命中同一版本。
- **统一在 ALB 层强制 HTTP -> HTTPS 跳转并收紧 TLS 策略**：在 80 端口监听器配置默认 `Redirect` 动作（301 跳转 `https://#{host}:443/#{path}?#{query}`），在 443 端口绑定 `ELBSecurityPolicy-TLS13-1-2-2021-06` 或更新的安全策略，禁用 TLS 1.0/1.1 弱加密套件。
- **用 `X-Forwarded-For` 与防伪造头保护后端**：ALB 会将真实客户端 IP 追加到 `X-Forwarded-For` 末尾，后端取真实 IP 时务必从右向左取 ALB 写入的条目而非轻信客户端伪造的首部；若后端不直接暴露公网，还可通过安全组强制只允许来自 ALB 安全组的流量，或开启 ALB 的 `routing.http.xff_header_processing.mode` 设为 `remove` / `preserve` 按需清洗。

## 常见坑点、配额与计费限制

{{< callout warning "目标组全不健康时的 Fail-Open（故障开放）机制" >}}
当一个 Target Group 中**没有任何一个健康目标（Healthy Target = 0）** 时，ALB 并不会直接返回 503，而是触发 **Fail-Open** 机制，将所有请求继续分发给该目标组内的全部已注册目标。典型踩坑场景：某单实例服务冷启动初始化需要 90 秒，在此期间健康检查持续失败，但外部流量仍会直接打到尚未初始化完成的应用端口上导致异常或脏数据。上线前应确保至少保留健康旧节点，或在应用层就绪前拒绝业务端口监听。
{{< /callout >}}

- **明文 HTTP 不支持 HTTP/2**：客户端到 ALB 的 HTTP/2 仅支持在 **HTTPS 监听器**（通过 ALPN 协商）上开启，不支持明文 `h2c`。
- **仅支持 HTTP/gRPC，不支持纯 TCP 端口转发**：ALB 强制解析 HTTP 报文头；若后端使用自定义二进制 TCP 协议、数据库直连协议或 UDP，必须改用 NLB。
- **健康检查端口配置约束**：Target Group 的健康检查端口要么设为 `traffic-port`（与每个目标自身注册的流量端口一致），要么指定一个全局固定端口（EC2 实例级统一探活端口），**无法**为同一目标组内的不同目标分别指定独立于应用端口之外的差异化健康检查端口。
- **SNI 证书与规则配额**：ALB 原生支持 SNI 多证书托管（自动匹配最精确域名证书），默认每个 ALB 最多绑定 **25 张证书**（不含默认证书，可通过 Service Quotas 申请提高），每个 ALB 默认支持 **100 条监听器规则**（不含默认规则）与 **100 个 Target Group**。多租户 SaaS 若需托管上千个独立客户域名，不应堆砌单 ALB 证书，而应结合 CloudFront + SaaS 证书管理方案。
- **后端 Keep-Alive 超时竞态（偶发 502 Bad Gateway）**：ALB 默认 Idle Timeout 为 **60 秒**。如果后端应用服务器（如 Node.js 默认 5 秒、Gunicorn/Nginx 默认 60 秒）的 HTTP Keep-Alive 超时时间 **小于或等于** ALB 的空闲超时，就可能发生「后端刚关闭连接、ALB 恰好复用了该连接发请求」的竞态，直接引发客户端间歇性收到 `502 Bad Gateway`。生产规则：**后端服务器的 Keep-Alive 超时必须大于 ALB Idle Timeout**（例如 ALB 设为 60 秒，后端设 65–75 秒）。
- **LCU 计费维度**：在 `us-east-1`，ALB 固定小时费约 \$0.0225/小时（约 \$16.43/月），外加按 **LCU（Load Balancer Capacity Unit，\$0.008/LCU-小时）** 计费。LCU 按每小时以下四个维度中的**最大值**计费：25 个新建连接/秒、3,000 个活跃连接/分钟、1 GB/小时处理字节数（Lambda 目标为 0.4 GB/小时）、1,000 条规则评估/秒（前 10 条规则免费）。此外，公网 ALB 每个可用区节点占用的公网 IPv4 地址按 \$0.005/小时 另计，高规则数或高并发短连接接口需关注 LCU 用量。

## 应用示例：典型场景与落地配置

### 适用业务场景

电商或 SaaS 后端通过同一个公网 ALB 承载全站 HTTPS 入口，将 80 端口统一 301 重定向至 443，同时在 443 监听器按路径将 `/api/*` 分发至容器 API 目标组（启用 HTTP/2 端到端转发）、将 `/webhook/*` 路由至无服务器 Lambda 目标组，并按权重将 10% 流量灰度至新版本 API。

### 最小可运行 AWS CLI 配置示例

```bash
export REGION="us-east-1"
export VPC_ID="vpc-0123456789abcdef0"
export PUB_SUBNET_A="subnet-0pub1111aaaa2222"
export PUB_SUBNET_B="subnet-0pub3333bbbb4444"
export ALB_SG_ID="sg-0alb123456789abcd"
export ACM_CERT_ARN="arn:aws:acm:us-east-1:123456789012:certificate/11112222-3333-4444-5555-666677778888"

# 1. 创建多可用区公网 ALB（支持 IPv4/IPv6 双栈）
ALB_ARN=$(aws elbv2 create-load-balancer \
  --region "$REGION" \
  --name "prod-app-alb" \
  --type application \
  --scheme internet-facing \
  --ip-address-type dualstack \
  --subnets "$PUB_SUBNET_A" "$PUB_SUBNET_B" \
  --security-groups "$ALB_SG_ID" \
  --query "LoadBalancers[0].LoadBalancerArn" --output text)

# 2. 创建支持端到端 HTTP/2 的 API Target Group（v1 稳定版与 v2 灰度版）
TG_V1_ARN=$(aws elbv2 create-target-group \
  --region "$REGION" \
  --name "prod-api-v1-tg" \
  --protocol HTTP \
  --protocol-version HTTP2 \
  --port 8080 \
  --vpc-id "$VPC_ID" \
  --target-type ip \
  --health-check-path "/healthz" \
  --matcher HttpCode=200 \
  --query "TargetGroups[0].TargetGroupArn" --output text)

TG_V2_ARN=$(aws elbv2 create-target-group \
  --region "$REGION" \
  --name "prod-api-v2-tg" \
  --protocol HTTP \
  --protocol-version HTTP2 \
  --port 8080 \
  --vpc-id "$VPC_ID" \
  --target-type ip \
  --health-check-path "/healthz" \
  --matcher HttpCode=200 \
  --query "TargetGroups[0].TargetGroupArn" --output text)

# 3. 80 端口监听器：全站 301 重定向到 HTTPS 443
aws elbv2 create-listener \
  --region "$REGION" \
  --load-balancer-arn "$ALB_ARN" \
  --protocol HTTP \
  --port 80 \
  --default-actions '[{
    "Type": "redirect",
    "RedirectConfig": {
      "Protocol": "HTTPS",
      "Port": "443",
      "StatusCode": "HTTP_301"
    }
  }]'

# 4. 443 端口监听器：默认返回 404，防止未授权域名探测
HTTPS_LISTENER_ARN=$(aws elbv2 create-listener \
  --region "$REGION" \
  --load-balancer-arn "$ALB_ARN" \
  --protocol HTTPS \
  --port 443 \
  --ssl-policy ELBSecurityPolicy-TLS13-1-2-2021-06 \
  --certificates CertificateArn="$ACM_CERT_ARN" \
  --default-actions '[{
    "Type": "fixed-response",
    "FixedResponseConfig": {
      "StatusCode": "404",
      "ContentType": "text/plain",
      "MessageBody": "Not Found"
    }
  }]' \
  --query "Listeners[0].ListenerArn" --output text)

# 5. 添加七层规则：匹配 api.example.com 且路径为 /api/*，按 90/10 权重转发至 v1 与 v2
aws elbv2 create-rule \
  --region "$REGION" \
  --listener-arn "$HTTPS_LISTENER_ARN" \
  --priority 10 \
  --conditions \
    'Field=host-header,HostHeaderConfig={Values=["api.example.com"]}' \
    'Field=path-pattern,PathPatternConfig={Values=["/api/*"]}' \
  --actions "[{
    \"Type\": \"forward\",
    \"ForwardConfig\": {
      \"TargetGroups\": [
        {\"TargetGroupArn\": \"${TG_V1_ARN}\", \"Weight\": 90},
        {\"TargetGroupArn\": \"${TG_V2_ARN}\", \"Weight\": 10}
      ],
      \"TargetGroupStickinessConfig\": {\"Enabled\": true, \"DurationSeconds\": 300}
    }
  }]"
```
