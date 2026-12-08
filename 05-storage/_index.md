---
title: 云存储服务
weight: 50
part_id: part-foundation
---

## 本章定位与三大存储范式选型

AWS 的核心存储服务围绕三种底层访问协议与一致性模型展开，分别对应不同的 I/O 特征、故障域与成本曲线：

{{< table title="AWS 三大核心存储范式选型速览" >}}
| 存储范式 | 代表服务 | 访问协议 | 故障域与并发性 | 典型适用场景 |
|---|---|---|---|---|
| 对象存储（Object） | Amazon S3、S3 Glacier 系列 | HTTP/HTTPS REST API | 区域级（跨 ≥3 AZ，11 个 9 持久性）；无并发上限 | 静态资源、数据湖、媒体文件、备份与冷归档 |
| 块存储（Block） | Amazon EBS | 虚拟块设备（NVMe / Block） | 单可用区（单 AZ 内多副本）；通常挂载至单台 EC2 | 系统盘、自建数据库数据盘、低延迟随机读写 |
| 共享文件存储（File） | Amazon EFS | NFSv4.0 / NFSv4.1（POSIX） | 跨可用区（Standard）或单可用区（One Zone）；支持数千节点并发挂载 | 多节点共享配置、CMS/媒体共享目录、容器与 Lambda 持久化卷 |
{{< /table >}}

{{< figure src="arch-storage-lifecycle.svg" caption="对象存储生命周期自动沉降、EBS 块存储与跨可用区 EFS 共享文件存储联动架构" >}}

上图展示了三类存储在典型生产架构中的分工与数据流向：

- **对象存储自动分层沉降**：终端用户经 CloudFront（通过 OAC 私有签名）读取热数据层 `S3 Standard`（0–30 天）；后台由 S3 Lifecycle 策略按访问冷热自动沉降，30 天后转入 `S3 Intelligent-Tiering` 或 `Standard-IA`，90 天后归档至 `S3 Glacier Flexible Retrieval`，365 天后转入极低价的 `S3 Glacier Deep Archive`，全程由 AWS KMS（SSE-KMS）统一加密保护。
- **单 AZ 块存储与 S3 快照联动**：AZ-A 内的 EC2 实例挂载高 IOPS 的 `EBS gp3` 块存储卷承载本地随机读写，同时通过定时增量 Snapshot 异步备份至高持久性的 Amazon S3，弥补 EBS 单卷年故障率相对较高的短板。
- **跨 AZ 共享文件系统**：位于 AZ-A 的 EC2 与位于 AZ-B 的 EC2/ECS 任务分别通过各可用区内的 Mount Target（NFSv4）并发挂载同一个 Amazon EFS 文件系统，实现跨可用区共享目录与一致性读写。

## 阅读顺序与服务索引

本章按「对象存储（S3）-> 冷归档分层（S3 Glacier）-> 弹性块存储（EBS）-> 弹性网络文件系统（EFS）」的顺序展开，完整涵盖跨存储服务定量对照表并对齐 2025/2026 最新规格与价格。
