---
title: Amazon RDS for MySQL 与 MariaDB
weight: 20
---

## 基础概念与核心机制

- **官方资源**：[RDS for MySQL 用户指南](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_MySQL.html) | [RDS for MariaDB 用户指南](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/CHAP_MariaDB.html) | [MySQL 官方 Performance Schema 文档](https://dev.mysql.com/doc/refman/en/performance-schema.html)

**Amazon RDS for MySQL** 与 **Amazon RDS for MariaDB** 分别提供社区版 MySQL 与 [MariaDB](https://en.wikipedia.org/wiki/MariaDB)（MySQL 创始人主导的开源社区分支）的全托管部署能力。两者共用高度相似的 RDS 管控体验，均支持 Multi-AZ DB Instance、Read Replicas、Blue/Green Deployments 与自动时间点恢复。

### 版本生命周期演进（2025/2026 现状）

早期 RDS 曾提供 MySQL 5.5、5.6、5.7 及 MariaDB 10.0–10.3；经过多年演进，旧版本已全部退出标准支持：

- **MySQL 现行主力版本**：**MySQL 8.0**（标准支持至 2026 年 7 月）与最新长期支持版本 **MySQL 8.4 LTS**（标准支持延续至 2029 年以后，新项目首选）。MySQL 5.7 已于 2024 年 2 月结束标准支持，继续运行将按月收取高昂的 **RDS Extended Support** 费用；5.5/5.6 已彻底退役。
- **MariaDB 现行主力版本**：**MariaDB 10.6 LTS**、**10.11 LTS** 与 **11.4 LTS**（10.0–10.5 已停止标准支持）。

### 底层复制与高可用机制

- **Multi-AZ 同步复制与备份卸载**：传统 Multi-AZ MySQL/MariaDB 实例在底层块存储层通过同步复制机制（早期实现基于 DRBD，现已演进为底层同步 EBS 复制通道）保证零数据丢失（RPO = 0）。开启 Multi-AZ 后，RDS 的每日自动备份快照会自动**从备节点读取**，大幅缓解主库在备份期间的 I/O 抖动与延迟毛刺（参考 [Percona RDS MySQL 生产实践剖析](https://www.percona.com/live/mysql-conference-2014/sessions/rds-mysql-tips-patterns-and-common-pitfalls)）。
- **Binary Log（Binlog）与 GTID 复制**：RDS 支持访问标准[二进制日志（Binary Logs）](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_LogAccess.Concepts.MySQL.html#USER_LogAccess.MySQL.BinaryFormat)以支撑 CDC（如 Debezium、AWS DMS）及跨集群复制。现代 MySQL 8.0/8.4 强烈推荐在参数组开启 **GTID（Global Transaction Identifier）** 模式（`gtid_mode=ON`、`enforce_gtid_consistency=ON`），使主从位点追踪与故障恢复比传统 File + Position 模式更加可靠。

## 选型替代与锁定风险

若业务明确采用 MySQL 协议生态，核心选型决策集中在 **RDS MySQL**、**RDS MariaDB** 与 **Aurora MySQL** 三者之间：

{{< table title="RDS MySQL vs RDS MariaDB vs Aurora MySQL 选型对比" >}}
| 维度 | RDS for MySQL | RDS for MariaDB | Amazon Aurora MySQL |
| --- | --- | --- | --- |
| **引擎特性与生态** | 行业最广泛兼容，MySQL 8.4 LTS 支持稳定 | 社区开源节奏快，内置线程池（Thread Pool）、Aria/ColumnStore 等特性（对比参考 [MariaDB vs MySQL](https://cloudacademy.com/blog/mariadb-vs-mysql-aws-rds/)） | 存储计算分离，最高 128 TiB，Serverless v2、Global Database、Backtrack |
| **高并发与单查询性能** | 受限于单机 EBS 吞吐；小规格单查询延迟表现优秀 | 社区版线程池在高连接数下开销低于社区 MySQL | 高并发吞吐与多副本扩展优势显著；但**单条简单查询延迟未必比普通 RDS 更快**（参考 [Aurora vs MySQL 基准讨论](https://blog.overops.com/benchmarking-aurora-vs-mysql-is-amazons-new-db-really-5x-faster/)） |
| **中小规模成本** | 低（可选 `t4g`/`m7g` 单实例起步） | 低（无商业特性门槛） | 起步成本略高，且 Standard 模式存在按百万次 I/O 计费项 |
| **平台锁定风险** | 低（标准 MySQL 协议与工具链） | 低（开源 MariaDB 生态） | 中等（依赖 Aurora 专有存储、克隆与 Serverless 能力时） |
{{< /table >}}

## 实战技巧与最佳实践

1. **InnoDB 核心参数调优**：
   - `innodb_buffer_pool_size`：RDS 默认按物理内存约 75%（如 `{DBInstanceClassMemory*3/4}`）自动分配；对专用高写入实例，需结合连接数与监控确认无 OOM 风险。
   - `innodb_flush_log_at_trx_commit`：金融交易类强一致场景务必保持默认 `1`（配合 `sync_binlog=1` 实现双 1 持久化）；纯日志类可容忍 1 秒丢失的高写入场景才可考虑调整为 `2`。
   - `binlog_format`：使用 CDC、DMS 或跨库复制时务必设为 `ROW`，并通过存储过程 `CALL mysql.rds_set_configuration('binlog retention hours', 24);` 显式设置 Binlog 保留时长（默认 `NULL` 会在写入后尽快清理，极易导致外部消费者断链）。
2. **日志导出至 CloudWatch Logs 进行慢查询治理**：在 RDS 控制台或 CLI 开启将 `slowquery`、`error`、`general` 与 `audit` 日志直接流式导出至 **Amazon CloudWatch Logs**，结合 `long_query_time=1`（或 `0.5`）与 `log_output=FILE`（切勿使用 `TABLE` 模式，避免 `mysql.slow_log` 表膨胀拖垮磁盘性能）持续排查慢 SQL。
3. **按需开启 Performance Schema**：与社区版 MySQL（5.6.6 起默认开启）不同，RDS 在未启用 Performance Insights 或使用较小规格实例时**默认关闭 Performance Schema**。由于其属于静态参数，启用或关闭均**需要重启 RDS 实例**；若需深度排查锁等待与内存明细，请在低峰期通过参数组或开启 Performance Insights 启用。
4. **使用 Blue/Green Deployments 执行大版本升级**：从 MySQL 5.7 升级至 8.0 或从 8.0 升级至 8.4 LTS 时，原位升级（In-Place Upgrade）停机时间不可控且无法一键回退。使用 **RDS Blue/Green Deployments** 可先在独立绿环境完成升级演练、验证兼容性并预热缓冲池，再以分钟级停机平滑切流。

## 常见坑点、配额与计费限制

{{< callout warning "严禁在生产 RDS 上使用 MyISAM 存储引擎" >}}
RDS 的时间点恢复（PITR）、崩溃安全恢复与在线快照一致性**仅针对事务型 InnoDB 引擎提供保证，不支持 MyISAM 表**。如果库中混用了 MyISAM 表，在线快照极易导致表损坏或数据不一致；若因遗留原因必须保留 MyISAM，执行快照前必须手工执行 `FLUSH TABLES WITH READ LOCK` 锁表刷盘，会直接阻断线上写入。强烈建议全面迁移至 **InnoDB**。
{{< /callout >}}

- **无 `SUPER` 最高权限**：RDS 屏蔽了 MySQL 原生 `SUPER` 权限以保护托管控制面安全，所有涉及主从复制管理、终止会话、刷新 Binlog 或设置保留期的操作，必须改用 AWS 提供的专属存储过程（如 `mysql.rds_kill`、`mysql.rds_start_replication`、`mysql.rds_set_external_master`，完整清单见 [RDS MySQL 存储过程参考](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Appendix.MySQL.SQLRef.html)）。
- **外部非 RDS 副本在 AZ 故障切换后断链**：虽然可以将 RDS MySQL 的数据通过 Binlog 异步复制到自建 EC2 或本地机房的外部 MySQL，但在**未启用 GTID 的传统位点模式下**，一旦 RDS 发生 Multi-AZ 故障转移，新主库的 Binlog 文件名与偏移量会发生重置，导致所有外部自建副本同步直接中断。历史上 RDS 只读副本也不支持手工执行 `CHANGE MASTER TO`，一旦主库切换异常可能需要重建副本；现代生产应全面开启 **GTID 复制** 并优先使用托管 Read Replicas 或 AWS DMS。
- **参数组变量滞后于社区小版本**：绝大多数全局系统变量仅能通过 [DB Parameter Groups](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/USER_WorkingWithParamGroups.html) 修改。历史上社区版在点版本中新增的部分变量（例如 MySQL 5.6.24 引入的 `avoid_temporal_upgrade`）并未向后合入 RDS 同代旧参数组，必须升级至更高大版本参数组方可使用。
- **MySQL 8.0 -> 8.4 认证插件与保留字变更**：MySQL 8.4 默认移除了 `mysql_native_password` 插件的默认启用状态（改用 `caching_sha2_password`）并调整了部分旧参数默认值；升级前务必先在 Blue/Green 绿环境中验证老旧客户端驱动连接兼容性。

## 应用示例：典型场景与落地配置

### 适用业务场景

为生产级 **RDS for MySQL 8.4 LTS** 配置自定义参数组（开启 GTID、慢查询日志与 ROW 格式 Binlog），将慢查询与错误日志实时导出至 CloudWatch Logs，并通过内置存储过程设置 24 小时 Binlog 保留期以供下游 CDC 消费，最后创建 Blue/Green 环境准备零风险大版本升级。

### 最小可运行 AWS CLI 与 SQL 配置示例

```bash
# 1. 创建自定义 MySQL 8.4 参数组并开启 GTID、慢查询与 ROW Binlog
aws rds create-db-parameter-group \
  --db-parameter-group-name prod-mysql84-params \
  --db-parameter-group-family mysql8.4 \
  --description "Production MySQL 8.4 GTID and slow query tuning"

aws rds modify-db-parameter-group \
  --db-parameter-group-name prod-mysql84-params \
  --parameters \
    "ParameterName=gtid_mode,ParameterValue=ON,ApplyMethod=pending-reboot" \
    "ParameterName=enforce_gtid_consistency,ParameterValue=ON,ApplyMethod=pending-reboot" \
    "ParameterName=binlog_format,ParameterValue=ROW,ApplyMethod=pending-reboot" \
    "ParameterName=slow_query_log,ParameterValue=1,ApplyMethod=immediate" \
    "ParameterName=long_query_time,ParameterValue=0.5,ApplyMethod=immediate" \
    "ParameterName=log_output,ParameterValue=FILE,ApplyMethod=immediate"

# 2. 开启日志流式导出至 CloudWatch Logs
aws rds modify-db-instance \
  --db-instance-identifier prod-mysql-main \
  --cloudwatch-logs-export-configuration '{"EnableLogTypes":["error","slowquery"]}' \
  --apply-immediately

# 3. 创建 Blue/Green 部署环境用于平滑升级 MySQL 8.0 -> 8.4
aws rds create-blue-green-deployment \
  --blue-green-deployment-name upgrade-mysql80-to-84 \
  --source arn:aws:rds:us-east-1:123456789012:db:prod-mysql-main \
  --target-engine-version 8.4.3 \
  --target-db-parameter-group-name prod-mysql84-params
```

连接至 RDS 实例后，使用 AWS 托管存储过程设置 Binlog 保留期并排查当前活跃慢会话（替代受限的 `SUPER` 操作）：

```sql
-- 设置 Binlog 保留 24 小时（供 DMS / Debezium CDC 稳定拉取）
CALL mysql.rds_set_configuration('binlog retention hours', 24);
CALL mysql.rds_show_configuration;

-- 检查是否残留不安全的 MyISAM 业务表（返回为空才安全）
SELECT table_schema, table_name, engine
FROM information_schema.tables
WHERE engine = 'MyISAM'
  AND table_schema NOT IN ('mysql', 'information_schema', 'performance_schema', 'sys');
```
