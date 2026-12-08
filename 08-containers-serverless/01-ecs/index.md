---
title: Amazon ECS（弹性容器服务）
weight: 10
---

## 基础概念与核心机制

- 官方文档：[产品主页](https://aws.amazon.com/ecs/) · [开发者指南](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/) · [常见问题（FAQ）](https://aws.amazon.com/ecs/faqs/) · [定价页面](https://aws.amazon.com/ecs/pricing/)
- **服务定位**：Amazon ECS（Elastic Container Service，早期称 EC2 Container Service，于 2014 年底发布）是 AWS 原生的高可用容器编排服务，用于管理通过 Docker/OCI 镜像部署的微服务集群与批处理任务。
- **核心资源模型**：
  - **Cluster（集群）**：逻辑隔离边界，用于承载容器服务与任务，控制平面本身不收取额外集群管理费。
  - **Task Definition（任务定义）**：声明容器镜像、CPU/内存配额、端口映射、日志驱动、存储卷及 IAM 角色的 JSON 蓝图，支持版本修订（Revision）。
  - **Task（任务）与 Service（服务）**：Task 是任务定义的单次运行实例（类似 Kubernetes Pod）；Service 维持指定数量的 Task 副本持续运行，负责滚动更新、蓝绿部署（配合 CodeDeploy）以及与负载均衡器的自动注册和健康检查联动。
- **计算启动模式与 Capacity Providers**：ECS 支持 EC2、AWS Fargate 及 ECS Anywhere（本地服务器）多种算力后端。现代生产架构推荐使用 **Capacity Providers（容量提供程序）** 而非早期的静态 Launch Type：
  - 搭配 **Fargate / Fargate Spot**：通过 `base` 与 `weight` 权重组合，例如固定基础副本跑在按需 Fargate 上保证稳定，突发流量按比例调度到 Fargate Spot 降低最高约 70% 算力成本。
  - 搭配 **EC2 Auto Scaling Group（ASG）**：开启 Managed Scaling 后，ECS 根据待调度 Task 的资源缺口自动伸缩底层 EC2 节点，并支持 Managed Termination Protection 防止缩容误杀运行中任务。
- **网络模式（`awsvpc`）与服务通信**：
  - 早期 ECS 在 `bridge` 模式下需要依赖 ALB 动态端口映射来规避同宿主机端口冲突；如今 ALB 的 Target Group 可直接绑定 ECS Service，且推荐默认采用 **`awsvpc` 网络模式**，使每个 Task 获得独立的弹性网卡（ENI）与私网 IP，直接受 Security Group 保护。
  - **ECS Service Connect**：内置基于 Envoy 的服务发现与 L7 流量治理能力，提供跨服务友好 DNS 名称、客户端负载均衡、自动重试与开箱即用的延迟/错误率指标，替代早期的 Service Discovery + App Mesh 复杂组合。
- **身份权限隔离（Task Role vs Task Execution Role）**：
  - **Task Execution Role（任务执行角色）**：供 ECS Agent 或 Fargate 基础设施自身使用，用于从 Amazon ECR 拉取镜像、将日志写入 CloudWatch Logs 以及从 Secrets Manager / SSM Parameter Store 注入机密环境变量。
  - **Task Role（任务角色）**：注入到容器内部应用程序本身，授予业务代码访问 S3、DynamoDB、SQS 等 AWS API 的最小权限。两者职责分离，避免容器内进程获取基础设施级凭证。
- **配套镜像仓库 Amazon ECR（Elastic Container Registry）**：AWS 托管的 OCI/Docker 镜像仓库，深度集成 IAM 鉴权与镜像漏洞扫描。
  - 历史演进说明：早期版本中 ECR 不支持跨区域复制且不支持自定义域名。目前 ECR **已原生支持跨区域复制（Cross-Region Replication）、跨账号复制以及 Pull Through Cache**（自动缓存上游 Docker Hub、Quay、ECR Public 等公共镜像以防限流），但仍不支持直接绑定自定义 TLS 域名（需借助代理或维持标准 `<account>.dkr.ecr.<region>.amazonaws.com` 端点）。

## 选型替代与锁定风险

- **在 AWS 上运行容器的替代方案**：使用 Docker 并不强制要求使用 ECS。团队也可以在 EC2 上自行部署 Docker，或通过 [Elastic Beanstalk Docker 平台](https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/create_deploy_docker.html) 托管容器（如果已有 Elastic Beanstalk 体系，该路径迁移平滑）。使用容器会改变应用的打包与发布方式，但不会根本改变数据库、存储等周边 AWS 服务的使用模式。
- **跨云与开源编排替代品**：
  - **[Kubernetes](https://kubernetes.io/)**：功能最广泛的容器编排生态，主流云厂商均提供托管版本，包括 [Amazon EKS](https://aws.amazon.com/eks/)、[Google Cloud GKE](https://cloud.google.com/kubernetes-engine)、[Azure AKS](https://azure.microsoft.com/en-us/services/kubernetes-service/)、[DigitalOcean Kubernetes](https://www.digitalocean.com/products/kubernetes/) 以及 [Red Hat OpenShift](https://www.redhat.com/en/technologies/cloud-computing/openshift)。
  - **[HashiCorp Nomad](https://www.nomadproject.io/)**：轻量级调度器，与 Consul、Vault 等 HashiCorp 工具链紧密集成，同时支持容器与非容器二进制任务。
- **锁定风险评估**：ECS 的 Task Definition、Service Connect 与 Capacity Provider 属于 AWS 专有 API，无法直接迁移到其他公有云。不过容器镜像本身符合 OCI 标准，应用层代码与 Dockerfile 保持完全可移植性；若无多云硬性要求，ECS 极低的控制平面学习成本和零控制平面费用往往带来更高的工程投入产出比。

## 实战技巧与最佳实践

- **日志驱动与 FireLens 路由**：ECS 支持多种日志驱动（`awslogs`、`awsfirelens`、`splunk`、`fluentd`、`syslog`、`json-file` 等）。使用 [`awslogs`](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/using_awslogs.html) 将容器标准输出写入 CloudWatch Logs 时，务必提前创建对应 Log Group 或显式设置 `awslogs-create-group: "true"`（需为 Execution Role 授 `logs:CreateLogGroup` 权限）。若在 EC2 启动模式下使用 `fluentd` 等非默认驱动，需在 `/etc/ecs/ecs.config` 中配置 `ECS_AVAILABLE_LOGGING_DRIVERS='["awslogs","fluentd"]'` 并重启 ECS Agent（参考 [amazon-ecs-agent#535](https://github.com/aws/amazon-ecs-agent/issues/535)）；在 Fargate 模式下则推荐使用基于 Fluent Bit 的 **FireLens** 侧车将日志低开销转发至 OpenSearch、Datadog 或 S3。
- **EC2 节点磁盘清理优化**：在 EC2 启动模式下，ECS Agent 默认在任务停止 3 小时后清理无用容器，并每 30 分钟扫描清理未引用的旧镜像。高频发布场景下极易撑爆宿主机根卷，建议在 `/etc/ecs/ecs.config` 中调小清理间隔（详见 [Optimizing Disk Usage on Amazon ECS](https://aws.amazon.com/blogs/compute/optimizing-disk-usage-on-amazon-ecs/)）：
  - `ECS_ENGINE_TASK_CLEANUP_WAIT_DURATION=10m`
  - `ECS_IMAGE_CLEANUP_INTERVAL=10m`
  - `ECS_IMAGE_MINIMUM_CLEANUP_AGE=30m`
- **使用 ECS Exec 安全排障**：无需在容器内安装 SSH 守护进程或开放堡垒机端口，开启 `enableExecuteCommand` 后即可通过 AWS Systems Manager（SSM）会话管理器安全进入运行中的容器执行诊断命令，且所有操作记录可审计至 CloudTrail 与 S3/CloudWatch Logs。
- **优雅停机与 ALB 流量摘除**：配置合理的服务 `deregistration_delay`（如 30 秒）与容器 `stopTimeout`（默认 30 秒，最高 120 秒），并确保应用进程捕获 `SIGTERM` 信号完成在途请求，避免滚动发布期间出现 502/504 报错。
- **延伸参考**：J. Cole Morrison 撰写的 ECS 入门概念指南（[The Hitchhiker's Guide to AWS ECS and Docker](https://start.jcolemorrison.com/the-hitchhikers-guide-to-aws-ecs-and-docker/)）与 Convox 总结的早期生产挑战与社区讨论（[ECS Challenges](https://convox.com/blog/ecs-challenges) / [Hacker News 讨论](https://news.ycombinator.com/item?id=11598058)）有助于理解 ECS 架构演进背景。

## 常见坑点、配额与计费限制

{{< callout warning "EC2 模式下 awsvpc 的 ENI 密度上限" >}}
采用 `awsvpc` 模式在 EC2 实例上运行任务时，每个 Task 独占一张 ENI，受限于 EC2 实例规格的最大网卡数量（例如 `t3.medium` 仅支持 3 张 ENI，扣除宿主机主网卡后仅能调度 2 个 Task）。务必在实例属性中开启 **ENI Trunking（`awsvpcTrunking`）**，可将单台兼容实例的 `awsvpc` Task 密度提升数倍。
{{< /callout >}}

- **私有子网拉取镜像与访问 AWS API 的流量费用**：私有子网中的 ECS Task 拉取 ECR 镜像若经过 NAT Gateway，会产生每 GB \$0.045 的数据处理费。高频拉取或大镜像集群应配置 `com.amazonaws.<region>.ecr.api`、`com.amazonaws.<region>.ecr.dkr` Interface VPC Endpoint 以及 S3 Gateway Endpoint（ECR 镜像层实际存储在 S3 中），大幅削减 NAT 流量成本。
- **部署卡死与自动回滚**：当新版本镜像启动崩溃或健康检查持续失败时，ECS 默认可能不断重启任务而消耗资源。建议在 Service 的 `deploymentConfiguration` 中开启 **Deployment Circuit Breaker（部署断路器）并勾选 `rollback: true`**，健康检查连续失败时自动回滚到上一个稳定修订版。
- **核心默认配额（[ECS Service Quotas](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/service-quotas.html)）**：
  - 单账号单 Region 最多 10,000 个 Cluster；单 Cluster 最多 5,000 个 Service；单 Service 最多 5,000 个 Task（均为软配额或可按需调整）。
  - 单个 Task Definition 最多包含 10 个容器定义。
- **计费说明**：ECS 编排控制平面本身免费；EC2 模式按 EC2 实例与 EBS/流量计费；Fargate 模式按 vCPU、内存与额外临时存储按秒计费；ECS Anywhere 按注册的外部实例每小时 \$0.01025 计费。

## 应用示例：典型场景与落地配置

**适用业务场景**：某电商核心订单 API 微服务需要跨双可用区私有子网高可用部署，接入 ALB 承接公网 HTTPS 流量，要求零宿主机运维、基础容量由按需 Fargate 保障、弹性扩缩部分使用 Fargate Spot 降低成本，并开启部署断路器与 ECS Exec 运维通道。

### 注册支持 `awsvpc`、Secrets 注入与健康检查的 Task Definition

将以下内容保存为 `order-api-taskdef.json`（替换账号 ID 与角色 ARN）：

```json
{
  "family": "order-api",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "runtimePlatform": {
    "cpuArchitecture": "ARM64",
    "operatingSystemFamily": "LINUX"
  },
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::123456789012:role/orderApiTaskRole",
  "containerDefinitions": [
    {
      "name": "order-api",
      "image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/order-api:1.4.2",
      "essential": true,
      "portMappings": [
        {
          "name": "http",
          "containerPort": 8080,
          "protocol": "tcp",
          "appProtocol": "http"
        }
      ],
      "secrets": [
        {
          "name": "DB_PASSWORD",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:123456789012:secret:prod/order-db-AbCdEf"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/order-api",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs",
          "awslogs-create-group": "true"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8080/health || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 20
      }
    }
  ]
}
```

### 创建混合 Fargate / Fargate Spot 容量的 ECS Service 并开启 ECS Exec

```bash
# 1. 注册任务定义
aws ecs register-task-definition --cli-input-json file://order-api-taskdef.json

# 2. 创建启用 Fargate + Fargate Spot 策略与自动回滚断路器的服务
aws ecs create-service \
  --cluster prod-microservices \
  --service-name order-api \
  --task-definition order-api \
  --desired-count 4 \
  --capacity-provider-strategy \
      capacityProvider=FARGATE,weight=1,base=2 \
      capacityProvider=FARGATE_SPOT,weight=3 \
  --network-configuration "awsvpcConfiguration={subnets=[subnet-0aaa111,subnet-0bbb222],securityGroups=[sg-0ccc333],assignPublicIp=DISABLED}" \
  --load-balancers "targetGroupArn=arn:aws:elasticloadbalancing:us-east-1:123456789012:targetgroup/order-api-tg/1234567890abcdef,containerName=order-api,containerPort=8080" \
  --deployment-configuration "deploymentCircuitBreaker={enable=true,rollback=true},maximumPercent=200,minimumHealthyPercent=100" \
  --enable-execute-command

# 3. 线上故障时通过 ECS Exec 无 SSH 进入指定容器排查
aws ecs execute-command \
  --cluster prod-microservices \
  --task <task-id> \
  --container order-api \
  --interactive \
  --command "/bin/sh"
```
