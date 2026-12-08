---
title: Amazon ElastiCache（Valkey、Redis OSS 与 Memcached）
weight: 90
---

## 基础概念与核心机制

- **官方资源**：[ElastiCache 主页](https://aws.amazon.com/elasticache/) | [Valkey 用户指南](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/WhatIs.html) | [Redis OSS 用户指南](https://docs.aws.amazon.com/AmazonElastiCache/latest/red-ug/index.html) | [Memcached 用户指南](https://docs.aws.amazon.com/AmazonElastiCache/latest/mem-ug/index.html) | [常见问答 (FAQ)](https://aws.amazon.com/elasticache/faqs/) | [定价说明](https://aws.amazon.com/elasticache/pricing/)

**Amazon ElastiCache** 是 AWS 全托管内存缓存与数据存储服务，提供亚毫秒级（微秒级）读取延迟，广泛用于缓解后端关系型数据库读压力、缓存昂贵计算结果、存储用户会话、分布式锁、限流器与实时排行榜。AWS 自动接管集群供给、内核安全补丁、监控告警与故障切换，应用只需通过标准原生协议客户端直连集群终端节点即可。

### 重大架构与引擎演进：ElastiCache for Valkey 与 ElastiCache Serverless

2024 年 3 月 Redis 官方变更开源协议后，Linux 基金会联合 AWS 等厂商发起了完全开源（BSD-3-Clause）的分支项目 **Valkey**。目前 ElastiCache 全面支持三大引擎与两种部署形态：

1. **Amazon ElastiCache for Valkey（当前新项目首选引擎）**：
   - 支持 **Valkey 7.2 与 Valkey 8.0**（Valkey 8.0 进一步引入了多线程 I/O 增强与更高内存效率，单节点吞吐大幅提升）。
   - **与 Redis OSS 7.2 保持 100% 协议与客户端无缝兼容**，所有现有 `redis-py`、`ioredis`、`Lettuce`/`Jedis`、`go-redis` 客户端无需修改一行代码即可直接连接。
   - **显著降价优势**：AWS 为 ElastiCache for Valkey 提供极具竞争力的官方定价，**节点型（Node-Based）部署比同规格 Redis OSS 便宜约 20%，Serverless 部署比 Redis OSS 便宜约 33%**（且数据存储最低计量门槛从 1 GB 降至 100 MB）。存量 ElastiCache for Redis OSS 集群支持**在线零停机原地升级切换至 Valkey**。
2. **Amazon ElastiCache Serverless（无服务器模式）**：
   - 支持 Valkey、Redis OSS 与 Memcached，彻底免去节点规格选型、分片规划、扩缩容与集群重平衡（Rebalancing）运维。
   - 底层内置跨多可用区高可用，按实际存储数据量（**GB-小时**）与计算请求消耗（**ECPU**，ElastiCache Processing Units）精确计费，可在毫秒级响应突发流量扩缩，非常适合流量波动大、中小规模或团队无专职缓存 DBA 的场景。
3. **节点型部署（Self-Designed / Node-Based）**：
   - **Valkey / Redis OSS（Cluster Mode Disabled）**：单个分片（1 个 Primary + 最多 5 个跨 AZ Read Replicas），支持读写分离与 Multi-AZ 自动故障转移，但写容量受限于单台主节点内存与 CPU。
   - **Valkey / Redis OSS（Cluster Mode Enabled）**：支持水平分片（最多 **500 个分片**，每个分片可配最多 5 个只读副本），通过 16,384 个哈希槽（Hash Slots）实现 TB 级内存与千万级 QPS 读写线性扩展。
   - **Memcached**：纯粹的多线程无状态键值（Key/Value）缓存引擎，无持久化、无主从复制与自动故障转移（节点故障时仅缓存失效穿透回源），但协议极简且原生多核扩展良好，支持最高 60 节点水平扩展（详见[引擎选型官方文档](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/SelectEngine.html)）。

{{< table title="ElastiCache 三大引擎核心能力对比" >}}
| 能力维度 | Valkey（推荐） | Redis OSS | Memcached |
| --- | --- | --- | --- |
| **数据结构** | 丰富（String/Hash/List/Set/ZSet/Stream/Bitmap/Geo/Bloom 等） | 同 Valkey（滞留于 7.1 开源版本线） | 仅简单纯文本/二进制 Key-Value |
| **持久化与备份** | 支持 RDB 快照与 AOF 持久化、S3 备份导出 | 支持 RDB/AOF 与快照 | 不支持持久化与备份 |
| **高可用与复制** | 支持 Multi-AZ 自动故障转移与读写分离 | 支持 Multi-AZ 自动故障转移与读写分离 | 无复制与故障转移（节点宕机缓存丢失） |
| **多线程与性价比** | Valkey 8.0 强化多线程 I/O；**比 Redis OSS 便宜 20%–33%** | 价格高于 Valkey，不再跟进 Redis 7.4+ 非开源新特性 | 天然多线程，纯简单 K/V 场景开销极低 |
{{< /table >}}

## 选型替代与锁定风险

ElastiCache 对外暴露 100% 标准的 Valkey / Redis / Memcached 通信协议，**业务逻辑层几乎零锁定**，随时可平滑迁出至自建 EC2/Kubernetes 集群或第三方托管服务。

- **AWS 内部替代对比**：
  - **Amazon MemoryDB for Valkey / Redis**：当业务不仅需要微秒级缓存，还要求**持久耐用不丢数据（主数据库级别的多 AZ 事务日志持久化）** 时，应选用 MemoryDB 而非 ElastiCache（ElastiCache 即使开启 AOF/Multi-AZ 仍属异步复制，极端切换仍可能丢失毫秒级尾数据）。
  - **DynamoDB + DAX**：如果数据主库已是 DynamoDB 且仅需为其提速热点读，直接挂载 DAX 可免去手动维护双写一致性的 Cache-Aside 逻辑。
- **跨云与外部替代**：Google Cloud Memorystore、Azure Cache for Redis、Upstash、Redis Cloud，或在 EC2/EKS 上自建 Valkey Cluster。

## 实战技巧与最佳实践

1. **优先选择 Valkey 替代 Redis OSS，并根据流量曲线决定 Serverless vs Node-Based**：
   - 全新项目直接启用 **Valkey 8.0**，既有 Redis OSS 集群尽快通过零停机引擎修改切换至 Valkey，立省 20%–33% 成本且获得持续的社区安全更新。
   - 开发测试环境、流量波峰波谷剧烈或内存占用低于数十 GB 的服务，优先评估 **ElastiCache Serverless**；长期 7×24 高稳态吞吐（持续高 ECPU 消耗）的大型核心缓存，采用 **Node-Based Graviton 实例（如 `cache.r7g`）+ Reserved Nodes** 往往总成本更低。
2. **启用 Multi-AZ 与 Automatic Failover（节点型生产必选）**：生产环境切忌只建单节点 Valkey/Redis。至少配置跨 2 个可用区的 Replication Group（1 Primary + 1–2 Replicas）并开启 **Multi-AZ with Auto-Failover**，确保主节点故障时在数十秒内自动选主并更新 Primary Endpoint DNS。
3. **合理规划节点规格与客户端自动发现**：节点型部署务必结合内存工作集与网络带宽挑选实例规格（[缓存节点规格选型指南](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/CacheNodes.SelectSize.html)）。对于 Memcached 节点型集群，普通开源客户端无法自动感知节点增删，建议使用 AWS 提供的增强客户端开启 **[Auto Discovery](https://docs.aws.amazon.com/AmazonElastiCache/latest/mem-ug/AutoDiscovery.html)** 动态刷新节点拓扑。
4. **开启传输加密（In-Transit TLS）、静态加密与 RBAC/IAM 认证**：虽然 ElastiCache 运行在 VPC 私有子网，但生产环境仍建议开启 `TransitEncryptionEnabled=true`、静态加密以及 Valkey/Redis 6+ 的 **RBAC User Group** 或 **IAM 身份认证**，替代早期单一静态 `AUTH` 共享口令。
5. **用独立 CloudFormation / Terraform Stack 隔离缓存基础设施**：由于节点型 ElastiCache 在部分拓扑变更（如在 Cluster Mode Disabled 与 Enabled 之间切换、更换子网组或部分[扩缩容限制](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/Scaling.html)）时无法原地更新而必须替换重建，**务必将 ElastiCache 拆分为独立的 CloudFormation Stack**（避免与核心 VPC、RDS 或应用服务混在同一个 Stack 中导致整体卡死在不可更新状态），便于随时蓝绿拉起新缓存栈平滑切换。

## 常见坑点、配额与计费限制

{{< callout warning "`reserved-memory-percent` 预留内存与驱逐策略（Eviction）陷阱" >}}
在节点型 Valkey/Redis 中，后台执行 RDB 快照或主从同步（`BGSAVE`/`fork`）会触发操作系统写时复制（Copy-on-Write, COW）。AWS 通过参数 **`reserved-memory-percent`**（默认**25%**）强制保留四分之一节点内存专供后台非数据开销使用，这意味着一台 13 GB 内存的节点实际可用于存放业务数据的 `maxmemory` 上限仅约 9.7 GB！
- 若业务写入触发 `maxmemory` 上限，默认驱逐策略为 `volatile-lru`（仅驱逐设置了 TTL 的 Key）；如果大量 Key **未设置 TTL**，缓存将直接返回 `OOM command not allowed when used memory > 'maxmemory'` 报错导致应用写入崩溃！
- 纯缓存场景（Cache-Aside）务必将 `maxmemory-policy` 设为 `allkeys-lru` 或 `allkeys-lfu`，并监控 CloudWatch 的 `DatabaseMemoryUsagePercentage` 与 `Evictions` 指标。
{{< /callout >}}

- **Serverless 模式 ECPU 突发账单核算**：ElastiCache Serverless 按请求复杂度与数据大小折算 ECPU（每读/写 1 KB 约消耗 1 ECPU，但 `KEYS *`、大 Hash `HGETALL`、超大 List `LRANGE 0 -1` 等 O(N) 复杂命令会消耗成百上千 ECPU）。上线 Serverless 前务必禁止慢/大 Key 命令，避免单个 `KEYS *` 扫描引发天价 ECPU 账单。
- **单线程命令阻塞与热 Key（Hot Key）倾斜**：在 Valkey/Redis 中执行 `KEYS *`、`FLUSHALL`（未加 `ASYNC`）或操作包含数十万元素的大集合会阻塞主执行线程，引发全集群延迟雪崩。应改用 `SCAN`、`UNLINK` 异步删除，并在 Cluster Mode Enabled 下避免单个 Hot Key 将全部 QPS 集中在单一分片。
- **无法从公网直接访问**：ElastiCache 强制运行于 VPC 私有子网内且不分配公网 IP（安全设计）。本地开发调试切勿暴露公网代理，应通过同 VPC 的 EC2 跳板机（SSM Session Manager 端口转发）或 VPN/Direct Connect 访问。
- **缓存雪崩与穿透防护**：大批量热点 Key 切忌设置完全一致的过期 TTL（应叠加随机抖动 Jitter，例如 `3600 + random(0, 300)` 秒），防止同一秒集体失效导致海量请求击穿直打后端 RDS/Aurora。

## 应用示例：典型场景与落地配置

### 适用业务场景

为微服务架构快速部署高可用的 **Amazon ElastiCache for Valkey Serverless** 缓存（免容量规划、默认跨 AZ 高可用、成本比 Redis OSS Serverless 低 33%），并通过 Python `redis-py` 实现带随机 TTL 抖动的标准 **Cache-Aside** 读写逻辑。

### 最小可运行 AWS CLI 与 Python 客户端示例

```bash
# 创建 ElastiCache for Valkey 8 Serverless 缓存（自动跨 AZ + 传输加密 + 内存与 ECPU 上限保护）
aws elasticache create-serverless-cache \
  --serverless-cache-name prod-catalog-valkey \
  --engine valkey \
  --major-engine-version 8 \
  --subnet-ids subnet-aza012345 subnet-azb678901 \
  --security-group-ids sg-0123456789abcdef0 \
  --cache-usage-limits '{
    "DataStorage": {"Maximum": 20, "Unit": "GB"},
    "ECPUPerSecond": {"Maximum": 10000}
  }'

# 如需节点型部署（适合极高稳态吞吐），创建 Valkey 8 Multi-AZ Replication Group：
aws elasticache create-replication-group \
  --replication-group-id prod-session-valkey-rg \
  --replication-group-description "Valkey 8 Multi-AZ cache with Auto-Failover" \
  --engine valkey \
  --engine-version 8.0 \
  --cache-node-type cache.r7g.large \
  --num-cache-clusters 2 \
  --automatic-failover-enabled \
  --multi-az-enabled \
  --transit-encryption-enabled \
  --at-rest-encryption-enabled \
  --cache-subnet-group-name prod-cache-private-subnets \
  --security-group-ids sg-0123456789abcdef0
```

在应用容器（ECS / Lambda）中使用标准 `redis-py`（100% 兼容 Valkey 协议）执行带随机抖动 TTL 的 Cache-Aside 查询：

```python
import json
import random
import redis

# 连接 ElastiCache for Valkey Serverless 终端节点（启用 TLS 与超时保护）
cache = redis.Redis(
    host="prod-catalog-valkey-abc123.serverless.use1.cache.amazonaws.com",
    port=6379,
    ssl=True,
    decode_responses=True,
    socket_connect_timeout=1.0,
    socket_timeout=0.5,
)

def get_product_cached(sku_id: str, fetch_from_aurora) -> dict:
    key = f"catalog:sku:{sku_id}"
    cached = cache.get(key)
    if cached is not None:
        return json.loads(cached)

    # 缓存未命中：回源 Aurora 读取，并写入带随机抖动的 TTL 防止集体过期雪崩
    product = fetch_from_aurora(sku_id)
    ttl_seconds = 600 + random.randint(0, 120)
    cache.setex(key, ttl_seconds, json.dumps(product))
    return product
```
