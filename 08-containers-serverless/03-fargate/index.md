---
title: AWS Fargate（无服务器容器算力）
weight: 30
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/fargate/) · [ECS Fargate 用户指南](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/AWS_Fargate.html) · [常见问题（FAQ）](https://aws.amazon.com/fargate/faqs/) · [定价页面](https://aws.amazon.com/fargate/pricing/)
- **服务定位**：AWS Fargate 是面向容器的无服务器（Serverless）计算引擎，作为除传统 EC2 后端之外的另一种计算启动类型（Launch Type / Capacity Provider），同时支持 **Amazon ECS** 与 **Amazon EKS**。使用 Fargate 时，开发者无需采购、配置、打补丁或扩缩底层 EC2 虚拟机，直接将容器作为基础设施的基本构建单元运行。
- **底层隔离机制**：每个 Fargate Task（ECS）或 Pod（EKS）均运行在由 **AWS Firecracker MicroVM** 强隔离的专属轻量虚拟化内核边界内，不存在多租户或跨 Task 共享同一宿主机操作系统内核的风险，天然满足高合规与多租户安全隔离要求。
- **精细化算力与内存组合**：相比早期仅支持最高 4 vCPU，现今 Linux 平台 Fargate 已支持从最小 **`0.25 vCPU / 0.5 GB`**扩展至最高**`16 vCPU / 120 GB`**内存（具体步进对照如下表），且支持**AWS Graviton（ARM64）** 处理器架构，通常可比同规格 x86_64 降低约 20% 成本并提升能效。

{{< table title="AWS Fargate（Linux 平台）支持的典型 vCPU 与内存组合" >}}
| Task CPU（vCPU） | 可选内存范围（GB） | 步进增量 | 适用负载特征 |
| :--- | :--- | :--- | :--- |
| 0.25 vCPU (`256`) | 0.5 GB、1 GB、2 GB | 指定枚举值 | 轻量级代理、定时脚本、低并发微服务 |
| 0.5 vCPU (`512`) | 1 GB 至 4 GB | 每 1 GB | 常规无状态 Web API、后台消费者 |
| 1 vCPU (`1024`) | 2 GB 至 8 GB | 每 1 GB | 中等并发业务服务、SSR 渲染节点 |
| 2 vCPU (`2048`) | 4 GB 至 16 GB | 每 1 GB | 计算或内存密集型微服务 |
| 4 vCPU (`4096`) | 8 GB 至 30 GB | 每 1 GB | 数据 ETL、音视频轻转码、JVM 大堆应用 |
| 8 vCPU (`8192`) | 16 GB 至 60 GB | 每 4 GB | 高并发推理接口、中型批处理作业 |
| 16 vCPU (`16384`) | 32 GB 至 120 GB | 每 8 GB | 大内存分析、重型 CI 构建、大型容器任务 |
{{< /table >}}

- **存储体系（Ephemeral Storage 与 Amazon EFS）**：
  - 每个 Fargate Task 默认附带 **20 GB 免费加密临时存储（Ephemeral Storage）**，在 Linux Platform Version `1.4.0` 及以上版本可按需扩展至最高 **200 GiB**（超出 20 GB 部分按 GB-小时计费），适合大体积镜像解压、媒体临时缓存与批处理暂存。
  - 临时存储随任务停止而销毁（详见 [Fargate Task Storage](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/fargate-task-storage.html)）；需要持久化或跨容器共享文件时，可直接通过 Access Point 挂载 **Amazon EFS** 卷，或为单任务持久化块存储挂载 **Amazon EBS 卷**（ECS Fargate 现已支持为单 Task 附加 EBS 卷）。

## 选型替代与锁定风险

- **ECS / EKS on EC2（含 Karpenter / Auto Scaling）**：同一集群内，Fargate 任务可以与传统 EC2 启动类型的任务并行混合运行。对于 7×24 小时稳定高利用率的大型集群，EC2 搭配 Savings Plans 或 Spot 往往具备更低的纯算力单价；Fargate 的优势在于免运维、按需弹性与零空闲节点浪费。
- **其他云厂商无服务器容器服务**：
  - **[Azure Container Instances（ACI）](https://azure.microsoft.com/en-us/services/container-instances/)** 与 **Azure Container Apps**：微软 Azure 提供的免虚拟机容器运行服务。
  - **Google Cloud Run / GKE Autopilot**：Google Cloud 的无服务器容器与全托管 Kubernetes 方案。
- **锁定风险评估**：Fargate 本身只运行标准 OCI 容器镜像，应用代码几乎零锁定；锁定面仅限于 ECS Task Definition 或 EKS Fargate Profile 的调度声明配置，迁移至 EC2 自管节点或其他云的无服务器容器平台成本极低。

## 实战技巧与最佳实践

- **与 Lambda 理念互补**：Fargate 延续了与 Lambda 类似的免服务器运维理念，让团队聚焦应用逻辑而非主机维护，同时解除了 Lambda 的 15 分钟执行超时与特定运行时包装限制；基础设施编排全面支持 CloudFormation、Terraform、AWS CLI 与 CDK（注：早期 `ecs-cli` 已由官方现代化工具 **AWS Copilot CLI** 与 AWS CDK 取代）。
- **大规模部署前务必做 TCO 成本对比**：Fargate 按需单价在同等 vCPU/内存规格下可能显著高于高装箱率的 EC2 实例（尤其是结合预留实例或 Savings Plans 时）。大规模迁移前应分别使用 [EC2 定价](https://aws.amazon.com/ec2/pricing/) 与 [Fargate 定价](https://aws.amazon.com/fargate/pricing/) 评估集群平均装箱率、波峰波谷落差与专职运维人力成本，优先利用 **Compute Savings Plans**（同时覆盖 EC2、Fargate 与 Lambda，最高立减约 52%）和 **Fargate Spot**（针对容错批处理与无状态弹性副本，最高节省约 70%）拉低成本。
- **加速大镜像冷启动（SOCI 懒加载）**：由于 Fargate 每次启动新任务都需要从镜像仓库拉取容器镜像（没有持久化本地宿主机缓存），几百 MB 乃至数 GB 的镜像会拖慢扩容响应时间。在 ECR 中为镜像生成 **SOCI（Seekable OCI）索引** 后，Fargate（Linux 1.4.0+）无需等待完整下载即可按需懒加载镜像层直接启动进程，常见业务镜像冷启动时间可缩短 30% 至 60%。同时应保持镜像多阶段精简构建（Alpine / Distroless）。
- **迁移至 Graviton（ARM64）**：对于 Python、Node.js、Go、Java、Rust 等跨架构语言，构建多架构镜像并在 Task Definition 中指定 `cpuArchitecture: ARM64`，即可直接获得约 20% 的 Fargate 计费折扣。

## 常见坑点、配额与计费限制

- **任务停止后临时存储立即销毁**：Fargate 本地临时存储完全是瞬态的，Task 退出或被 Spot 回收后数据不可恢复。日志必须实时通过 `awslogs` / FireLens 外发，持久化状态必须落盘至 RDS、DynamoDB、S3 或 EFS/EBS。
- **Fargate Spot 中断通知仅 2 分钟**：当底层 Spot 容量被 AWS 回收时，Fargate 会提前 2 分钟通过 EventBridge 发送中断警告并向容器发送 `SIGTERM` 信号。因此切勿将单一副本关键服务或不可中断的长事务任务全部放在 Fargate Spot 上，并且 EKS Fargate 目前**不支持 Fargate Spot**（仅 ECS Fargate 支持）。
- **不支持的特权与硬件特性**：受 MicroVM 隔离模型限制，Fargate 不支持 `privileged: true` 特权容器、不支持宿主机网络模式（`host` / `bridge`，强制 `awsvpc`）、不支持挂载宿主机目录，且暂不支持 GPU 算力加速（GPU 推理/训练需使用 EC2 启动类型）。
- **最小计费粒度与成本构成**：Linux Fargate 按秒计费，最低按 **1 分钟**计费（Windows 容器最低按 15 分钟计费）。以 `us-east-1` Linux x86_64 按需参考价为例：vCPU 约 \$0.04048/小时、内存约 \$0.004445/GB/小时、超出 20 GB 的临时存储约 \$0.000111/GB/小时；ARM64 规格单价低约 20%。

## 应用示例：典型场景与落地配置

**适用业务场景**：某视频与文档处理后台任务需要大内存与 100 GB 临时暂存空间，且需将成品归档写入共享 Amazon EFS 目录。借助 **ECS Fargate + ARM64 Graviton + 100 GiB Ephemeral Storage + EFS Access Point + Fargate Spot**，在无常驻 EC2 闲置开销的前提下按次拉起任务、处理完成即销毁停费。

### 支持 100 GiB 临时存储与 EFS 挂载的 Fargate Task Definition

```json
{
  "family": "media-transcoder",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "4096",
  "memory": "16384",
  "runtimePlatform": {
    "cpuArchitecture": "ARM64",
    "operatingSystemFamily": "LINUX"
  },
  "ephemeralStorage": {
    "sizeInGiB": 100
  },
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::123456789012:role/mediaTranscoderTaskRole",
  "volumes": [
    {
      "name": "shared-assets",
      "efsVolumeConfiguration": {
        "fileSystemId": "fs-0123456789abcdef0",
        "transitEncryption": "ENABLED",
        "authorizationConfig": {
          "accessPointId": "EFS_ACCESS_POINT_ID",
          "iam": "ENABLED"
        }
      }
    }
  ],
  "containerDefinitions": [
    {
      "name": "transcoder",
      "image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/media-transcoder:2.1-arm64",
      "essential": true,
      "mountPoints": [
        {
          "sourceVolume": "shared-assets",
          "containerPath": "/mnt/efs",
          "readOnly": false
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/media-transcoder",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "job"
        }
      }
    }
  ]
}
```

### 通过 CLI 使用 Fargate Spot 按需触发一次性处理任务

```bash
# 注册任务定义
aws ecs register-task-definition --cli-input-json file://media-transcoder.json

# 使用 FARGATE_SPOT 容量提供程序运行单次任务并覆盖环境变量
aws ecs run-task \
  --cluster media-batch-cluster \
  --task-definition media-transcoder \
  --capacity-provider-strategy capacityProvider=FARGATE_SPOT,weight=1 \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-0aaa111,subnet-0bbb222],securityGroups=[sg-0efsclient],assignPublicIp=DISABLED}" \
  --overrides '{"containerOverrides":[{"name":"transcoder","environment":[{"name":"INPUT_KEY","value":"raw/video-2026.mp4"}]}]}'
```
