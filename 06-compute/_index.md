---
title: 弹性计算与批处理服务
weight: 60
part_id: part-compute-data
---

## 章节导读与服务全景

计算层决定了业务代码在 AWS 中的运行方式、扩容速度、隔离边界与成本结构。本章聚焦于虚拟机与托管批处理计算体系，涵盖从底层虚拟服务器 `Amazon EC2`、不可变系统镜像 `AMI`、自动化弹性集群 `EC2 Auto Scaling`，到托管 PaaS 平台 `AWS Elastic Beanstalk` 与大规模离线计算调度器 `AWS Batch`。

{{< table title="第 6 章计算服务定位与适用场景对比" >}}
| 服务名称 | 核心抽象层级 | 典型业务场景 | 额外管理费用 |
| --- | --- | --- | --- |
| **Amazon EC2** | IaaS 虚拟服务器 / 裸金属 | 通用 Web/后端服务、数据库自建、GPU 训练推理、特定内核或合规隔离负载 | 无（按实例时长、存储与流量计费） |
| **Amazon Machine Images (AMI)** | 不可变系统镜像模板 | 预装安全补丁与运行时依赖的 Golden AMI、快速扩容启动、跨区域环境复制 | 无（仅支付底层 EBS 快照存储费） |
| **EC2 Auto Scaling** | 跨 AZ 实例组弹性编排 | 无状态 Web 集群自动扩缩、故障节点自动替换、On-Demand 与 Spot 混合容量调度 | 无（按底层 EC2 与 CloudWatch 计费） |
| **AWS Elastic Beanstalk** | 托管 PaaS 应用部署 | 传统单体 Web 应用快速上线、无需手动编排 ALB/ASG/部署流的小团队 | 无（按底层 EC2/ALB/S3/RDS 计费） |
| **AWS Batch** | 托管容器批处理调度 | 离线 ETL、基因测序、金融蒙特卡洛模拟、大规模视频转码与 ML 批量推理 | 无（按 EC2/Spot/Fargate/EKS 资源计费） |
{{< /table >}}

## 黄金镜像流水线与跨可用区弹性计算联动

在生产环境中，直接通过 SSH 手动维护单台 EC2 实例会导致配置漂移与扩容缓慢。成熟的计算架构通常遵循不可变基础设施模式：将系统补丁、运行时依赖与监控代理预装进 Golden AMI，由 Launch Template 强制安全基线（如 `IMDSv2`），再交由跨可用区的 Auto Scaling Group 自动维护容量与自愈。

{{< figure src="arch-compute-asg-ami.svg" caption="Golden AMI 构建流水线与跨可用区 EC2 Auto Scaling 弹性计算架构" >}}

上图展示了本章核心服务的标准生产联动链路：

1. **不可变镜像构建阶段**：代码仓库与 Ansible/构建脚本触发 `EC2 Image Builder`，自动拉起临时构建机完成安全加固与依赖打包，产出带版本号与标签的 `Golden AMI`（预装依赖与补丁）。
2. **启动模板与滚动刷新**：镜像通过测试后自动生成新版本 `Launch Template`（固定 Graviton 实例族、安全组与 `IMDSv2` 强制要求），并通过 `Instance Refresh` 触发 `EC2 Auto Scaling Group` 的滚动替换，避免直接登录线上机器修改配置。
3. **跨可用区弹性流量分发**：外部客户端 HTTPS 请求先进入 `Application Load Balancer`，由 ALB 执行健康检查并将流量跨 `Availability Zone A` 与 `Availability Zone B` 均匀分发至后端 `EC2 (Graviton)` 实例（每台实例挂载独立的 `EBS gp3` 卷，并结合 On-Demand 保底与 Spot 降本）。
4. **指标闭环扩缩容**：各实例将 CPU 利用率与 ALB 单目标请求数上报至 `CloudWatch`；触发告警后由 Auto Scaling Group 结合 `Target Tracking` 与 `Warm Pool` 完成秒级扩容或低峰缩容。

{{< callout tip "架构演进路径提示" >}}
若团队已全面容器化或希望彻底摆脱操作系统补丁维护，可在阅读本章掌握底层 EC2 与弹性伸缩原理后，继续结合第 8 章的 `Amazon ECS`、`Amazon EKS`、`AWS Fargate` 与 `AWS Lambda` 进行计算平台选型。
{{< /callout >}}
