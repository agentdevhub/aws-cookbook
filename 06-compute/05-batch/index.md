---
title: AWS Batch（托管批处理计算）
weight: 50
---

## 基础概念与核心机制

- **官方资源**：[AWS Batch 主页](https://aws.amazon.com/batch/) | [官方文档](https://docs.aws.amazon.com/batch/) | [常见问答 (FAQ)](https://aws.amazon.com/batch/faqs/) | [定价说明](https://aws.amazon.com/batch/pricing/)

**AWS Batch** 是面向大规模离线与高性能计算（HPC）的全托管批处理调度服务。开发者只需将批处理程序打包为 Docker/OCI 容器镜像并推送至 **Amazon ECR**（或其他可访问的私有镜像仓库），提交作业后由 AWS Batch 根据作业的 vCPU、内存与 GPU 需求，自动动态供给并缩容底层算力集群，最高可并行编排数十万个[批处理作业（Jobs）](https://docs.aws.amazon.com/batch/latest/userguide/jobs.html)。作业运行在标准的 AWS 账号环境内，可直接通过 IAM Role 访问 S3、DynamoDB、RDS 等任意 AWS 服务。

### 四大核心概念与调度链路

1. **Job Definition（作业定义）**：声明容器镜像 URI、vCPU/内存/GPU 规格、挂载卷、环境变量、运行参数、重试策略、超时时间以及作业执行用的 IAM Role（[Job Definitions 文档](https://docs.aws.amazon.com/batch/latest/userguide/job_definitions.html)）。
2. **Job Queue（作业队列）**：接收已提交的作业并按优先级排序（**数值越大优先级越高**），一个队列可关联一个或多个 Compute Environment（按顺序故障转移或溢流调度，[Job Queues 文档](https://docs.aws.amazon.com/batch/latest/userguide/job_queues.html)），并支持配置 **Fair-Share Scheduling Policy（公平共享调度策略）**，防止单一团队或大任务长期霸占集群资源。
3. **Compute Environment（计算环境）**：承载作业实际执行的底层算力资源池（[Compute Environments 文档](https://docs.aws.amazon.com/batch/latest/userguide/compute_environments.html)），分为 **Managed（托管）** 与 **Unmanaged（非托管）** 两种模式。托管计算环境无需人工扩缩容，空闲时可自动缩容至 **0 节点**消除闲置账单。
4. **底盘算力形态演进**：早期 AWS Batch 仅底层基于 [Amazon ECS 集群](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/ECS_clusters.html) 调度 EC2 实例；如今托管计算环境已全面支持三类计算引擎：
   - **EC2（On-Demand / Spot）**：支持 GPU 实例、大内存机型、本地 NVMe 与低至 1–3 折的 [EC2 Spot 实例](https://aws.amazon.com/blogs/compute/cost-effective-batch-processing-with-amazon-ec2-spot/)，适合重算力、长耗时或需自定义 AMI 的作业。
   - **AWS Fargate / Fargate Spot**：无服务器容器运行模式，免去 EC2 节点启停与 AMI 维护，适合轻量级、短平快或突发性中等规格容器作业（最高支持 16 vCPU / 120 GB 内存）。
   - **Amazon EKS**：允许复用现有 Kubernetes 集群作为 Batch 计算环境，满足统一 K8s 生态治理需求。

### 高级作业形态：Array Jobs 与 Multi-Node Parallel Jobs

- **Array Jobs（数组作业）**：单次 API 提交即可派生多达 **10,000 个子作业**，每个子作业通过环境变量 `AWS_BATCH_JOB_ARRAY_INDEX`（`0` 到 `N-1`）读取各自的数据分片，非常适合大规模图片转码、金融蒙特卡洛模拟与基因分片分析，极大减少 API 限流压力。
- **Multi-Node Parallel (MNP) Jobs（多节点并行作业）**：支持跨多台 EC2 实例运行紧耦合分布式计算（如 MPI、分布式深度学习训练），结合 Cluster Placement Group 与 EFA 高速网络实现低延迟节点间通信。

## 选型替代与锁定风险

AWS Batch 本身**不收取额外管理费用**，用户仅需为作业实际消耗的 EC2、Fargate、EKS、EBS 与网络资源付费。其任务逻辑完全封装在标准 OCI 容器镜像中，计算代码本身可无缝迁移，主要锁定点在于作业队列定义、依赖图（DAG）表达与调度 API。

- **AWS 内部替代对比**：
  - **AWS Lambda**：单次执行严格受限于 15 分钟超时与 10 GB 内存上限，适合毫秒至分钟级事件处理；超过 15 分钟、需要 GPU 或大内存的离线任务必须转向 AWS Batch。
  - **AWS Step Functions + ECS/Fargate**：适合复杂条件分支、人工审批与跨服务编排的工作流；通常可将 Step Functions 作为上层编排器来同步触发并等待 AWS Batch 作业完成。
  - **Amazon EMR / AWS Glue**：专门面向 Spark/Hive/Presto SQL 与 PB 级大数据分布式计算框架，若作业本身是标准 PySpark ETL，优先选用 EMR Serverless 或 Glue。
- **跨云与开源替代**：Kubernetes Job / Argo Workflows / Volcano、Slurm（传统 HPC 集群，AWS 上亦提供 AWS ParallelCluster）、Google Cloud Batch、Azure Batch。

## 实战技巧与最佳实践

1. **优先结合 Spot 实例与 `SPOT_CAPACITY_OPTIMIZED` 分配策略**：离线批处理具备天然的幂等重试属性，使用 EC2 Spot 或 Fargate Spot 通常可节省 70% 至 90% 的算力开销。为 Spot 计算环境选用 `SPOT_CAPACITY_OPTIMIZED` 或 `SPOT_PRICE_CAPACITY_OPTIMIZED` 策略，并在 Job Definition 中针对 `Host EC2 (instance) terminated` 原因配置自动重试策略（Retry Strategy）与 `evaluateOnExit` 规则，避免代码 Bug 导致的非零退出无意义重试。
2. **多队列优先级与混合算力分层**：为紧急线上报表和离线回刷分别建立高/低优先级 Job Queue，或在同一队列同时绑定“Spot 计算环境（第一顺序）+ On-Demand 计算环境（兜底顺序）”，兼顾成本与 SLA 截止时间。
3. **部署在私有子网并配置 VPC Endpoint**：将 Compute Environment 放入无公网 IP 的私有子网，并配置 S3 Gateway Endpoint 与 ECR/CloudWatch Logs Interface Endpoint，既保障网络安全，又避免海量容器镜像拉取和 S3 数据读写经由 NAT Gateway 产生高昂流量费（每 GB 约 \$0.045）。
4. **精细化 IAM 权限隔离**：严格区分计算环境底层 EC2 宿主机的 Instance Role（拉取镜像、注册集群）与作业容器本身的 `jobRoleArn`（仅授予该任务所需的最小 S3/DynamoDB 读写权限，详见 [AWS Batch IAM 策略文档](https://docs.aws.amazon.com/batch/latest/userguide/IAM_policies.html)）。
5. **EFS 挂载与 Unmanaged 环境的演进说明**：早期 AWS Batch 需要使用 **Unmanaged Compute Environment** 才能挂载 [Amazon EFS](https://aws.amazon.com/efs/) 或使用 Dedicated Hosts；目前 Managed EC2 与 Fargate 计算环境均已原生支持在 Job Definition 中直接声明 **EFS 卷挂载**，仅当需要极端定制化的宿主机调度策略或 Dedicated Hosts 时才需退回 Unmanaged 模式。

## 常见坑点、配额与计费限制

{{< callout warning "默认容器根卷空间耗尽与大文件暂存陷阱" >}}
EC2 计算环境默认容器根文件系统或本地 EBS 卷空间有限（例如默认 30 GB），若批处理任务在 `/tmp` 下载数十 GB 的 S3 原始视频或基因组文件，极易触发 `No space left on device` 导致作业批量失败。解决方法：为 EC2 计算环境配置自定义 Launch Template 扩大 EBS `gp3` 数据盘或挂载本地 NVMe Instance Store（如 `c6id`/`m6id`），或在 Fargate Job Definition 中调整 `ephemeralStorage`（最高 200 GiB）及挂载 EFS。
{{< /callout >}}

- **作业长时间卡在 `RUNNABLE` 状态**：这是 AWS Batch 最常见排错场景，典型原因包括：账号区域 vCPU 配额耗尽（尤其是 GPU/Spot 配额默认为 0）、子网 IP 地址枯竭、Compute Environment 设定的 `maxvCpus` 上限过小、或 Job Definition 申请的 vCPU/内存规格大于所选实例族单机上限。
- **Fargate 环境的资源与架构限制**：Fargate 计算环境不支持 GPU、不支持自定义 AMI，且单作业最高 16 vCPU / 120 GB 内存；超大内存或 GPU 渲染/推理任务必须使用 Managed EC2 计算环境。
- **ECR 拉取限流与镜像体积过大**：万级 Array Job 并发拉起数百台新 EC2 节点同时拉取数 GB 的 Docker 镜像会导致启动显著变慢甚至拉取超时。应精简容器镜像层体积，避免直接从 Docker Hub 拉取（易触碰匿名限流），统一托管至同区域 Amazon ECR。
- **数组作业（Array Job）子任务上限**：单个 Array Job 最多包含 **10,000 个子作业**；若待处理分片超过 10,000，应在业务层将多个小文件打包为单个批次，或拆分为多个 Array Job 提交。

## 应用示例：典型场景与落地配置

### 适用业务场景

企业每天需要将上传至 S3 的数万份原始媒体或数据文件进行离线转码与特征提取，并将结果回写 S3、状态同步至 DynamoDB。由于流量呈明显批处理波峰且日常空闲，架构需要实现事件自动触发、空闲自动缩容至 0 节点，并通过 EC2 Spot 与 Fargate Spot 分层压低成本。

{{< figure src="arch-batch-compute.svg" caption="S3 事件驱动的 AWS Batch 弹性批处理架构（EC2 Spot + Fargate + ECR）" >}}

上图展示了完整的多服务联动数据与控制流向：

1. **事件触发与入队**：原始数据写入上游 `Amazon S3` 桶，触发对象创建事件推送至 `EventBridge / Lambda 触发器`，由触发器校验文件清单并调用 `SubmitJob` 将任务提交至按优先级排序的 `AWS Batch Job Queue`。
2. **弹性分层调度**：队列后端关联 `Managed Compute Environment`（空闲时自动弹性扩缩至 0）：大规模重算力 `Array Job` 自动调度至 `EC2 Spot 实例池`（成本降低 70%–90%），轻量级短平快容器作业则调度至 `AWS Fargate Spot`。
3. **镜像拉取与结果落盘**：计算节点从同区域 `Amazon ECR` 拉取作业容器镜像，读取 S3 原始分片完成计算后，将产物写入下游 `Amazon S3` 输出桶，并同步将作业进度与元数据写入 `DynamoDB` 状态表。

### 最小可运行 AWS CLI 配置示例

```bash
# 1. 创建基于 Fargate Spot 的全托管无服务器计算环境（空闲自动缩容至 0）
aws batch create-compute-environment \
  --compute-environment-name prod-fargate-spot-ce \
  --type MANAGED \
  --state ENABLED \
  --compute-resources '{
    "type": "FARGATE_SPOT",
    "maxvCpus": 256,
    "subnets": ["subnet-aza012345", "subnet-azb678901"],
    "securityGroupIds": ["sg-0123456789abcdef0"]
  }'

# 2. 创建高优先级作业队列并绑定计算环境
aws batch create-job-queue \
  --job-queue-name prod-etl-queue \
  --state ENABLED \
  --priority 10 \
  --compute-environment-order order=1,computeEnvironment=prod-fargate-spot-ce

# 3. 注册容器化作业定义（含针对 Spot 中断的精准重试策略）
aws batch register-job-definition \
  --job-definition-name media-transcode-job \
  --type container \
  --platform-capabilities FARGATE \
  --retry-strategy '{
    "attempts": 3,
    "evaluateOnExit": [
      {"onStatusReason": "Host EC2*", "action": "RETRY"},
      {"onReason": "*", "action": "EXIT"}
    ]
  }' \
  --container-properties '{
    "image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/media-worker:v1.2",
    "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
    "jobRoleArn": "arn:aws:iam::123456789012:role/BatchMediaJobS3Role",
    "resourceRequirements": [
      {"type": "VCPU", "value": "2"},
      {"type": "MEMORY", "value": "4096"}
    ],
    "ephemeralStorage": {"sizeInGiB": 50}
  }'

# 4. 提交包含 100 个并行分片的 Array Job
aws batch submit-job \
  --job-name daily-transcode-20261207 \
  --job-queue prod-etl-queue \
  --job-definition media-transcode-job \
  --array-properties size=100
```
