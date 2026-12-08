---
title: Elastic Load Balancing（负载均衡总览与 NLB/GWLB）
weight: 30
---

## 基础概念与核心机制

- **官方文档**：[ELB 主页](https://aws.amazon.com/elasticloadbalancing/) ∙ [NLB 用户指南](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/introduction.html) ∙ [GWLB 用户指南](https://docs.aws.amazon.com/elasticloadbalancing/latest/gateway/introduction.html) ∙ [ELB 选型对比](https://aws.amazon.com/elasticloadbalancing/features/) ∙ [ELB 定价](https://aws.amazon.com/elasticloadbalancing/pricing/) ∙ [NLB 排障文档](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/load-balancer-troubleshooting.html#target-not-in-service)
- **Elastic Load Balancing（ELB）** 是 AWS 托管负载均衡产品家族的总称。2016 年 ALB 推出之前，「ELB」特指如今的 Classic Load Balancer（CLB），因此阅读 2016 年前的文档、脚本或博客时，看到 ELB 往往指的是 CLB。
- 截至 2026 年，ELB 家族包含四类产品，按演进时间分别为：**CLB**（2009，遗留一代，仅支持旧版 HTTP/TCP）、**ALB**（2016，七层应用层 HTTP/HTTPS/gRPC/WebSocket）、**NLB**（2017，四层传输层 TCP/UDP/TLS 超低延迟）与 **GWLB**（2020，三层网络层 GENEVE 封装，专用于透明串接第三方防火墙/IDS/IPS 安全设备）。

{{< table title="AWS 四类 Elastic Load Balancer 核心能力对比" >}}
| 维度 | ALB（Application） | NLB（Network） | GWLB（Gateway） | CLB（Classic，遗留） |
|---|---|---|---|---|
| 工作层与协议 | L7：HTTP、HTTPS、HTTP/2、gRPC、WebSocket | L4：TCP、UDP、TCP_UDP、TLS | L3/L4：IP 数据包（6081 端口 GENEVE 封装） | L4/L7：HTTP、HTTPS、TCP、SSL |
| 静态公网 IP | 无（动态 DNS 池，需配 Global Accelerator 固定 IP） | **原生支持**（每 AZ 可绑定 1 个 EIP） | 不面向公网，经 GWLB Endpoint 注入 | 无（动态 DNS 池） |
| 源 IP 保留 | 通过 `X-Forwarded-For` 请求头传递 | **原生保留客户端源 IP**（实例/ALB 目标）或 Proxy Protocol v2 | 保持原始 IP 头透传 | HTTP 用 `X-Forwarded-For`；TCP 用 Proxy Protocol |
| 路由与目标类型 | 丰富 L7 规则；目标支持 Instance、IP、Lambda | 单端口/多端口转发；目标支持 Instance、IP、ALB | 转发至安全设备机群（Instance、IP） | 无规则路由；仅支持 EC2 实例单端口映射 |
| 安全组支持 | 原生支持 | 支持（2023 年 8 月起新增，创建时可绑定） | 由安全设备自身控制 | 原生支持 |
| 跨 AZ 负载均衡默认状态 | 默认开启（且免跨 AZ 流量费） | 默认关闭（开启后按标准跨 AZ 流量计费） | 默认关闭 | 默认关闭（EC2-VPC 强烈建议手动开启） |
| 性能与预热 | 渐进扩容，极端突发需提前预热或配置最小容量 | 每秒数百万请求、微秒级延迟、抗瞬时脉冲 | 弹性扩展安全检测集群 | 扩容较慢，大促前需提工单预热 |
| 计费模型 | 小时费 + LCU | 小时费 + NLCU | 小时费 + GLCU | 小时费 + 按 GB 流量费 |
{{< /table >}}

### Network Load Balancer（NLB）核心机制

- **四层透传与极速扩展**：NLB 基于 AWS Hyperplane 分布式网络平面构建，直接处理 TCP、UDP、TCP_UDP 与 TLS 流量，无需像 L7 代理那样完整解析 HTTP 报文，因此具备微秒级延迟并能无预热承接突发洪峰流量。
- **多端口与容器/混合云目标**：NLB 支持同一 IP 注册多个端口（适配 ECS/EKS 动态端口调度），也支持按 RFC 1918 私有 IP 地址注册目标（可将流量路由至经 VPN 或 Direct Connect 接入的本地机房服务器），还支持将 **ALB 直接注册为 NLB 的目标**（实现「静态公网 IP + 七层规则路由」组合，但通常更推荐 AWS Global Accelerator + ALB 以避免双层负载均衡运维复杂度）。
- **TLS 卸载与透传**：NLB 既可以直接做四层 TLS 透传（端到端加密直到后端服务器），也可以在 NLB 侧绑定 ACM 证书做 TLS 终止（支持 SNI 多证书和 ALPN 策略），减轻后端加解密开销。
- **跨可用区负载均衡与注销排空（Deregistration Delay）**：NLB 默认关闭 Cross-Zone Load Balancing，即每个 AZ 的 NLB 节点只把流量发给同 AZ 目标，可节省跨 AZ 流量费但要求各 AZ 后端容量均衡；当实例下线或滚动部署时，Target Group 的 **Deregistration Delay**（默认 300 秒）会停止派发新连接并等待存量连接优雅关闭，长连接场景需结合 `deregistration_delay.connection_termination.enabled` 参数按需配置。

### Gateway Load Balancer（GWLB）核心机制

- **安全设备透明串联**：GWLB 运行在 OSI 第三层网络网关与第四层负载均衡之间，采用 **GENEVE 协议（UDP 6081 端口）** 封装并转发原始 IP 数据包至后端第三方虚拟安全设备（如 Palo Alto、Fortinet、Check Point 防火墙或自建 Suricata IDS/IPS），检测放行后再原路返回。通过 **GWLB Endpoint**（基于 PrivateLink）可将单个集中式安全检查 VPC 的检测能力共享给数十个业务 VPC，实现流量单点必经（Bump-in-the-Wire）与安全集群自动扩缩容。

## 选型替代与锁定风险

- **选型原则**：HTTP/HTTPS/gRPC/WebSocket 业务无条件首选 **ALB**；非 HTTP 协议（MQTT、数据库代理、游戏长连接、UDP）、需要固定静态公网 IP 或超低延迟抗突发脉冲首选 **NLB**；合规集中出入口深度包检测（DPI）选 **GWLB**；**CLB** 仅维持历史存量，严禁新建。
- **哪怕只有单台实例也应前置负载均衡器**：即便当前架构简单到只有一台应用服务器，在前面放置 ALB/NLB 也极具工程价值：滚动升级或故障替换时只需切换 Target Group 成员而无需忍受 DNS TTL 传播延迟，同时能免费接入 ACM 托管证书实现自动续期 TLS 终止。
- **替代方案与锁定评估**：自建方案可在 EC2 上运行 HAProxy、Nginx、Envoy 或 Keepalived+LVS，换取更高的路由规则自由度与零云厂商绑定，但需要自行承担多可用区高可用切换、实例打补丁、DDoS 承压以及随业务增长手工扩缩代理层的运维成本。ELB 的标准 HTTP/TCP 转发本身锁定风险极低，真正带来耦合的是 ALB 的 OIDC 认证、Cognito 集成、WAF 绑定或 GWLB 专属架构。

## 实战技巧与最佳实践

- **蓝绿与金丝雀发布的经典切流模式**：部署新版本时，起一套运行最新版本的目标集群并挂入负载均衡器（或通过 ALB 加权 Target Group 灰度分流），保留旧集群运行 1 至 2 小时；若监控发现异常可秒级切回旧目标组，确认稳定后再销毁旧集群。
- **小心调优健康检查（Health Check）参数**：切忌将不健康阈值设置得过于激进（例如短周期、单次失败即摘除）而恢复阈值设置得过于保守。若后端偶发 GC 抖动导致全部节点被摘除，且绑定了 Auto Scaling 依据 ELB 健康检查自动终止实例，可能引发雪崩式全体重建与分钟级服务中断。
- **利用 ACM 替代传统 IAM Server Certificate**：旧式做法将证书上传至 IAM 并在轮换时不得不更新所有监听器的 ARN。若遗留系统仍在使用 IAM 服务器证书，可按如下四步无 ARN 变更完成轮换：
  1. 用新名称上传新的 IAM 证书（如 `fuzzy.com.new`）；
  2. 将现有证书重命名（如 `fuzzy.com` 改为 `fuzzy.com.expired`）；
  3. 将新证书重命名为原名称（`fuzzy.com.new` 改为 `fuzzy.com`）；
  4. 触发监听器刷新（ALB 调用 `modify-listener` 传入原配置；CLB 调用 `create-load-balancer-listeners` 传入原配置）。
  现代生产环境应直接迁移至 **AWS Certificate Manager（ACM）**，实现自动签发与无感续期。
- **启用 NLB 安全组收紧入口访问**：早期 NLB 不支持绑定安全组，所有源 IP 限制都必须下沉到后端 EC2 安全组完成。自 2023 年 8 月起 NLB 已原生支持在创建时关联 Security Group，面向公网或合作伙伴的 NLB 应在负载均衡器入口层直接拦截非法流量。

## 常见坑点、配额与计费限制

{{< callout warning "动态 IP 漂移与客户端 DNS 长期缓存陷阱" >}}
ALB 与 CLB 底层是由多台软件负载均衡节点组成的集群，通过 DNS 轮询暴露给外部，**没有固定外部 IP**，其节点 IP 随流量自动扩缩容而动态增减（落在 [AWS IP 地址段](https://docs.aws.amazon.com/vpc/latest/userguide/aws-ip-ranges.html) 内）。严禁手工 `nslookup` 出负载均衡器 IP 后写死到 DNS A 记录或客户端配置中！同时务必检查存在 DNS 永久缓存习惯的客户端：
- **Java JVM**：`InetAddress` 历史上默认长期缓存解析结果，必须显式将 `networkaddress.cache.ttl` 调短（如 30–60 秒），详见 [AWS Java SDK JVM TTL 指南](https://docs.aws.amazon.com/sdk-for-java/latest/developer-guide/jvm-ttl-dns.html) 与 [Java InetAddress 文档](https://docs.oracle.com/javase/8/docs/api/java/net/InetAddress.html)。
- **Nginx 反向代理**：Nginx 默认仅在启动时解析一次 `proxy_pass` 中的上游域名（见 [Nginx DNS 解析行为分析](https://www.jethrocarr.com/2013/11/02/nginx-reverse-proxies-and-dns-resolution/)），转发至 ALB 时必须配置 `resolver` 并使用变量形式动态重解析（参考 [Nginx 动态上游配置](https://tenzer.dk/nginx-with-dynamic-upstreams/)）。
- **IP 回收串流量风险**：负载均衡器缩容释放的公网 IP 可能在极短冷却期后分配给其他 AWS 客户。若客户端缓存了旧 IP 且未启用 HTTPS 证书校验，请求可能被送到完全无关的第三方服务；同理，后端服务日志中偶尔出现莫名其妙的陌生域名请求，往往正是其他公司陈旧客户端缓存了已被回收的旧 IP。
{{< /callout >}}

- **ALB/CLB 扩容滞后与预热（Pre-warming）**：ALB 与 CLB 虽能扩展到极高吞吐，但并非瞬时完成扩容，面对秒杀、大促等突发性流量脉冲可能出现短暂 503/超时。传统方式是通过逐步加压或提工单联系 AWS Support 预热（见 [ELB 最佳实践](https://docs.aws.amazon.com/elasticloadbalancing/latest/application/load-balancer-capacity-reservation.html)）；2024 年底起 ALB/NLB 新增了自助 **Minimum Capacity Units（最小容量预留）** 功能，可在大促前通过 API 自行提前锁定底盘容量，活动后按需释放。
- **NLB 跨 VPC Peering 与实例代际的历史限制**：早期通过 VPC Peering（同 Region）或 AWS Site-to-Site VPN 访问另一 VPC 内的 NLB 时，若客户端 EC2 运行在老一代 Xen 实例（非 Nitro 架构如 C5、M5、i3.metal 等），会遇到连接不通的问题（详见 [NLB 排障指南](https://docs.aws.amazon.com/elasticloadbalancing/latest/network/load-balancer-troubleshooting.html#target-not-in-service)）。现代 Nitro 架构实例（如 m6i/c6i/m7g/c7g 等）已全面解决该限制；若涉及同实例既作 NLB 目标又作为 NLB 客户端访问自身（Hairpinning），需注意关闭源 IP 保留或改用 IP 类型目标避免回环丢包。
- **CLB 不支持 SNI**：Classic Load Balancer 的 HTTPS 监听器不支持 Server Name Indication（SNI），每个 CLB 仅能绑定一张证书（历史上只能靠多域名 SAN 证书或改用 TCP 透传到后端 Nginx 终止 SSL 变通）。现代多域名场景直接采用 ALB 或 NLB TLS 监听器。
- **区域默认配额**：ALB、NLB、CLB、GWLB 的区域默认配额各自独立计算（每 Region 默认通常为 50 个，早期 2017 年为 20 个）。ALB 和 CLB 申请提额较为顺畅，NLB 历史上审批相对严格（受底层静态 IP 与容量规划约束），多租户架构应尽量复用负载均衡器，避免为每个微服务各建一个独立 NLB。

## 应用示例：典型场景与落地配置

### 适用业务场景

物联网平台或金融专线接入服务需要对外暴露 **2 个固定静态公网 IP** 供外部网关加白名单，同时以微秒级延迟将高并发 TCP/TLS 8883（MQTT over TLS）长连接分发至多可用区容器集群，并保留真实客户端 IP 进行审计。

### 最小可运行 AWS CLI 配置示例

```bash
export REGION="us-east-1"
export VPC_ID="vpc-0123456789abcdef0"
export PUB_SUBNET_A="subnet-0pub1111aaaa2222"
export PUB_SUBNET_B="subnet-0pub3333bbbb4444"
export EIP_ALLOC_A="eipalloc-0aaa1111bbbb2222"
export EIP_ALLOC_B="eipalloc-0ccc3333dddd4444"
export NLB_SG_ID="sg-0nlb123456789abcd"
export ACM_CERT_ARN="arn:aws:acm:us-east-1:123456789012:certificate/11112222-3333-4444-5555-666677778888"

# 1. 创建绑定固定 EIP 与安全组的互联网面向 NLB
NLB_ARN=$(aws elbv2 create-load-balancer \
  --region "$REGION" \
  --name "prod-mqtt-nlb" \
  --type network \
  --scheme internet-facing \
  --security-groups "$NLB_SG_ID" \
  --subnet-mappings \
    "SubnetId=${PUB_SUBNET_A},AllocationId=${EIP_ALLOC_A}" \
    "SubnetId=${PUB_SUBNET_B},AllocationId=${EIP_ALLOC_B}" \
  --query "LoadBalancers[0].LoadBalancerArn" --output text)

# 2. 按需开启跨可用区负载均衡（生产若各 AZ 节点数量不均时建议开启）
aws elbv2 modify-load-balancer-attributes \
  --region "$REGION" \
  --load-balancer-arn "$NLB_ARN" \
  --attributes Key=load_balancing.cross_zone.enabled,Value=true

# 3. 创建 TCP Target Group（按 IP 注册 ECS Fargate 任务，设置 60 秒优雅排空并开启源 IP 保留）
TG_ARN=$(aws elbv2 create-target-group \
  --region "$REGION" \
  --name "prod-mqtt-broker-tg" \
  --protocol TCP \
  --port 1883 \
  --vpc-id "$VPC_ID" \
  --target-type ip \
  --health-check-protocol TCP \
  --health-check-interval-seconds 10 \
  --healthy-threshold-count 2 \
  --unhealthy-threshold-count 2 \
  --query "TargetGroups[0].TargetGroupArn" --output text)

aws elbv2 modify-target-group-attributes \
  --region "$REGION" \
  --target-group-arn "$TG_ARN" \
  --attributes \
    Key=deregistration_delay.timeout_seconds,Value=60 \
    Key=deregistration_delay.connection_termination.enabled,Value=true \
    Key=preserve_client_ip.enabled,Value=true

# 4. 创建 TLS 8883 监听器，在 NLB 侧卸载 TLS 1.3 并转发至后端 TCP 1883
aws elbv2 create-listener \
  --region "$REGION" \
  --load-balancer-arn "$NLB_ARN" \
  --protocol TLS \
  --port 8883 \
  --ssl-policy ELBSecurityPolicy-TLS13-1-2-2021-06 \
  --certificates CertificateArn="$ACM_CERT_ARN" \
  --default-actions Type=forward,TargetGroupArn="$TG_ARN"
```
