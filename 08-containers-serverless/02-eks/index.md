---
title: Amazon EKS（托管 Kubernetes 服务）
weight: 20
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/eks/) · [用户指南](https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html) · [常见问题（FAQ）](https://aws.amazon.com/eks/faq/) · [定价页面](https://aws.amazon.com/eks/pricing/)
- **服务定位**：Amazon EKS（Elastic Kubernetes Service，于 2018 年 6 月正式发布）提供通过 CNCF 一致性认证的托管 Kubernetes 控制平面（API Server、`etcd`、Controller Manager 与 Scheduler）。AWS 在单个 Region 的多个可用区内部署并维护高可用控制平面，自动执行故障替换与补丁修补，用户专注于数据平面工作节点与 Kubernetes 资源编排。EKS 并非用来取代 ECS，而是满足主流 Kubernetes 生态与多云标准化需求。
- **集群认证与 `kubectl` 访问**：
  - EKS 通过 `kubectl` 与 kubeconfig 文件管理集群，原生集成 AWS IAM 进行身份认证。使用 `aws eks update-kubeconfig` 可自动生成 kubeconfig 配置文件（详见 [Creating or updating a kubeconfig file](https://docs.aws.amazon.com/eks/latest/userguide/create-kubeconfig.html)）。
  - AWS CLI 内置 `aws eks get-token` 子命令动态签发短期认证令牌（[2019 年简化认证公告](https://aws.amazon.com/about-aws/whats-new/2019/05/amazon-eks-simplifies-kubernetes-cluster-authentication/)），取代了早期必须手动安装第三方插件 [aws-iam-authenticator](https://github.com/kubernetes-sigs/aws-iam-authenticator)（前身为 `heptio-authenticator-aws`）的繁琐步骤。
  - 在权限授权侧，现代 EKS 推荐使用 **Access Entries（访问条目）API** 管理 IAM 主体与 Kubernetes RBAC 权限映射，替代容易因格式错误导致锁死集群的 `aws-auth` ConfigMap。
- **数据平面计算模式演进**：早期版本的 EKS 默认不自动创建 EC2 节点，必须通过 CloudFormation 或手动配置自管理节点组（Self-managed Nodes）。如今 EKS 提供四种数据平面形态：
  1. **EKS Auto Mode（全托管计算模式，2024 年底发布）**：AWS 自动接管计算节点供给、基于 Karpenter 的实时装箱扩缩容、节点 OS 安全补丁（最长 21 天自动轮转）、VPC 网络、EBS 存储卷与 ALB 负载均衡器，显著降低生产集群运维负担。
  2. **Karpenter（开源高性能节点自动供给器）**：直接监听处于 `Pending` 状态的 Pod 资源需求，绕过 EC2 Auto Scaling Group 的慢速链路，在数十秒内直接调用 EC2 Fleet API 拉起最契合规格的 On-Demand 或 Spot 实例，并在负载下降时自动整合（Consolidation）闲置节点以节约成本。
  3. **Managed Node Groups（托管节点组）**：由 AWS 自动管理 EC2 Auto Scaling Group 与优化版 EKS AMI 的生命周期与滚动升级。
  4. **AWS Fargate for EKS**：针对无服务器 Pod 负载，通过 Fargate Profile 将指定 Namespace 与 Label 的 Pod 直接调度至 Fargate，无需管理节点。
- **工作负载权限注入（EKS Pod Identity）**：
  - 传统的 **IRSA（IAM Roles for Service Accounts）** 需要为每个集群创建 OIDC Provider，并在 IAM Role 信任策略中逐一绑定集群 OIDC URL 与 ServiceAccount，跨多集群复用极其繁琐。
  - **EKS Pod Identity**（[官方文档](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html)）通过在节点运行 Pod Identity Agent 插件，直接以 `pods.eks.amazonaws.com` 作为 IAM 信任主体，并在 EKS API 中建立 `Pod Identity Association`，一套 IAM Role 信任策略即可跨多个 EKS 集群安全复用。
- **网络与负载均衡**：
  - **Amazon VPC CNI**：EKS 默认网络插件，为每个 Pod 直接分配 VPC 原生 IP 地址，避免 Overlay 封装开销。支持通过 **AWS Load Balancer Controller** 将 Kubernetes `Ingress` 自动映射为 ALB（支持 IP Target 直连 Pod），将 `Service (LoadBalancer)` 映射为 NLB。
  - **网络策略（Network Policies）**：Amazon VPC CNI 现已内置基于 eBPF 的原生 Kubernetes NetworkPolicy 执行引擎；同时仍支持集成 Tigera [Calico](https://docs.aws.amazon.com/eks/latest/userguide/calico.html) 或 Cilium 实现高级跨集群网络隔离与安全观测。

## 选型替代与锁定风险

- **[Amazon ECS](../01-ecs/)**：AWS 原生容器编排平台，零控制平面费用且架构简单。如果团队此前未使用过 Kubernetes，且没有多云部署诉求，优先评估 ECS 往往能大幅降低人力与维护成本。
- **其他云托管 Kubernetes**：标准 [Kubernetes](https://kubernetes.io/) API 具备良好可移植性，可平滑迁移至 [Google Cloud GKE](https://cloud.google.com/kubernetes-engine)、[Azure AKS](https://azure.microsoft.com/en-us/services/kubernetes-service/)、[DigitalOcean Kubernetes](https://www.digitalocean.com/products/kubernetes/) 或自建集群。
- **[HashiCorp Nomad](https://www.nomadproject.io/)**：轻量级多形态调度器，与 Consul、Vault 深度整合。
- **锁定风险点**：标准 Deployment、StatefulSet、ConfigMap 等 K8s 清单高度可移植，但围绕集群的周边控制器（如 AWS Load Balancer Controller 的特定 Annotation、EKS Pod Identity 绑定、Karpenter `EC2NodeClass`、EBS/EFS CSI 驱动参数）具有明显 AWS 特征，跨云迁移时需抽象在 Helm Chart 或 GitOps 环境覆盖层中。

## 实战技巧与最佳实践

- **多集群上下文管理**：可通过维护独立的 kubeconfig 文件（借助 `KUBECONFIG` 环境变量）或在同一 kubeconfig 中切换 `context` 来管理开发、预发与生产多套 EKS 集群；使用 `kubectx` / `kubens` 可有效减少误操作生产集群的风险。
- **VPC IP 地址枯竭治理**：由于 VPC CNI 直接从子网给 Pod 分配私网 IP，高密度微服务集群极易耗尽子网 IP。生产环境应综合采用三项策略：
  1. 开启 **VPC CNI Prefix Delegation（IPv4 前缀委派）**：每张 ENI 分配 `/28`（16 个 IP）前缀块而非单个辅 IP，大幅提高单节点 Pod 密度上限。
  2. 为 Pod 分配 **RFC 6598 扩展 CIDR（如 `100.64.0.0/10`）** 配合自定义网络（Custom Networking），将 Pod 网段与企业内网路由网段解耦。
  3. 面向超大规模集群直接启用 **IPv6 模式 EKS 集群**，彻底消除 IPv4 地址瓶颈。
- **现代可观测性方案**：早期 EKS 缺乏内置 CloudWatch 监控、必须完全依赖自建 [Prometheus](https://prometheus.io/)。目前 AWS 已提供 **CloudWatch Container Insights with Enhanced Observability**（原生采集 Pod/Node/控制平面指标与日志），同时也提供全托管的 **Amazon Managed Service for Prometheus（AMP）** 与 **Amazon Managed Grafana（AMG）**，可与社区 Prometheus / OpenTelemetry 指标报警无缝结合，触发自动扩缩或 Lambda/SQS 事件响应。
- **自动扩缩容分层协作**：早期仅靠节点 CPU/内存触发 EC2 ASG 扩缩容无法感知因资源碎片而处于 `Pending` 状态的 Pod，当时常用 [Cluster Autoscaler](https://github.com/kubernetes/autoscaler/tree/master/cluster-autoscaler)。新集群建议采用 **HPA / KEDA（Pod 级水平扩缩） + Karpenter 或 EKS Auto Mode（节点级实时供给）** 的组合。
- **架构蓝图参考**：AWS 早期与 Heptio 合作发布的 [Kubernetes Quickstart](https://aws.amazon.com/quickstart/architecture/heptio-kubernetes/) 已演进为官方维护的 **Amazon EKS Blueprints（Terraform / AWS CDK）**，适合作为生产多集群基础设施即代码（IaC）基线。

## 常见坑点、配额与计费限制

{{< callout caution "EKS Extended Support 控制平面 6 倍涨价陷阱" >}}
Amazon EKS 集群控制平面在 **Standard Support（标准支持，每个 K8s 小版本发布后 14 个月内）** 阶段收费为 **\$0.10/集群/小时**（约 \$73/月）。一旦集群未及时升级并滑入 **Extended Support（扩展支持，第 15 至 26 个月）**，控制平面费用将暴涨 6 倍至 **\$0.60/集群/小时**（约 **\$438/月/集群**，包含 \$0.50/小时 扩展支持附加费）。拥有数十个开发/测试集群的团队若忽略小版本升级，年度账单可能意外增加数万至数十万美元。务必制定每半年一次的 EKS 滚动升级计划，或在非生产环境整合命名空间减少集群总数。
{{< /callout >}}

- **不可跨小版本跳跃升级**：Kubernetes 控制平面升级必须逐个次版本递增（例如 `1.29 -> 1.30 -> 1.31`），不可直接跨级；升级前务必使用 `eksctl` 或 EKS Upgrade Insights 检查已废弃的 API 版本与 Add-on（CoreDNS、`kube-proxy`、VPC CNI）兼容性。
- **EKS Auto Mode 附加管理费**：启用 EKS Auto Mode 时，除了集群控制平面费用和底层 EC2 费用外，AWS 会按所托管 EC2 实例的规格与运行时长收取一定比例的 Auto Mode 节点管理费，选型前需结合团队人力成本做 TCO 核算。
- **VPC CNI 预热池消耗 IP**：默认 `WARM_ENI_TARGET=1` 会为每个节点额外预留一整张 ENI 的空闲 IP，在小网段子网（如 `/24`）中会造成大量 IP 浪费。小规模集群可通过调低 `WARM_IP_TARGET` 与 `MINIMUM_IP_TARGET` 精确控制预留水位。
- **集群内单节点 Pod 数量硬上限**：在不开启 Prefix Delegation 时，单台 EC2 可调度的最大 Pod 数受 `(最大 ENI 数 × (单 ENI 最大 IPv4 数 - 1)) + 2` 限制（例如 `m5.large` 仅能跑 29 个 Pod），往往在 CPU/内存尚未跑满前即触及 Pod 数量瓶颈。

## 应用示例：典型场景与落地配置

**适用业务场景**：为生产 EKS 集群配置安全认证与 **EKS Pod Identity**（替代传统 OIDC/IRSA），让运行在 `checkout` 命名空间下的订单服务 Pod 获得访问指定 DynamoDB 表的最小权限，并配置 **Karpenter `NodePool`** 实现多规格、支持 Spot 与 Graviton 的低成本弹性调度。

### 生成 kubeconfig 并配置 EKS Pod Identity 关联

```bash
# 1. 配置 kubectl 访问上下文（底层自动使用 aws eks get-token）
aws eks update-kubeconfig --region us-east-1 --name prod-eks-cluster

# 2. 创建允许 EKS Pod Identity 代理信任的 IAM Role
cat <<'EOF' > pod-identity-trust.json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": { "Service": "pods.eks.amazonaws.com" },
      "Action": ["sts:AssumeRole", "sts:TagSession"]
    }
  ]
}
EOF

aws iam create-role \
  --role-name checkout-service-pod-role \
  --assume-role-policy-document file://pod-identity-trust.json

# 3. 绑定最小权限策略（示例：仅允许读写 orders 表）并建立 Pod Identity Association
aws eks create-pod-identity-association \
  --cluster-name prod-eks-cluster \
  --namespace checkout \
  --service-account checkout-sa \
  --role-arn arn:aws:iam::123456789012:role/checkout-service-pod-role
```

### 配置 Karpenter `NodePool` 实现 Spot/On-Demand 弹性装箱

```yaml
apiVersion: karpenter.sh/v1
kind: NodePool
metadata:
  name: general-workload
spec:
  template:
    spec:
      nodeClassRef:
        group: karpenter.k8s.aws
        kind: EC2NodeClass
        name: default
      requirements:
        - key: kubernetes.io/arch
          operator: In
          values: ["arm64", "amd64"]
        - key: karpenter.sh/capacity-type
          operator: In
          values: ["spot", "on-demand"]
        - key: karpenter.k8s.aws/instance-category
          operator: In
          values: ["c", "m", "r"]
        - key: karpenter.k8s.aws/instance-generation
          operator: Gt
          values: ["5"]
  limits:
    cpu: 200
    memory: 400Gi
  disruption:
    consolidationPolicy: WhenEmptyOrUnderutilized
    consolidateAfter: 60s
```
