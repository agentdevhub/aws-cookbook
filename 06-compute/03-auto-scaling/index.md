---
title: EC2 Auto Scaling（弹性自动伸缩）
weight: 30
---

## 基础概念与核心机制

- **官方资源**：[EC2 Auto Scaling 主页](https://aws.amazon.com/ec2/autoscaling/) | [官方文档](https://docs.aws.amazon.com/autoscaling/ec2/userguide/) | [常见问答 (FAQ)](https://aws.amazon.com/ec2/autoscaling/faqs/) | [定价说明](https://aws.amazon.com/ec2/autoscaling/pricing/)（无额外管理费）

**EC2 Auto Scaling** 通过 **Auto Scaling Group (ASG)** 自动维护跨可用区的 EC2 实例池容量，减少人工扩缩容与故障恢复的运维负担。ASG 本身**不收取任何额外费用**，用户仅支付底层 EC2 实例、EBS 卷与 CloudWatch 指标告警的常规资源费。

### 核心构成与运行模式

- **Launch Template（启动模板，取代已弃用的 Launch Configurations）**：定义实例的 AMI、实例类型、安全组、IAM Instance Profile、`IMDSv2` 强制策略、存储与 User Data。Launch Template 支持多版本管理、混合实例策略、T3/T4g 积分模式与 Capacity Reservations，是当前唯一推荐的配置入口（旧版 Launch Configurations 已逐步弃用且不再支持新特性）。
- **三种基础容量管理模式**：
  1. **静态自愈模式（Static / Maintain Capacity）**：设定固定的 `Min = Desired = Max`（例如单节点 `1/1/1`），即便不做动态伸缩，ASG 也能在底层硬件故障或实例宕机时自动拉起新节点替代，保持容量恒定。
  2. **定时伸缩模式（Scheduled Scaling）**：针对规律性潮汐业务（如工作日早 9 点至晚 8 点），按 Cron 计划提前扩容并在夜间缩容。
  3. **动态与预测伸缩模式（Dynamic & Predictive Scaling）**：通过[伸缩策略（Scaling Policies）](https://docs.aws.amazon.com/autoscaling/ec2/userguide/as-scale-based-on-demand.html)按负载实时或提前调整实例数。

### 四类伸缩策略对比

{{< table title="EC2 Auto Scaling 伸缩策略对比" >}}
| 策略类型 | 触发逻辑 | 典型指标与适用场景 |
| --- | --- | --- |
| **Target Tracking（目标跟踪）** | 自动增减节点将指定指标稳定在目标值附近（如 CPU 60%） | **绝大多数 Web/API 服务首选**；内置防抖动机制，支持 CPU、网络流量与 ALB 单目标请求数（`ALBRequestCountPerTarget`） |
| **Step Scaling（步进伸缩）** | 根据告警超限幅度分梯度增减实例（如超 10% 加 2 台，超 30% 加 6 台） | 需要非对称快扩慢缩精细控制的复杂业务 |
| **Simple Scaling（简单伸缩）** | 触发告警后执行固定增减并强制等待完整冷却期（Cooldown） | 历史遗留策略，灵活性与响应速度均不如 Target Tracking 和 Step Scaling |
| **Predictive Scaling（预测伸缩）** | 基于至少 24 小时历史 CloudWatch 指标用机器学习预测未来 48 小时流量波峰并提前预热 | 启动耗时较长、具有明显日/周周期性高峰的业务，常与 Target Tracking 叠加使用 |
{{< /table >}}

### 关键增强能力：Warm Pools、Instance Refresh 与 Mixed Instances

- **Warm Pools（预热池）**：在 ASG 旁维护一组已预先启动并完成软件初始化的 `Stopped` 或 `Hibernated` 实例池（仅支付 EBS 存储费，不收 EC2 计算费）。突发流量来临时，ASG 直接从 Warm Pool 唤醒实例而非从零冷启动，将扩容就绪时间从数分钟压缩至数十秒。
- **Instance Refresh（实例滚动刷新）**：当 Launch Template 升级至新版 Golden AMI 或实例规格时，无需手工蓝绿切换，可原生触发滚动替换策略，支持按 `MinHealthyPercentage` 与 `MaxHealthyPercentage` 控制并发替换节奏、设置检查点（Checkpoints）并在告警触发时自动回滚。
- **Mixed Instances Policy（混合实例策略）**：允许在单个 ASG 内同时编排多个实例族与购买选项，例如配置基础保底容量使用 **On-Demand**，超出部分按权重从多个 **Spot** 实例池（如 `c7g.large`、`c8g.large`、`m7g.large`）动态采购，结合 `price-capacity-optimized` 分配策略将计算成本压低 50% 至 70%，同时极大降低单一 Spot 池被回收的概率。

## 选型替代与锁定风险

Auto Scaling 深度集成于 EC2、ELB 与 CloudWatch 控制面，属于典型的 AWS 原生编排组件，迁移至其他云需改写为对应平台的托管实例组配置。

- **多云直接替代**：Google Cloud Managed Instance Groups (MIG)、Azure Virtual Machine Scale Sets (VMSS)。
- **架构演进替代**：若团队希望按容器粒度而非虚拟机粒度实现秒级弹性伸缩，可迁移至 **Amazon ECS Service Auto Scaling**（配合 AWS Fargate 或 EC2 Capacity Providers）、**Amazon EKS**（配合 **Karpenter** 实现按需秒级节点供给，比传统 Cluster Autoscaler + ASG 更敏捷）或 **AWS Lambda**。

## 实战技巧与最佳实践

1. **所有长期 EC2 实例均应纳入 ASG（即使只需要 1 台）**：即使业务无动态扩容需求，将实例放入 `Min=1, Desired=1, Max=1` 的 ASG 也能获得免费的自愈能力。宿主机宕机或实例健康检查失败时，ASG 会自动在健康可用区重建新节点，避免凌晨人工介入。
2. **优先结合无状态架构与 ALB 联动**：动态伸缩最适用于无状态、可水平扩展的服务（会话状态外置至 ElastiCache/DynamoDB，文件外置至 S3）。将 ASG 挂载至 ALB Target Group（早年常搭配 CLB），流量随节点上下线自动平滑切换。
3. **开启 ELB 健康检查（而非仅依赖默认 EC2 健康检查）**：默认状态下 ASG 仅监控底层 EC2 状态检查（虚拟机是否存活），即使应用进程死锁返回 HTTP 500，EC2 检查依然显示健康。接入 ALB/NLB 后，务必将 ASG 的[健康检查类型](https://docs.aws.amazon.com/autoscaling/ec2/userguide/healthcheck.html)开启 `ELB`（或自定义 VPC Lattice / 应用检查），使被负载均衡器判定不健康的实例能够自动被终止并替换。同时合理设置 `HealthCheckGracePeriod`（宽限期需大于实例实际冷启动就绪耗时）。
4. **启用 Instance Scale-In Protection 与 Lifecycle Hooks**：
   - 对正在执行长事务或消息消费的节点，可通过 API 临时开启 `Instance Scale-In Protection`，防止缩容误杀。
   - 利用 **Lifecycle Hooks** 在实例进入 `Terminating:Wait` 状态时触发优雅摘流、上传本地日志至 S3 或刷新指标，完成后再回调 `complete-lifecycle-action` 释放实例。
5. **配置多可用区均匀分布**：始终将 ASG 跨越至少 2 至 3 个 Availability Zone 的私有子网，开启 AZ Rebalance 确保跨 AZ 容量均衡。

## 常见坑点、配额与计费限制

{{< callout warning "高 CPU 满载场景下的 ReplaceUnhealthy 误杀陷阱" >}}
默认开启的 [`ReplaceUnhealthy` 进程](https://docs.aws.amazon.com/autoscaling/ec2/userguide/as-suspend-resume-processes.html#process-types) 会在 EC2 实例管理器或负载均衡健康检查判定节点无响应时直接终止并替换实例。若业务场景本身要求实例长时间保持接近 100% CPU 满载（如批量渲染、科学计算），节点可能因内核调度延迟而短暂无响应，导致 ASG 误判为故障并反复杀机重建。对于此类持续满载工作负载，应考虑暂停 `ReplaceUnhealthy` 进程或使用自定义独立健康检查端口；但暂停后，故障节点的检测与清理责任将完全由业务团队自行承担。
{{< /callout >}}

- **健康检查宽限期过短引发“启动-杀机”死循环**：若 `HealthCheckGracePeriod` 设为 60 秒，但应用依赖冷启动或初始化脚本需 180 秒才能通过 ALB `/health` 探测，ASG 会在节点尚未启动完成时将其标记为 Unhealthy 并直接终止，引发无限循环重建。
- **Spot 实例跨池配置过少**：Mixed Instances Policy 若仅配置 1 至 2 种 Spot 实例类型，一旦对应规格在当前区域容量紧张，将同时面临批量中断。生产建议至少配置 4 至 6 种同架构（如全部 ARM64 或全部 x86_64）且 vCPU/内存比相近的候选实例类型，并优先使用 `price-capacity-optimized` 分配策略，同时开启 **Capacity Rebalancing** 提前在中断预警时预建替代节点。
- **Launch Configurations 退役限制**：新账号已默认无法创建旧版 Launch Configurations，存量架构应尽快迁移至 Launch Templates 以解锁 Graviton、IMDSv2 与 Mixed Instances 等核心特性。
- **默认配额与扩展速度**：单账户单区域默认最多创建 **500 个 Auto Scaling Group**（可申请提额）。单次扩容速度受限于底层 EC2 API 速率与 AMI 启动耗时，极端大促（如秒杀）不可仅依赖动态 Target Tracking 事后响应，必须提前通过 Scheduled Scaling 或 Warm Pool 预置容量。

## 应用示例：典型场景与落地配置

### 适用业务场景

对应第 6 章导读中的跨可用区弹性计算架构图（见[第 6 章导读](../_index.md)），为面向公网的 Web API 构建高可用、低成本的 **Auto Scaling Group**：使用支持强制 `IMDSv2` 的 Launch Template、配置 `On-Demand 保底 2 台 + 70% Graviton Spot 混部`、启用 `ELB 健康检查`、绑定 `Target Tracking` 策略并开启 `Warm Pool` 加速突发扩容。

### 最小可运行 AWS CLI 配置示例

```bash
# 1. 创建 Launch Template（强制 IMDSv2 + Graviton AMI）
aws ec2 create-launch-template \
  --launch-template-name prod-api-lt \
  --version-description "v1-al2023-arm64-imdsv2" \
  --launch-template-data '{
    "ImageId": "ami-0123456789abcdef0",
    "InstanceType": "c8g.large",
    "SecurityGroupIds": ["sg-0123456789abcdef0"],
    "IamInstanceProfile": {"Name": "EC2AppSSMRoleProfile"},
    "MetadataOptions": {
      "HttpTokens": "required",
      "HttpPutResponseHopLimit": 1,
      "HttpEndpoint": "enabled"
    }
  }'

# 2. 创建跨双 AZ 混合实例 ASG（2 台 On-Demand 保底，其余 70% 使用 Spot）
aws autoscaling create-auto-scaling-group \
  --auto-scaling-group-name prod-api-asg \
  --mixed-instances-policy '{
    "LaunchTemplate": {
      "LaunchTemplateSpecification": {
        "LaunchTemplateName": "prod-api-lt",
        "Version": "$Latest"
      },
      "Overrides": [
        {"InstanceType": "c8g.large"},
        {"InstanceType": "c7g.large"},
        {"InstanceType": "m7g.large"},
        {"InstanceType": "m8g.large"}
      ]
    },
    "InstancesDistribution": {
      "OnDemandBaseCapacity": 2,
      "OnDemandPercentageAboveBaseCapacity": 30,
      "SpotAllocationStrategy": "price-capacity-optimized"
    }
  }' \
  --min-size 2 --max-size 20 --desired-capacity 4 \
  --vpc-zone-identifier "subnet-aza012345,subnet-azb678901" \
  --target-group-arns "arn:aws:elasticloadbalancing:us-east-1:123456789012:targetgroup/prod-api-tg/1234567890abcdef" \
  --health-check-type ELB \
  --health-check-grace-period 180 \
  --capacity-rebalance

# 3. 绑定 Target Tracking 动态伸缩策略（保持平均 CPU 利用率 60%）
aws autoscaling put-scaling-policy \
  --auto-scaling-group-name prod-api-asg \
  --policy-name cpu-target-60 \
  --policy-type TargetTrackingScaling \
  --target-tracking-configuration '{
    "PredefinedMetricSpecification": {
      "PredefinedMetricType": "ASGAverageCPUUtilization"
    },
    "TargetValue": 60.0
  }'

# 4. 配置 Warm Pool（常备 2 台已初始化 Stopped 节点应对突发流量）
aws autoscaling put-warm-pool \
  --auto-scaling-group-name prod-api-asg \
  --min-size 2 \
  --pool-state Stopped
```
