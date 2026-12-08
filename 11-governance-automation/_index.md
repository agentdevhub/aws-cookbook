---
title: 可观测性、基础设施编排与运维自动化
weight: 110
part_id: part-integration-data-iot
---

## 章节概览与自动化闭环

在规模化生产环境中，仅依靠 AWS 控制台手工点击创建资源和登录 SSH 排查故障无法满足稳定性、合规审计与多环境一致性要求。本章聚焦云上运维与治理的三大支柱：以 **AWS CloudFormation** 为核心的声明式基础设施即代码（IaC）编排、以 **Amazon CloudWatch** 为核心的统一可观测性与复合告警体系，以及从已退役的 **AWS OpsWorks** 演进至 **AWS Systems Manager（SSM）** 的无代理配置基线管理与自动自愈能力。

{{< figure src="arch-observability-iac.svg" caption="CloudFormation 声明式编排、CloudWatch 可观测性与 SNS/Systems Manager 自动自愈联动架构" >}}

上图完整呈现了“声明式交付 -> 统一观测 -> 复合告警 -> 自动化自愈”的生产闭环：

1. **声明式基础设施编排（AWS CloudFormation）**：研发与运维团队将网络、计算、数据库与 IAM 权限定义在 Git 管理的 YAML 模板或 AWS CDK 代码中，通过 `Change Set` 预览变更差异后由 CloudFormation 统一创建与更新受管基础设施（EC2、ECS、RDS 等），并定期通过 `Drift Detection` 检测人工绕过模板的配置漂移。
2. **实例配置基线与补丁治理（AWS Systems Manager）**：替代已于 2024 年全面退役的 AWS OpsWorks，借助 **SSM State Manager**、**Patch Manager** 与 **Parameter Store** 对纳管 EC2 与混合云主机持续施加软件包、安全基线与配置状态，全程免暴露 SSH 端口。
3. **指标、日志与链路统一观测（Amazon CloudWatch）**：通过 Unified CloudWatch Agent、嵌入式指标格式（EMF）与 Application Signals 汇集基础设施指标、操作系统内存/磁盘数据与结构化应用日志；借助 **CloudWatch Logs Insights** 实现秒级交互式日志检索。
4. **降噪告警与事件自愈（Composite Alarms + SNS + Lambda / SSM Automation）**：使用 **Composite Alarms** 对多个底层指标告警进行布尔逻辑聚合，过滤单点抖动噪音；真实故障触发后经由 Amazon SNS 同步分发给值班团队，并自动调用 Lambda 或 **SSM Automation Runbook** 执行故障实例隔离、服务重启或容量拉起。

## 核心服务定位与演进对照

{{< table title="第 11 章可观测性、IaC 与运维自动化服务定位表" >}}
| 服务名称 | 生命周期状态 | 核心职责 | 典型协同组件 |
|---|---|---|---|
| Amazon CloudWatch | 活跃核心服务 | 指标采集、日志存储与检索、APM 追踪、单指标与复合告警 | Unified Agent、EventBridge、SNS、Logs Insights、Application Signals |
| AWS CloudFormation | 活跃核心服务 | AWS 原生声明式 IaC 引擎、跨账号多区域 StackSets 与漂移检测 | AWS CDK、AWS SAM、Change Sets、Lambda Custom Resources |
| AWS OpsWorks | **已全面退役（2024 年 3–5 月 EOL）** | 历史上基于 Chef / Puppet 的托管配置管理与 Stack 编排服务 | **现代替代**：AWS Systems Manager（State Manager / Automation）+ CloudFormation + ASG |
{{< /table >}}
