---
title: 托管数据库与内存缓存服务
weight: 70
part_id: part-compute-data
---

## 章节导读与数据层选型全景

数据层往往是分布式系统中状态最重、迁移风险最高且最容易成为性能瓶颈的环节。本章围绕 AWS 核心托管数据服务展开，覆盖传统关系型数据库托管平台 **Amazon RDS**（含 MySQL、MariaDB、PostgreSQL、SQL Server 引擎专项解析）、云原生分布式关系型数据库 **Amazon Aurora**（MySQL 与 PostgreSQL 兼容版）、全托管 Serverless NoSQL 数据库 **Amazon DynamoDB**，以及亚毫秒级内存缓存服务 **Amazon ElastiCache**（全面演进至 Valkey、Serverless、Redis OSS 与 Memcached）。

{{< table title="第 7 章核心数据服务选型矩阵" >}}
| 服务类别 | 代表服务 / 引擎 | 底层架构特征 | 典型适用场景 |
| --- | --- | --- | --- |
| **托管关系型数据库** | Amazon RDS（MySQL / MariaDB / PostgreSQL / SQL Server / Oracle） | 计算与 EBS 块存储强绑定，支持 Multi-AZ 与异步 Read Replicas | 既有开源/商业关系型数据库平滑上云、中等规模 OLTP 交易、强依赖最新社区小版本或特定商业许可 |
| **云原生分布式关系型** | Amazon Aurora（MySQL / PostgreSQL 兼容） | 存储与计算彻底分离，跨 3 AZ 维护 6 副本自愈存储（最高 128 TiB），支持 Serverless v2 与 Global Database | 高并发核心 OLTP、毫秒级只读扩展、跨区域容灾（RPO < 1 秒）、频繁克隆与零 ETL 对接 Redshift |
| **全托管键值与宽列 NoSQL** | Amazon DynamoDB | 无服务器分区水平扩展，单表毫秒级读写，内置 Streams CDC、TTL 与多区域双活 Global Tables | 互联网级超高并发（会话、购物车、订单状态、游戏榜单、元数据索引）、无服务器架构事件源 |
| **托管内存数据存储** | Amazon ElastiCache（Valkey / Redis OSS / Memcached） | 纯内存存储，亚毫秒级响应，支持 Serverless 与跨 AZ 自动故障转移 | 热点读缓存（Cache-Aside）、分布式锁、限流计数器、排行榜、会话存储与数据库防击穿 |
{{< /table >}}

## 高并发数据层联动架构

在真实生产环境中，单一数据库很少孤立承载全部读写与分析流量。常见的高并发演进路径是构建“内存缓存挡热点 + 连接池防雪崩 + 读写分离扩吞吐 + 零 ETL 卸分析”的多层联动体系。

{{< figure src="arch-rds-aurora-cache.svg" caption="高并发数据层联动架构：ElastiCache 缓存、RDS Proxy 连接池、Aurora 读写分离与 S3/Redshift 导出" >}}

上图展示了部署在 VPC 私有子网中的典型高并发数据层协同路径：

1. **热点缓存层（Cache-Aside）**：无状态应用层（`ECS / Lambda 应用实例`）优先访问 `ElastiCache (Valkey / Redis Replication Group)`，写操作及强一致读访问位于 `AZ-A` 的 Primary 节点，高并发只读请求分流至 `AZ-B` 的 Replica 节点（主从异步复制），拦截 80% 以上的重复查询。
2. **连接池复用与平滑切换**：对于 Lambda 或弹性扩容的 ECS 产生的大量高并发短连接，流量先汇聚至 `RDS Proxy`，由其复用底层数据库连接，避免数据库内存因连接风暴耗尽，并在故障切换时缩短应用重连中断时间。
3. **存储计算分离与读写分离**：`Amazon Aurora Cluster` 底层采用跨 3 AZ 维护 6 副本的共享存储卷；写端点固定指向 `AZ-A` 的 `Aurora Writer`，读端点路由至 `AZ-B` 及自动扩展的 `Aurora Reader` 集群，实现毫秒级复制延迟与高并发只读扩展。
4. **冷归档与实时分析卸载**：历史数据与快照定期导出 Parquet 文件落盘 `Amazon S3` 供数据湖分析；实时 OLAP 报表需求则通过 `Zero-ETL` 管道近实时同步至 `Amazon Redshift`，避免复杂聚合查询拖垮线上 OLTP 主库。
