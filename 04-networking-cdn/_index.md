---
title: 网络架构与内容分发服务
weight: 40
part_id: part-foundation
---

## 本章定位与 AWS 网络分层视图

AWS 的网络体系按流量边界自内向外可分为四个层次：

1. **虚拟私有网络层（VPC 与 PrivateLink）**：定义逻辑隔离的 IPv4/IPv6 地址空间、公私子网划分、路由表、NAT 出网通道以及无状态/有状态防火墙（NACL 与 Security Group），并通过 Gateway Endpoint 与 AWS PrivateLink 让内部流量沿 AWS 骨干网直连托管服务，避免绕行公网。
2. **公网地址与流量分发层（EIP、ALB、NLB、GWLB、CLB）**：管理静态公网 IPv4 出口（Elastic IP），并在四层（TCP/UDP/TLS）与七层（HTTP/HTTPS/gRPC/WebSocket）完成健康检查、TLS 卸载、多可用区负载均衡与微服务路由。
3. **全球边缘解析与内容加速层（Route 53、CloudFront）**：在权威 DNS 层提供基于延迟、地理位置、权重与健康检查的全球流量调度，并在全球边缘节点完成静态资源缓存、动态 API 加速、HTTP/3 终止与边缘轻量计算（CloudFront Functions / Lambda@Edge）。
4. **混合云物理互联层（Direct Connect）**：通过 1 Gbps 至 100 Gbps 物理光纤专线、BGP 动态路由以及 Direct Connect Gateway / Transit Gateway，将本地 IDC 数据中心低延迟、稳定带宽地接入多账户、多区域 AWS VPC。

{{< figure src="arch-edge-cdn-elb.svg" caption="全球边缘加速与四/七层负载均衡联动架构（Route 53 + ACM + CloudFront + S3 OAC + ALB/NLB）" >}}

上图展示了典型的生产公网入口联动路径：

- **解析与证书**：全球终端用户先经 Amazon Route 53 按延迟或健康状态解析域名；Amazon CloudFront 绑定签发于 `us-east-1` 的 AWS Certificate Manager（ACM）证书完成边缘 HTTPS 终止。
- **静动态分流**：CloudFront 按路径规则将 `/static/*` 请求通过 Origin Access Control（OAC）签名后私有回源至 Amazon S3，将 `/api/*` 动态请求回源至 VPC 内的 Application Load Balancer（ALB），再由 ALB 按规则与跨可用区策略转发至 Target Group A 中的多可用区 Web/API 节点。
- **四层直连入口**：需要固定静态公网 IP、超低延迟或非 HTTP 长连接（如 MQTT、游戏服、专有 TCP/TLS 协议）的流量绕过 CDN，直接连接 Network Load Balancer（NLB），保留客户端源 IP 并跨可用区分发至 Target Group B 中的容器或 EC2 节点。

## 阅读顺序与服务索引

建议先掌握 `VPC` 拓扑隔离与公网 IPv4 计费变化，再按「负载均衡（ELB/ALB/CLB）-> 权威 DNS（Route 53）-> 全球加速（CloudFront）-> 混合云专线（Direct Connect）」的顺序阅读本章 8 个核心服务。
