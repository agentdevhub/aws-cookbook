---
title: Classic Load Balancer（CLB 遗留负载均衡器）
weight: 50
---

## 基础概念与核心机制

- **官方文档**：[CLB 用户指南](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/introduction.html) ∙ [ELB 迁移指南](https://docs.aws.amazon.com/elasticloadbalancing/latest/userguide/migrate-classic-load-balancer.html) ∙ [FAQ](https://aws.amazon.com/elasticloadbalancing/faqs/) ∙ [定价说明](https://aws.amazon.com/elasticloadbalancing/pricing/) ∙ [ELB 经典最佳实践](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/elb-backend-instances.html)

{{< callout warning "遗留一代服务（Legacy）：严禁新建，请迁移至 ALB 或 NLB" >}}
**Classic Load Balancer（CLB）** 是 AWS 于 2009 年推出的第一代负载均衡器（早期直接称作 ELB），自 2022 年起已正式归类为**上一代遗留服务**（随着 EC2-Classic 在 2023 年 8 月彻底退役，CLB 不再获得新特性更新）。所有新业务必须直接选用 **ALB**（HTTP/HTTPS/gRPC）或 **NLB**（TCP/TLS/UDP）；存量 CLB 应尽快通过 AWS 控制台内置的 **Load Balancer Migration Wizard** 或 CLI/IaC 迁移至 ALB/NLB，以获得更低的单位流量成本、SNI 多证书、HTTP/2、WAF 集成以及容器动态端口支持。
{{< /callout >}}

- **核心能力范围**：CLB 由 AWS 托管并自动扩展，同时提供基础的四层（TCP/SSL）与七层（HTTP/HTTPS）流量分发。它直接绑定 EC2 实例（无 Target Group 抽象），支持基础健康检查、基于 Cookie 的会话粘性（Stickiness）以及单证书 SSL/TLS 终止。
- **与现代 ELB 的本质差异**：CLB 无法按 URL 路径或 Host 域名分发流量，无法路由到同一 EC2 实例上的多个动态端口，也不支持绑定 AWS WAF、Lambda 目标或跨区域/本地 IP 目标。

## 选型替代与锁定风险

- **标准替代映射**：
  - 原 CLB 使用 **HTTP/HTTPS 监听器**：迁移至 **Application Load Balancer（ALB）**，可获得路径/域名路由、HTTP/2、WebSocket 原生支持、SNI 多证书、AWS WAF 集成与内置 301 重定向。
  - 原 CLB 使用 **TCP/SSL 监听器**（需透传源 IP、非 HTTP 协议或固定静态公网 IP）：迁移至 **Network Load Balancer（NLB）**。
- **锁定评估**：CLB 本身协议极其朴素，迁往 ALB/NLB 或自建 HAProxy/Nginx 均无协议层障碍；实际迁移中真正的风险点在于旧系统对 CLB 特有行为的隐式依赖（例如旧客户端硬编码了弱 TLS 密码套件，或后端应用依赖 CLB 的 Proxy Protocol v1 头）。

## 实战技巧与最佳实践

- **必须阅读的官方调优基线**：若仍需短期维护存量高负载 CLB，应重点核查官方 [ELB 最佳实践与故障排查文档](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/ts-elb-error-message.html)，特别是连接排空（Connection Draining）、空闲超时、Surge Queue 监控与大促预热流程。
- **按需启用 Connection Draining**：上线或缩容 EC2 前，确保已开启 Connection Draining（默认 300 秒），防止正在处理中的 HTTP 请求在实例注销瞬间被硬切断。
- **监控 `SurgeQueueLength` 与 `SpilloverCount`**：CLB 内部维护最大长度为 1,024 的请求缓冲队列（Surge Queue）。当后端处理变慢或 CLB 自身来不及扩容时，队列溢出产生 `SpilloverCount > 0`，CLB 会直接向客户端返回 `503 Service Unavailable`。应对这两个指标配置严格告警，在预期流量激增前务必提前发起 **Pre-warming（预热）**（逐步放量压测或联系 AWS Support 预扩容）。
- **对齐 Idle Timeout 与后端 Keep-Alive**：CLB 默认空闲连接超时为 **60 秒**。为避免长耗时接口被提前断开（返回 `504 Gateway Timeout`）或偶发 502，需按业务最慢响应时间合理调大 CLB Idle Timeout，并确保后端 Nginx/Apache/应用服务器的 Keep-Alive 超时略大于 CLB 设置。
- **Apex 根域名绑定**：历史上无法将 CLB 绑定到根域名（如 `example.com`），因为 DNS 规范禁止根域名使用 CNAME 记录。在 Route 53 中直接创建指向 CLB 的 **Alias（A 记录）** 即可无痛解决。

## 常见坑点、配额与计费限制

- **默认关闭跨可用区负载均衡（Cross-Zone Load Balancing）导致 503**：这是维护存量 CLB 最经典的故障源。在 EC2-VPC 中，CLB 默认拒绝将 AZ-A 的负载均衡节点收到的流量转发给 AZ-B 的健康后端实例。一旦某可用区内的最后一台后端实例宕机或处于维护状态，即使其他可用区仍有充足健康节点，打到该 AZ 负载均衡节点的请求也会直接返回 [HTTP 503 错误](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/ts-elb-error-message.html#ts-elb-errorcodes-http503)。只要不是每 AZ 都常驻 2 台以上高冗余节点，就**必须**手动 [开启跨可用区负载均衡](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/enable-disable-crosszone-lb.html#enable-cross-zone)。
- **不支持复杂路由规则**：CLB 不支持类似 HAProxy 或 ALB 的基于路径、域名或正则表达式的规则路由，复杂七层分发在 CLB 时代只能全量转发到后端 Nginx/HAProxy 层再做二次路由。
- **后端 HTTP Keep-Alive 导致多客户端复用同一条内部 TCP 连接**：CLB 在面向后端实例的一侧启用 [HTTP Keep-Alive](https://en.wikipedia.org/wiki/HTTP_persistent_connection)。这意味着来自外部不同客户端、各自建立独立公网 TCP 连接的多个 HTTP 请求，可能被 CLB 复用到通往同一台后端服务器的**同一条内部 TCP 连接**上。**绝对不要在应用代码中假设同一条后端 TCP 连接上的连续请求来自同一个用户或同一个客户端 IP！**
- **同子网内流量也会经过 NACL 检查**：同一子网内两台 EC2 之间的流量不会触发 Subnet Network ACL 评估，但 **CLB 与同子网后端 EC2 之间的流量会强制经过 [Network ACL](https://docs.aws.amazon.com/vpc/latest/userguide/vpc-network-acls.html) 规则校验**。若移除了默认的全放行规则，必须在子网 NACL 中显式放行监听器端口、健康检查端口以及回程临时端口（1024–65535），否则健康检查将全部失败。
- **VPC 中的 CLB 不支持 IPv6**：早期仅在已退役的 EC2-Classic 中通过 [`dualstack.` 前缀域名](https://docs.aws.amazon.com/elasticloadbalancing/latest/classic/elb-internet-facing-load-balancers.html#internet-facing-ip-addresses) 支持 IPv4/IPv6 双栈；部署在 VPC 中的 CLB 始终不支持 IPv6。需要 IPv6 必须迁移至 ALB 或 NLB。
- **计费差异**：CLB 在 `us-east-1` 收费约 \$0.025/小时 外加 \$0.008/GB 流量处理费（另加每个公网节点 IPv4 的 \$0.005/小时），在中等及以上流量场景下通常比 ALB 更贵且功能远不如 ALB。

## 应用示例：典型场景与落地配置

### 适用业务场景

运维团队需要将线上存量 HTTP/HTTPS Classic Load Balancer（`legacy-web-clb`）零停机平滑迁移至 Application Load Balancer（`prod-web-alb`），在保留原有后端 EC2 实例并校验健康状态后，通过 Route 53 加权切换完成割接。

### 最小可运行 AWS CLI 配置示例

```bash
export REGION="us-east-1"
export OLD_CLB_NAME="legacy-web-clb"

# 1. 导出存量 CLB 的子网、安全组、后端实例与健康检查配置，核对迁移清单
aws elb describe-load-balancers \
  --region "$REGION" \
  --load-balancer-names "$OLD_CLB_NAME" \
  --query "LoadBalancerDescriptions[0].{VPC:VPCId,Subnets:Subnets,SGs:SecurityGroups,Instances:Instances[*].InstanceId,Listeners:ListenerDescriptions[*].Listener,HealthCheck:HealthCheck}"

# 2. 按导出信息创建等价的 ALB（填入上一步输出的 Subnets 和 SecurityGroups）
ALB_ARN=$(aws elbv2 create-load-balancer \
  --region "$REGION" \
  --name "prod-web-alb" \
  --type application \
  --scheme internet-facing \
  --subnets subnet-0pub1111aaaa2222 subnet-0pub3333bbbb4444 \
  --security-groups sg-0alb123456789abcd \
  --query "LoadBalancers[0].LoadBalancerArn" --output text)

# 3. 创建 Target Group 并同时注册原有后端 EC2（同一 EC2 可临时同时挂在 CLB 与 ALB 下实现无缝割接）
TG_ARN=$(aws elbv2 create-target-group \
  --region "$REGION" \
  --name "prod-web-migrated-tg" \
  --protocol HTTP \
  --port 8080 \
  --vpc-id vpc-0123456789abcdef0 \
  --target-type instance \
  --health-check-path "/health" \
  --query "TargetGroups[0].TargetGroupArn" --output text)

aws elbv2 register-targets \
  --region "$REGION" \
  --target-group-arn "$TG_ARN" \
  --targets Id=i-01111111111111111 Id=i-02222222222222222

# 4. 创建 HTTPS 监听器并确认所有目标健康后，再将 Route 53 Alias 权重逐步从 CLB 切至 ALB
aws elbv2 create-listener \
  --region "$REGION" \
  --load-balancer-arn "$ALB_ARN" \
  --protocol HTTPS \
  --port 443 \
  --ssl-policy ELBSecurityPolicy-TLS13-1-2-2021-06 \
  --certificates CertificateArn="arn:aws:acm:us-east-1:123456789012:certificate/11112222-3333-4444-5555-666677778888" \
  --default-actions Type=forward,TargetGroupArn="$TG_ARN"

# 5. 检查新 ALB 目标全部 healthy 后再修改 DNS，并观察旧 CLB 请求数归零 24 小时后再删除旧 CLB
aws elbv2 describe-target-health \
  --region "$REGION" \
  --target-group-arn "$TG_ARN" \
  --query "TargetHealthDescriptions[*].[Target.Id,TargetHealth.State]" \
  --output table
```
