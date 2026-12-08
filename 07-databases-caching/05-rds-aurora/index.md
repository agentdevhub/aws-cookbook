---
title: Amazon Aurora（云原生分布式关系型数据库）
weight: 50
---

## 基础概念与核心机制

- **官方资源**：[Amazon Aurora 主页](https://aws.amazon.com/rds/aurora/) | [Aurora 用户指南](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/) | [常见问答 (FAQ)](https://aws.amazon.com/rds/aurora/faqs/) | [定价说明](https://aws.amazon.com/rds/aurora/pricing/)

**Amazon Aurora** 是 AWS 专为云架构重新设计的分布式、高容错关系型数据库，彻底打破了传统数据库“计算节点绑定本地块存储（EBS）”的物理瓶颈，目前提供 **MySQL 兼容**与 **PostgreSQL 兼容**两大引擎分支。

### 存储计算分离与跨 3 AZ 六副本架构

Aurora 的核心创新在于将数据库日志写入与存储管理下沉至共享的分布式存储层（Cluster Volume）：

- **6 副本跨 3 AZ 自愈存储**：数据自动切分为 10 GB 保护组（Protection Groups），在单个区域内的 **3 个可用区（AZ）各保存 2 份副本，总计 6 份副本**。底层采用法定人数（Quorum）协议：**写入只需 4/6 副本确认即可提交，读取只需 3/6 副本即可完成**。这意味着即使整个可用区彻底中断再加上另一台存储节点故障（丢失 2 副本），集群仍可正常写入；丢失多达 3 副本仍可正常读取。存储节点后台持续检测坏块并自动从健康副本点对点自愈。
- **自动弹性扩缩容至 128 TiB**：存储卷按需以 10 GB 为步长自动增长，上限已从早期的 64 TB 升级至 **128 TiB**，无需人工预估并预分配 EBS 卷容量（且删除数据后支持动态回收未用空间，Dynamic Resizing）。
- **共享存储与毫秒级只读副本**：所有计算节点（1 个 Writer + 最多 15 个 Reader）共享同一份分布式存储卷。写节点不再向备节点复制整页脏数据，仅通过异步极轻量级日志通知 Reader 更新内存缓冲池，使同区域只读副本复制延迟通常低于 **10–20 毫秒**，且故障转移时可实现近乎零数据丢失（RPO = 0）并在通常 30 秒内完成提升。

### 现代四大核心演进特性

1. **Aurora Serverless v2**：细粒度按需自动扩缩计算容量的无服务器部署模式（[Serverless v2 文档](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/aurora-serverless-v2.html)）。计量单位为 **ACU**（Aurora Capacity Unit，1 ACU 约等于 2 GiB 内存及对应 CPU/网络），支持以 **0.5 ACU** 为粒度在秒级从 **0 ACU 扩展至 256 ACU**。自 2024 年底起，Serverless v2 已正式支持**自动缩容至 0 ACU（Auto-Pause）**，闲置时仅支付存储费，特别适合开发测试环境、SaaS 潮汐业务与不可预测的突发流量；且可与预置实例混合存在于同一个 Aurora 集群中。
2. **Aurora I/O-Optimized vs Aurora Standard 计费配置**：
   - **Aurora Standard**（默认）：计算与存储单价较低，但按实际产生的存储 I/O 请求数额外计费（约 \$0.20/百万次请求）。若高写入或全表扫描业务产生海量 I/O，I/O 账单可能暴涨并超过计算费本身。
   - **Aurora I/O-Optimized**：计算实例单价上浮约 **30%**、存储单价上浮（约 \$0.225/GB-月 vs Standard 的 \$0.10/GB-月），但**彻底免除全部 I/O 请求费用**，且可提升高 I/O 吞吐场景的延迟稳定性。经验临界点：**当 I/O 费用超过整个 Aurora 集群总账单的 25% 时，切换为 I/O-Optimized 即可直接省钱且预算完全可预测**（支持在线无停机切换，但每 30 天仅可从 I/O-Optimized 切回 Standard 一次）。
3. **Aurora Global Database（全球数据库）**：基于底层存储级物理异步复制，将主区域数据跨大洲同步至多达 **5 个辅助区域**，典型跨区域复制延迟**小于 1 秒**（RPO < 1 秒，RTO < 1 分钟），支持就近低延迟本地读、跨区域写入转发（Write Forwarding）以及一键计划内主备区域切换（Managed Planned Failover / Switchover）。
4. **Fast Cloning（快速克隆）与 Zero-ETL to Redshift**：
   - **Fast Cloning**：基于写时复制（Copy-on-Write）协议，可在数分钟内将数十 TB 的生产集群克隆为全新独立集群，初始**几乎不占用额外存储空间**，仅对克隆后双方产生差异的数据页计费，极适合上线前压测、大版本升级演练与分析查询。
   - **Zero-ETL 集成**：支持将 Aurora（MySQL/PostgreSQL）的 OLTP 事务变更在秒级自动、无代码管道同步至 **Amazon Redshift**，免除传统自建 ETL/DMS 同步集群的运维负担。

## 选型替代与锁定风险

- **平台锁定评估**：Aurora 在应用接口层保持标准 MySQL 与 PostgreSQL 协议，常规业务 SQL 代码可以平滑迁移至社区版或标准 RDS。但其核心竞争力特性（如 Serverless v2 缩容至 0、Global Database 物理跨区复制、Fast Cloning、Backtrack、Zero-ETL）属于 **AWS 高度专有架构**，一旦运维流程和架构设计深度依赖这些特性，迁移至其他云平台将需要重构容灾与扩展方案。
- **跨云与同类替代**：Google Cloud AlloyDB for PostgreSQL（架构思路最接近 Aurora PostgreSQL）、Azure Cosmos DB for PostgreSQL / Citus、TiDB / CockroachDB / YugabyteDB（面向多云分布式 SQL 的开源/商业替代方案）。

## 实战技巧与最佳实践

1. **利用端点抽象（Cluster / Reader / Custom Endpoints）解耦拓扑**：
   - 写流量固定连接 **Cluster Endpoint**（自动指向当前 Writer）。
   - 常规只读流量连接 **Reader Endpoint**（DNS 轮询分发至所有 Reader）。
   - 分析或大查询流量应创建独立的 **Custom Endpoint**，仅绑定大规格只读实例，防止重查询拖垮服务线上交易的 Reader 节点。
2. **至少部署 1 个 Writer + 1 个跨 AZ Reader 实现真高可用**：虽然 Aurora 的存储层天然跨 3 AZ 6 副本高可用，但如果计算层只启动了 1 个 Writer 实例，当该 AZ 计算宿主机宕机时，AWS 需要重新拉起新实例（恢复耗时可能达 5–10 分钟）。生产环境至少应在另一可用区部署 1 台 Reader（并配置 Failover Priority Tier 0）实现 30 秒内秒级自动切换。
3. **合理组合 Serverless v2 与 Provisioned 实例**：可将稳态主库设为享受 Reserved Instance 折扣的 Provisioned 实例，同时将一个或多个只读副本设为 **Aurora Serverless v2**（配置 `min=0.5` 或 `0` ACU）以吸收突发报表或大促只读波峰，兼顾成本与弹性。
4. **使用 Cost Explorer 定期审计 Standard 与 I/O-Optimized 性价比**：观察集群月度账单中 `Aurora:StorageIOUsage` 占比，一旦稳定突破 25% 立即切换为 `aurora-iopt1`（I/O-Optimized）。

## 常见坑点、配额与计费限制

{{< callout warning "Aurora Standard 模式的隐性 I/O 账单暴雷风险" >}}
许多团队从普通 RDS 迁移至 Aurora Standard 后，发现总账单不降反升，根源往往在于忽略了 **Storage I/O 请求计费**。当业务存在缺失索引导致的大表全扫描、低效 ORM 查询或高频小事务写入时，单月轻松产生数十亿次存储 I/O，按 \$0.20/百万次计算可能额外产生数百至数千美元账单。排查手段：定期检查 CloudWatch 的 `VolumeReadIOPs` 与 `VolumeWriteIOPs` 指标，优先优化缺失索引与缓冲池命中率，若业务本质即 I/O 密集型则果断切换为 **Aurora I/O-Optimized**。
{{< /callout >}}

- **Reader Endpoint 是基于 DNS 轮询而非七层负载均衡**：`Reader Endpoint` 在应用维持长连接（如连接池初始化阶段）时，可能导致所有新连接长时间倾斜打向同一台 Reader。高并发读分离架构应使用支持集群拓扑感知的客户端驱动（如 **AWS Advanced JDBC Wrapper** / `aws-advanced-python-wrapper`），或将短连接接入 **RDS Proxy** 只读端点。
- **Serverless v2 从 0 ACU 唤醒存在冷启动延迟**：虽然 Serverless v2 支持自动暂停至 0 ACU 节省闲置成本，但首次收到新连接唤醒通常需要约 **15 秒**左右，适合开发测试与内部低频工具；面向公网的低延迟生产 API 建议将 `MinCapacity` 设为 `0.5` ACU 及以上以避免冷启超时。
- **单 Writer 写入瓶颈依然存在**：除 Aurora PostgreSQL Limitless Database（分布式分片版）外，标准 Aurora 集群同一时刻仍只有 **1 个 Writer 节点**承担全部写事务，写扩展仍主要依赖垂直升配（Scale-Up，最高至大规格 `r7g`/`r8g`）。
- **备份存储超额计费与快照清理**：Aurora 免费提供等同于集群总存储容量 100% 的自动备份存储空间；超出部分或长期留存的手动快照均按每 GB 每月额外计费。

## 应用示例：典型场景与落地配置

### 适用业务场景

对应第 7 章导读中的高并发数据层联动架构（见[第 7 章导读](../_index.md)），创建一个采用 **Aurora I/O-Optimized** 存储配置的 **Aurora PostgreSQL 集群**，主写节点采用预置 Graviton 实例（保障稳态写入与 RI 折扣），并搭配一个可自动弹性伸缩的 **Aurora Serverless v2** 只读节点承接突发只读流量，同时演示一键 Fast Cloning 供测试验证。

### 最小可运行 AWS CLI 配置示例

```bash
# 1. 创建 Aurora I/O-Optimized 集群并配置 Serverless v2 弹性区间（0.5 ~ 16 ACU）
aws rds create-db-cluster \
  --db-cluster-identifier prod-core-aurora \
  --engine aurora-postgresql \
  --engine-version 16.4 \
  --storage-type aurora-iopt1 \
  --master-username dbadmin \
  --manage-master-user-password \
  --db-subnet-group-name prod-db-private-subnets \
  --vpc-security-group-ids sg-0123456789abcdef0 \
  --storage-encrypted \
  --backup-retention-period 14 \
  --serverless-v2-scaling-configuration MinCapacity=0.5,MaxCapacity=16 \
  --deletion-protection

# 2. 在 AZ-A 添加稳态预置写节点（Graviton）
aws rds create-db-instance \
  --db-instance-identifier prod-core-aurora-writer \
  --db-cluster-identifier prod-core-aurora \
  --engine aurora-postgresql \
  --db-instance-class db.r7g.large \
  --availability-zone us-east-1a

# 3. 在 AZ-B 添加 Serverless v2 弹性只读节点（高可用备选 + 自动吸收读波峰）
aws rds create-db-instance \
  --db-instance-identifier prod-core-aurora-reader-sv2 \
  --db-cluster-identifier prod-core-aurora \
  --engine aurora-postgresql \
  --db-instance-class db.serverless \
  --availability-zone us-east-1b

# 4. 利用 Copy-on-Write Fast Cloning 分钟级克隆生产集群用于压测验证
aws rds restore-db-cluster-to-point-in-time \
  --db-cluster-identifier staging-perf-clone \
  --source-db-cluster-identifier prod-core-aurora \
  --restore-type copy-on-write \
  --use-latest-restorable-time \
  --db-subnet-group-name prod-db-private-subnets
```
