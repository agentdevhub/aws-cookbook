---
title: 容器编排与无服务器计算服务
weight: 80
part_id: part-compute-data
---

## 章节概览与选型路径

在 EC2 虚拟机层之上，AWS 提供容器编排与无服务器（Serverless）两类核心应用运行形态，帮助团队在基础设施控制力、弹性速度与运维成本之间做出权衡：

- **容器编排层（Amazon ECS / Amazon EKS）**：面向长驻微服务、有状态或自定义运行时应用。Amazon ECS 是 AWS 原生编排服务，概念简洁且与 ALB、IAM、CloudWatch 深度绑定；Amazon EKS 提供符合 CNCF 标准的托管 Kubernetes 控制平面，适合多云架构、既有 Kubernetes 生态积累或需要 CRD/Operator 扩展能力的团队。
- **无服务器容器算力层（AWS Fargate）**：同时作为 ECS 与 EKS 的无服务器计算引擎，省去 EC2 节点采购、AMI 补丁升级与集群装箱（Bin-packing）管理，按 Task 或 Pod 实际声明的 vCPU、内存与临时存储按秒计费。
- **无服务器函数与编排层（AWS Lambda / Amazon API Gateway / AWS Step Functions）**：面向事件驱动计算、突发流量 API 与跨服务长流程编排。AWS Lambda 以毫秒级按量计费运行代码；Amazon API Gateway 承接外部 HTTP/REST/WebSocket 流量与鉴权限流；AWS Step Functions 通过持久化状态机管理多步骤重试、分支并行与分布式 Saga 补偿逻辑。

{{< figure src="arch-containers-fargate.svg" caption="ECS / EKS 容器编排、AWS Fargate 无服务器算力、ECR 与 EFS 共享存储联动架构" >}}

上图展示了容器生产架构的典型数据与控制流向：

1. **流量入口与独立网络**：客户端 HTTPS 请求经由 Application Load Balancer（ALB），通过 `awsvpc` 网络模式直接路由至分布在不同可用区私有子网中的容器 Task/Pod 独立弹性网卡（ENI IP Target），避免宿主机端口冲突。
2. **托管算力与镜像拉取**：ECS Service 与 EKS Deployment（可结合 Karpenter 或 Fargate）负责调度与自愈，容器启动时从 Amazon ECR 私有镜像库拉取镜像。
3. **存储、安全与可观测性**：需要跨容器共享持久化文件时，通过 Access Point 挂载 Amazon EFS；精细权限由 IAM Task Role 或 EKS Pod Identity 动态注入，杜绝硬编码 AK/SK；日志与性能指标统一经 `awslogs` 与 CloudWatch Container Insights 汇聚。

## 本章核心服务对照

{{< table title="容器与无服务器计算服务定位速览" >}}
| 服务名称 | 计算抽象层 | 典型适用场景 | 计费核心维度 |
| :--- | :--- | :--- | :--- |
| Amazon ECS | AWS 原生容器编排 | AWS 内部微服务、批处理作业、低运维容器化改造 | 控制平面免费；仅按底层 EC2 或 Fargate 算力计费 |
| Amazon EKS | 托管 Kubernetes | 多云/混合云、复杂 K8s 生态、Operator 与服务网格 | 集群控制平面 \$0.10/小时（扩展支持 \$0.60/小时）+ 计算节点费用 |
| AWS Fargate | 无服务器容器引擎 | 免节点运维的 ECS Task / EKS Pod、间歇性弹性负载 | 按 Task/Pod 分配的 vCPU、内存及超出 20 GB 的临时存储按秒计费 |
| AWS Lambda | 事件驱动函数（FaaS） | 异步事件处理、轻量化 API 后端、定时任务、流数据处理 | 请求次数 + 执行时长（GB-秒，1 ms 粒度） |
| Amazon API Gateway | 托管 API 网关 | HTTP/REST/WebSocket 统一入口、JWT/IAM 鉴权、限流计费 | 按 API 请求数、数据传出及可选缓存实例计费 |
| AWS Step Functions | 无服务器状态机编排 | 订单 Saga 事务、数据管道调度、人类审批、大规模并发 Map | Standard 按状态转换次数；Express 按请求数与执行时长/内存计费 |
{{< /table >}}
