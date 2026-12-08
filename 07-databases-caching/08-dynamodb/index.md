---
title: Amazon DynamoDB（全托管 NoSQL 数据库）
weight: 80
---

## 基础概念与核心机制

- **官方资源**：[DynamoDB 主页](https://aws.amazon.com/dynamodb/) | [开发者指南](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/) | [常见问答 (FAQ)](https://aws.amazon.com/dynamodb/faqs/) | [定价说明](https://aws.amazon.com/dynamodb/pricing/)

**Amazon DynamoDB** 是 AWS 全托管无服务器键值与宽列 NoSQL 数据库，主打可预测的个位数毫秒级读写延迟、无上限水平扩展以及跨 3 个可用区自动多副本容错。DynamoDB 无需管理实例、磁盘或补丁，直接通过 HTTPS API（基于 IAM 鉴权）调用，按**吞吐量（读写请求）** 与**存储容量**计费。

### 数据模型、主键与二级索引

- **数据类型**：原生支持三类基础标量（**String**、**Number**、**Binary**）及其对应集合（Set），以及 Boolean、Null 与嵌套文档类型（List、Map，原生完整支持 **JSON** 文档读写，[数据类型文档](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.NamingRulesDataTypes.html)与 [JSON 支持发布博客](https://aws.amazon.com/blogs/aws/dynamodb-update-json-and-more/)）。
- **主键设计（Primary Key）**：每张表支持两种主键模式：
  1. 简单主键：仅包含 **Partition Key（分区键 / Hash Key）**，底层通过哈希函数将数据均匀分布至物理存储分区。
  2. 复合主键：**Partition Key + Sort Key（排序键 / Range Key）**，同一 Partition Key 下的所有记录（Item Collection）按 Sort Key 物理有序存储，支持高效范围查询（`begins_with`、`BETWEEN`、`<`、`>`）。
- **Single-Table Design（单表设计模式）**：DynamoDB 不支持跨表 `JOIN`。在高并发核心业务中，通常先穷举所有业务访问模式（Access Patterns），利用通用复合主键（如 `PK = USER#1001`、`SK = ORDER#2026-12-07`）将多种关联实体放入同一张表，通过一次 `Query` 请求拉回全部关联数据，同时结合倒排索引满足反向查询。
- **LSI vs GSI（二级索引对比）**（[二级索引文档](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/SecondaryIndexes.html)）：

{{< table title="DynamoDB 本地二级索引 (LSI) 与全局二级索引 (GSI) 对比" >}}
| 特性 | LSI（Local Secondary Index） | GSI（Global Secondary Index） |
| --- | --- | --- |
| **创建与删除时机** | **仅能在建表时一并创建**，不可事后增删 | 可在建表后**随时在线创建与删除** |
| **主键结构** | 必须与主表共享相同 Partition Key，仅更换 Sort Key | 可自由指定全新的 Partition Key 与 Sort Key |
| **读一致性** | 支持强一致读（Strongly Consistent）与最终一致读 | 仅支持**最终一致读**（异步复制同步） |
| **吞吐量配额** | 与主表共享 RCU/WCU 配额 | 拥有**独立的 RCU/WCU 配额**（或在 On-Demand 下独立计费） |
| **单分区容量上限** | 同一 PK 的主表+所有 LSI 数据总量**严格上限 10 GB** | 无 10 GB 单分区集合硬限制 |
| **数量配额** | 每表最多 5 个 | 每表默认最多 20 个（可申请提额） |
{{< /table >}}

### 吞吐量计费模式与表存储类别

- **RCU / WCU 计量标准**：
  - **1 WCU / WRU** = 每秒写入 1 条最大 **1 KB** 的记录（事务写消耗 2 倍）。
  - **1 RCU / RRU** = 每秒执行 1 次最大 **4 KB** 的强一致读，或 **2 次**最大 4 KB 的最终一致读（事务读消耗 2 倍）。
- **On-Demand（按需模式）vs Provisioned（预置模式）**：
  - **On-Demand 模式**：按实际读写请求数付费，无需容量规划，瞬间应对未知波峰。**重大计费更新：2024 年 11 月起，AWS 将 DynamoDB On-Demand 吞吐单价直接大幅下调 50%**（Global Tables 跨区域复制写入降价最高达 67%），使得 On-Demand 在绝大多数中小规模与波动型负载下的性价比大幅提升，成为新表默认推荐起步模式。
  - **Provisioned + Auto Scaling 模式**：适合流量平稳、可预测的超大规模核心表，配合 **Reserved Capacity（1 年或 3 年预留容量）** 仍可获得显著低于 On-Demand 的极低单价。
- **表存储类别（Table Class）**：提供 **DynamoDB Standard**（默认，适合频繁访问数据）与 **DynamoDB Standard-Infrequent Access (Standard-IA)**。Standard-IA 将存储单价降低约 **60%**（代价是读写吞吐单价提高约 25%），非常适合历史订单归档、日志元数据等“存储费用远大于读写费用”的冷表。

### 生态增强特性：Streams、TTL、PITR、Global Tables 与 DAX

- **DynamoDB Streams（CDC 变更流）**：按时间严格有序捕获表内所有增删改事件（最长保留 24 小时，[Streams 文档](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Streams.html)），用于触发 AWS Lambda 异步投影、跨服务索引同步、审计归档或结合 EventBridge Pipes 投递至下游队列。
- **TTL（Time to Live）**：在记录中指定一个 Unix 秒级时间戳属性，过期数据由后台异步自动删除且**不消耗任何 WCU 写入费用**（删除动作仍可写入 Streams 供归档），极适合会话、验证码与临时状态表。
- **备份、PITR 与原生 S3 导入导出**：支持按需全量备份与 **PITR（Point-in-Time Recovery）** 35 天内任意秒级时间点恢复（[备份恢复页面](https://aws.amazon.com/dynamodb/backup-restore/)）。此外，DynamoDB 现已原生支持 **Export to S3**（直接基于 PITR 导出全量或增量 JSON/Ion 至 S3，不消耗表读吞吐）与 **Import from S3**（直接从 S3 导入 CSV/JSON/Ion 创建新表，不消耗表 WCU，彻底解决了早年批量灌数难题）。
- **Global Tables（全球多活表）**：跨多个 AWS 区域自动异步双向复制（典型延迟 1–2 秒，[Global Tables 主页](https://aws.amazon.com/dynamodb/global-tables/)），实现全球就近低延迟读写与跨区域主动容灾（Active-Active）。
- **DynamoDB Accelerator (DAX)**：专为 DynamoDB 打造的全托管内存写穿/读穿缓存集群，API 完全兼容 DynamoDB SDK，可将海量高频热点读的延迟从毫秒级压缩至**微秒级**（同时大幅节省 RCU 开销）。

## 选型替代与锁定风险

DynamoDB 是典型的 **AWS 高度专有服务**，其 API 协议、条件表达式、Streams 与 Single-Table 建模范式在开源界并无完全兼容的直接替代品。一旦应用层深度耦合其 API 与事务模型，日后迁出 AWS 需要重写整个数据访问层。

- **开源与多云替代方案**：
  - **[Apache Cassandra](https://cassandra.apache.org/)** 与 **ScyllaDB**（ScyllaDB 提供兼容 DynamoDB API 的 Alternator 接口层，可作为开源自建或多云平替方案；AWS 自身亦提供托管 Cassandra 兼容服务 Amazon Keyspaces）。
  - 跨云同类托管 NoSQL：Google Cloud Firestore / Bigtable、Azure Cosmos DB、MongoDB Atlas。

## 实战技巧与最佳实践

1. **使用 DynamoDB Local 进行零成本本地开发与 CI 测试**：AWS 提供官方免费的 [DynamoDB Local](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html)（支持 Docker 镜像与独立 JAR，[发布介绍](https://aws.amazon.com/blogs/aws/dynamodb-local-for-desktop-development/)），可在开发机与 CI 流水线中离线执行建表、查询与集成测试。
2. **用作轻量级分布式锁服务**：借助 DynamoDB 的条件写入（`ConditionExpression: "attribute_not_exists(lock_id)"`）与强一致读，可零额外基础设施实现高可靠分布式锁（参考社区经典思路 [DynamoDB Locking](https://gist.github.com/ryandotsmith/c95fd21fab91b0823328) 以及 AWS 官方维护的 `amazon-dynamodb-lock-client`），例如 Terraform 远程状态锁长期采用此模式。
3. **高基数均匀分区键与时序数据写扩展**：
   - 严禁使用低基数枚举值（如 `status=ACTIVE`）或单调递增的当前日期作为 Partition Key，否则所有写入集中打向单个物理分区，触碰单分区吞吐天花板（3,000 RCU / 1,000 WCU）引发 `ProvisionedThroughputExceededException` 限流。
   - 处理**时序数据（Time-Series Data）** 时，建议按时间窗口建表（如按月分表，冷表调低配额或转为 Standard-IA），或在写热点分区键末尾追加随机写分片后缀（Write Sharding，如 `2026-12-07#0`..`#9`）并结合 GSI 与时间戳降采样分散写压力（参考 [AWS 官方时序数据 GSI 扩展方案](https://aws.amazon.com/blogs/database/scaling-writes-on-amazon-dynamodb-tables-with-global-secondary-indexes/)）。
4. **始终使用 `Query` 替代 `Scan`，并利用 ProjectionExpression 精简投影**：`Scan` 会全表扫描并按扫描的原始字节数（而非过滤后的结果数）扣减 RCU，大表上极易瞬间耗尽配额并推高账单；生产 API 路径严禁调用 `Scan`。
5. **通过 VPC Gateway Endpoint 免费内网访问**：在 VPC 内为 DynamoDB 配置 **Gateway Endpoint**（完全免费），流量全程走 AWS 骨干网，彻底规避经过 NAT Gateway 产生的高额流量费。

## 常见坑点、配额与计费限制

{{< callout warning "精细化 IAM 策略切勿漏配二级索引（GSI/LSI）ARN" >}}
在配置表级或行级[精细化 IAM 访问策略](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/specifying-conditions.html)时，若 `Resource` 字段仅填写了主表 ARN（`arn:aws:dynamodb:us-east-1:123456789012:table/Orders`），所有针对该表 GSI 或 LSI 的 `Query` 请求都会直接触发 `AccessDeniedException`！必须同时显式授权索引资源路径：`arn:aws:dynamodb:us-east-1:123456789012:table/Orders/index/*`。
{{< /callout >}}

- **单条记录（Item）大小硬上限为 400 KB**：包含属性名与全部属性值在内，单条 Item 绝对不能超过 **400 KB**（含关联 LSI 索引投影开销，完整限额见 [DynamoDB 服务配额文档](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/ServiceQuotas.html)）。超长文本、大 JSON 或二进制对象必须存入 Amazon S3，仅在 DynamoDB 中保存 S3 Object Key 指针。
- **批量灌数与分区分裂（Partition Split）的历史陷阱与现代演进**：
  - 早期 DynamoDB 缺乏便捷的批量导入工具（只能依赖老旧的 [AWS Data Pipeline](https://docs.aws.amazon.com/datapipeline/latest/DeveloperGuide/dp-importexport-ddb-part1.html) 或手工调用 API），许多团队为了加速灌数会临时将表 WCU 调高数十倍，灌完后再调低。当时这会引发**不可逆的物理分区分裂稀释**：吞吐被均摊到大量物理分区，降配后单分区可用配额极低从而极易触发热点限流（见 [容量规划指南](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html)）。
  - 现代 DynamoDB 已引入 **Adaptive Capacity（自适应容量）** 动态借调空闲分区吞吐（缓解了配额稀释，但单分区物理上限依然为 3,000 RCU / 1,000 WCU），并且推出了原生 **Import from S3**（直接离线生成新表，零 WCU 消耗），大规模初始化导入应优先使用 Import from S3 或 On-Demand 模式。
- **GSI 写入反压（Backpressure）阻塞主表写入**：虽然 GSI 拥有独立吞吐配额，但如果 GSI 的 WCU 严重不足导致异步同步队列积压满载，**GSI 限流会反向阻塞主表的正常写入请求**！在 Provisioned 模式下，务必为 GSI 同步开启 Auto Scaling 且保证其 WCU 不低于主表投影写入需求。
- **TTL 删除并非瞬时精准生效**：TTL 标记的过期数据通常在过期后数小时至最长 48 小时内由后台异步清理。如果业务逻辑严格禁止读取过期记录（如优惠券或登录态），应用查询时仍必须在 `FilterExpression` 或代码层手动校验 `expires_at > now`。

## 应用示例：典型场景与落地配置

### 适用业务场景

电商订单与商品详情服务要求毫秒级响应与极高读并发，同时需要将每次订单状态变更近实时同步至 OpenSearch 支撑后台全文检索，并定期导出至 S3 数据湖供离线 BI 报表分析。

{{< figure src="arch-dynamodb-cdc.svg" caption="DynamoDB 毫秒级读写、DAX 缓存与 Streams CDC 异步数据流水线架构" >}}

上图展示了 DynamoDB 为核心的多服务联动数据流向：

1. **毫秒级联机读写与微秒级热点缓存**：`Web / 移动客户端` 经由 HTTPS 访问 `API Gateway (HTTP API)` 触发 `AWS Lambda` 执行单表模型读写；高频热点读（如热门商品详情）经由 `DynamoDB DAX` 拦截返回微秒级结果，未命中时自动穿透回源至 `DynamoDB (On-Demand / Global)`；写操作与条件事务直写 DynamoDB 主表。
2. **Streams CDC 异步投影与搜索索引**：主表写入变更事件实时进入 `DynamoDB Streams`，通过 Event Source Mapping 触发下游 `Lambda 消费者`，将最新记录推送至 `Data Firehose / OpenSearch` 构建近实时全文与聚合检索索引。
3. **无干扰数据湖归档**：通过定时任务调用 DynamoDB 原生 `PITR 导出`，将表快照直接增量/全量落盘至 `Amazon S3` 供 Athena 或 Redshift 离线分析，全程零干扰线上业务读写吞吐。

### 最小可运行 AWS CLI 与 `boto3` 配置示例

```bash
# 创建采用 On-Demand 计费、复合主键、GSI 与 Streams CDC 的单表架构
aws dynamodb create-table \
  --table-name ProdOrders \
  --billing-mode PAY_PER_REQUEST \
  --attribute-definitions \
    AttributeName=PK,AttributeType=S \
    AttributeName=SK,AttributeType=S \
    AttributeName=GSI1PK,AttributeType=S \
    AttributeName=GSI1SK,AttributeType=S \
  --key-schema \
    AttributeName=PK,KeyType=HASH \
    AttributeName=SK,KeyType=RANGE \
  --global-secondary-indexes '[{
    "IndexName": "GSI1-StatusByDate",
    "KeySchema": [
      {"AttributeName": "GSI1PK", "KeyType": "HASH"},
      {"AttributeName": "GSI1SK", "KeyType": "RANGE"}
    ],
    "Projection": {"ProjectionType": "ALL"}
  }]' \
  --stream-specification StreamEnabled=true,StreamViewType=NEW_AND_OLD_IMAGES

# 开启 35 天连续 PITR 备份与免费 TTL 自动清理
aws dynamodb update-continuous-backups \
  --table-name ProdOrders \
  --point-in-time-recovery-specification PointInTimeRecoveryEnabled=true

aws dynamodb update-time-to-live \
  --table-name ProdOrders \
  --time-to-live-specification Enabled=true,AttributeName=expires_at
```

使用 Python `boto3` 执行幂等条件写入（防重复下单）与按 GSI 查询状态列表：

```python
import time
import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
table = dynamodb.Table("ProdOrders")

# 1. 条件写入确保订单幂等创建，同时设置 90 天后通过 TTL 免费过期
try:
    table.put_item(
        Item={
            "PK": "USER#u-10086",
            "SK": "ORDER#20261207-0001",
            "GSI1PK": "STATUS#PAID",
            "GSI1SK": "2026-12-07T08:30:00Z",
            "amount_cents": 19900,
            "expires_at": int(time.time()) + 90 * 86400,
        },
        ConditionExpression="attribute_not_exists(PK) AND attribute_not_exists(SK)",
    )
except ClientError as exc:
    if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
        print("Order already exists (idempotent skip).")
    else:
        raise

# 2. 通过 GSI 按状态与时间倒序分页查询（严禁使用 Scan）
resp = table.query(
    IndexName="GSI1-StatusByDate",
    KeyConditionExpression=Key("GSI1PK").eq("STATUS#PAID") & Key("GSI1SK").gte("2026-12-01"),
    ScanIndexForward=False,
    Limit=20,
)
print(f"Fetched {len(resp['Items'])} paid orders.")
```
