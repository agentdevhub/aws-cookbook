---
title: AWS IoT Core 与 IoT Greengrass（物联网与边缘计算）
weight: 30
---

## 基础概念与核心机制

- **官方文档**：[AWS IoT 产品主页](https://aws.amazon.com/iot/) ∙ [AWS IoT Core 开发者指南](https://docs.aws.amazon.com/iot/latest/developerguide/) ∙ [快速入门指南](https://docs.aws.amazon.com/iot/latest/developerguide/iot-gs.html) ∙ [通信协议与端口参考](https://docs.aws.amazon.com/iot/latest/developerguide/protocols.html) ∙ [服务配额与限制](https://docs.aws.amazon.com/iot/latest/developerguide/iot-limits.html) ∙ [AWS IoT Greengrass v2 指南](https://docs.aws.amazon.com/greengrass/v2/developerguide/what-is-iot-greengrass.html) ∙ [常见问题 FAQ](https://aws.amazon.com/iot/faqs/) ∙ [定价说明](https://aws.amazon.com/iot-core/pricing/)

**AWS IoT Core** 是完全托管的云端物联网设备接入与消息路由平台，支持数十亿台物理终端（传感器、工业 PLC 网关、智能家电、车载终端、树莓派或软件客户端）通过安全双向加密信道与 AWS 云端进行大规模双向通信。结合 **AWS IoT Greengrass v2**，计算逻辑与本地消息代理可进一步下沉至现场边缘网关，在断网或弱网环境下保持本地自治闭环。

按交互能力划分，接入 IoT Core 的设备大致分为两类：仅单向发送事件遥测的轻终端（如温湿度传感器、蓝牙信标 Eddystone Beacon 或历史上用于快速原型验证的 AWS IoT Button），以及具备双向收发与本地处理能力的智能终端与边缘网关（如树莓派、工业工控机、智能语音终端等）。

### AWS IoT Core 核心组件

1. **[Device Gateway 与 Message Broker](https://docs.aws.amazon.com/iot/latest/developerguide/protocols.html)**：无服务器发布/订阅（Pub/Sub）消息代理，自动扩展承接百万级长连接。全面支持 **MQTT 3.1.1 与 MQTT 5.0**（默认 8883 端口或 443 端口 ALPN 穿透企业防火墙）、**MQTT over WebSockets**（适配浏览器客户端）以及 **HTTPS**（仅支持发布消息）。
2. **[IoT Registry（Things 与 Thing Types）](https://docs.aws.amazon.com/iot/latest/developerguide/iot-thing-management.html)**：集中登记设备身份与静态元数据（序列号、型号、固件版本）。通过 **[Thing Types](https://docs.aws.amazon.com/iot/latest/developerguide/thing-types.html)** 可将同类设备的公共属性模板化复用，但需注意 **Thing Types 一旦创建即不可修改（Immutable）**，仅支持标记为已弃用（Deprecate）。
3. **[Device Shadow（设备影子：Classic 与 Named Shadows）](https://docs.aws.amazon.com/iot/latest/developerguide/iot-thing-shadows.html)**：为每台设备在云端持久化维护一份 JSON 状态文档，包含 `desired`（云端期望状态）、`reported`（设备最新上报状态）与系统自动计算的 `delta`（差异指令）。即便物理设备处于休眠或离线状态，手机 App 或后端业务依然可以读写影子状态；待设备重新上线时，自动拉取 `delta` 完成最终一致性同步。现代 IoT Core 在经典单一影子之外支持 **Named Shadows（命名影子）**，允许单台复杂设备拆分维护多个独立状态文档（例如将固件配置与空调温控状态解耦）。
4. **[X.509 双向认证（mTLS）与 Fleet Provisioning](https://docs.aws.amazon.com/iot/latest/developerguide/attach-cert-thing.html)**：每台设备通过独一无二的 X.509 客户端证书与私钥完成双向 TLS 身份认证。既可使用 AWS 签发证书，也可向 AWS 注册自有根证书颁发机构（[Bring Your Own CA，BYOCA](https://docs.aws.amazon.com/iot/latest/developerguide/device-certs-your-own.html)），并在产线大规模量产时利用 **Just-in-Time Registration（JITR）**、**Just-in-Time Provisioning（JITP）** 或 **Fleet Provisioning（基于 Claim 声明证书首次上线自动换发专属设备证书）** 实现零人工干预的大规模安全入网。
5. **[IoT Policies（设备与主题级授权）](https://docs.aws.amazon.com/iot/latest/developerguide/authorization.html)**：附加在 X.509 证书上的 JSON 权限策略，精确控制该证书被允许执行哪些 `iot:Connect`、`iot:Publish`、`iot:Subscribe` 与 `iot:Receive` 操作以及对应的 MQTT Topic 前缀。强烈建议在策略中使用策略变量（如 `${iot:Connection.Thing.ThingName}`），一套通用策略即可确保设备只能读写以自身 ThingName 命名的主题，防止越权窥探其他设备数据。
6. **[IoT Rules Engine（规则引擎）](https://docs.aws.amazon.com/iot/latest/developerguide/iot-rules.html)**：基于类 SQL 语法实时过滤、提取与转换流经 Message Broker 的 MQTT 消息，并将命中结果无代码路由至 **Kinesis Data Streams**、**Data Firehose**、**AWS Lambda**、**DynamoDB**、**Amazon S3**、**SNS**、**SQS** 或 **OpenSearch** 等 20 余种下游云服务。

### AWS IoT Greengrass v2（边缘自治平台）

**[AWS IoT Greengrass](https://aws.amazon.com/greengrass/)** 将 AWS 云端能力延伸至现场边缘设备（工厂网关、车载主机、智能零售终端），让设备在**完全断开互联网连接时依然能安全地本地通信并执行业务逻辑**。

相较于早期仅支持“Greengrass Group + 本地 Lambda 运行时”且本地 SDK 仅支持 MQTT QoS 0 的 v1 架构，现役 **[AWS IoT Greengrass v2](https://docs.aws.amazon.com/greengrass/v2/developerguide/what-is-iot-greengrass.html)** 已全面重构为开源模块化边缘运行时：

- **组件化模型（Components）**：不再局限于 Lambda 函数，而是以标准化的 **Component**（支持任意 Python/C++/Go 脚本、Docker 容器镜像、本地机器学习推理引擎或遗留 Lambda）运行在轻量级 Nucleus 内核上。
- **本地消息总线与断网续传**：内置本地 MQTT Broker（Moquette / EMQX 组件）与进程间通信（IPC），支持 QoS 0 与 QoS 1 消息投递；当现场广域网断开时，本地消息管理器自动将待上报数据缓存在本地磁盘队列，网络恢复后自动同步至云端 IoT Core 并对齐本地与云端 Device Shadow。
- **大规模 OTA 车队部署**：基于 AWS IoT **Thing Groups** 对成千上万台边缘网关执行灰度 OTA 软件更新、配置下发与自动异常回滚，全程通过双向加密校验防篡改。

{{< figure src="arch-iot-greengrass.svg" caption="AWS IoT Greengrass 边缘自治与 IoT Core 云端遥测数据闭环架构" >}}

如上图所示，现场传感器通过本地 MQTT 接入 **AWS IoT Greengrass** 边缘网关完成本地过滤、推理与断网缓存；网关经由 **mTLS + MQTT 5.0** 将遥测数据汇聚至云端 **AWS IoT Core**，并同步维护 Device Shadow；随后 **IoT Rules Engine** 按 SQL 规则分流：高频遥测流进入 **Kinesis Data Streams** 并归档至 **Amazon S3** 数据湖，越界故障事件实时触发 **AWS Lambda** 执行异常检测、更新 **DynamoDB** 设备最新状态表，并通过 **Amazon SNS** 向运维团队发送告警通知。

## 选型替代与锁定风险

- **主流云厂商与开源替代对比**：
  - **Microsoft Azure IoT Hub**：AWS IoT Core 最直接的公有云竞品，在工业制造与 Windows/Azure Digital Twins 生态中占有率高（注：Google Cloud 早期预览的 Android Things/Weave 以及随后的 Google Cloud IoT Core 均已于 2023 年 8 月正式关停退出市场）。
  - **开源自建 MQTT Broker（EMQX / HiveMQ / Eclipse Mosquitto）**：部署在 EC2 或 EKS 上具备极高的跨云可移植性、完整支持 **MQTT QoS 2**、自定义插件灵活且在超大规模长连接吞吐下长期成本更可控；缺点是团队需要自行负责跨 AZ 集群高可用、证书生命周期轮换、边缘 OTA 编排与后端数据管道对接。
- **锁定维度评估**：物联网系统的锁定风险主要集中在三个层面：**传输协议**（采用标准 MQTT 3.1.1/5.0 耦合度极低）、**消息载荷格式与安全证书**（使用自有根 CA 签发标准 X.509 证书可大幅降低设备端重刷固件的迁移成本），以及**云端控制面耦合**（Device Shadow 专有主题格式、Rules Engine SQL 规则与 Greengrass 组件生态属于 AWS 专有实现，迁移时需在云端重写对应桥接服务）。

## 实战技巧与最佳实践

- **善用分层测试工具加速联调与压测**：
  - **控制台内置 MQTT 测试客户端**：快速上手时，可直接在 AWS IoT 控制台使用内置轻量级 MQTT Test Client 订阅 `#` 或特定主题并模拟发送 JSON 测试载荷。
  - **本地开发用 Mosquitto**：离线编写设备端代码时，在本地开发机运行开源 [Eclipse Mosquitto Broker](https://mosquitto.org/download/) 调试收发逻辑，收敛后再切换至云端 mTLS 端点。
  - **上线前执行并发压测**：使用 AWS 开源的 [MQTT 负载压测生成器（aws-iot-mqtt-load-generator）](https://github.com/awslabs/aws-iot-mqtt-load-generator) 验证百万级连接建连速率、消息吞吐与 Rules Engine 下游（DynamoDB/Lambda）承载上限。
- **生产量产务必采用 BYOCA + JITR / Fleet Provisioning**：切忌手工逐台在控制台点选生成证书并烧录。使用自有 CA 结合 [Just-in-Time Registration（JITR）](https://aws.amazon.com/blogs/iot/just-in-time-registration-of-device-certificates-on-aws-iot/) 或 **Fleet Provisioning**，让设备在首次开机联网时自动完成云端注册、Thing 创建与最小权限策略绑定。
- **优先采用 AWS IoT Device SDK v2 与 MQTT 5.0**：新设备开发全面选用基于 AWS CRT（Common Runtime）构建的 **AWS IoT Device SDK v2**（支持 C++、Python、Java、JavaScript/TypeScript），利用 MQTT 5.0 的消息过期时间（Message Expiry）、主题别名（Topic Aliases，节省蜂窝流量）与用户属性（User Properties）提升传输效率与排障可观测性。
- **官方开源参考项目**：除最新 [AWS IoT Device SDK v2 官方仓库](https://github.com/aws/aws-iot-device-sdk-python-v2) 外，社区和 AWS Labs 还积累了大量经典实战示例（如 [aws-iot-examples](https://github.com/awslabs/aws-iot-examples/) 中的设备模拟器与 JITR 范例、经典的 [Simple Beer Service](https://github.com/awslabs/simplebeerservice) 与 [aws-iot-elf](https://github.com/awslabs/aws-iot-elf)，以及树莓派与早期的 IoT Button / Alexa 联动案例），适合作为场景建模参考。

## 常见坑点、配额与计费限制

{{< callout caution "严禁多台物理设备共用同一张 X.509 证书，且 IoT Core 不支持 MQTT QoS 2" >}}
- **一机一证是不可妥协的安全红线**：物联网实施中最常见也最致命的错误，就是为了图省事把同一张客户端证书与私钥烧录到成千上万台物理设备中。一旦任意一台现场设备被逆向提取出私钥，攻击者即可伪造整批车队设备；而你吊销该证书会导致全球所有合法设备瞬间集体断网。必须严格保证**每台物理设备拥有独立的 X.509 证书**。
- **仅支持 MQTT QoS 0 与 QoS 1，不支持 QoS 2**：AWS IoT Core 明确支持 [MQTT QoS 0（至多一次）与 QoS 1（至少一次）](https://docs.aws.amazon.com/iot/latest/developerguide/protocols.html)，**完全不支持需要四步握手的 QoS 2（恰好一次）**；如果客户端请求 QoS 2 订阅或发布，Broker 会直接断开连接。因此，下游 Lambda、DynamoDB 与数仓处理必须实现业务级幂等去重。
{{< /callout >}}

{{< callout warning "单账号单 Region 仅有唯一的 IoT Device Gateway 端点" >}}
与 Azure IoT Hub 允许在同一订阅内创建多个独立 Hub 端点不同，**每个 AWS 账号在每个 Region 内只有一个默认的 IoT Core 数据端点（Data-ATS Endpoint）**。尽管可通过 Topic 命名空间或 Custom Domain Configuration 做逻辑区分，但在生产工程实践中，为了彻底隔离开发、测试与生产设备车队的配额、证书体系与误操作爆炸半径，**强烈建议为 Dev、Staging、Prod 分别设立独立的 AWS 账号**。
{{< /callout >}}

- **IAM 身份体系与 IoT Policy 的桥接复杂度**：将企业用户（IAM User / Cognito 用户）与物理设备的细粒度所有权（谁有权控制哪台设备）映射到 IoT Policies 往往缺乏开箱即用的“一键方案”，实际生产中通常需要编写自定义授权逻辑（如通过 Lambda Authorizer、Cognito Identity Pool 动态附加受限 IoT Policy 或在业务 API 层代理 Device Shadow 更新）。
- **容易踩雷的服务硬配额与计费粒度**：
  - 务必提前查阅[官方服务配额文档（IoT Limits）](https://docs.aws.amazon.com/iot/latest/developerguide/iot-limits.html)：单条 MQTT 消息载荷上限为 **128 KB**，但计费按 **5 KB 增量向上取整**（高频发送 6 KB 消息的账单直接翻倍，应合理压缩字段名或采用批量上报）。
  - 单个 Device Shadow 文档上限为 **8 KB**；超过此规模应拆分为多个 **Named Shadows** 或直接走遥测流落盘 DynamoDB/S3。
  - 注意连接速率（默认每账号 500 CONNECT/s）、单连接发布频率（默认 100 PUBLISH/s）以及 Rules Engine 每秒触发上限，大规模断电恢复后百万设备同时重连（“惊群效应”）极易撞上连接限流，设备端固件必须内置**带随机抖动的指数退避重连机制（Exponential Backoff with Jitter）**。

## 应用示例：典型场景与落地配置

**适用业务场景**：工业工厂产线边缘温控设备通过 **AWS IoT Device SDK v2（Python MQTT 5.0 + X.509 mTLS）** 每 5 秒向云端上报温度遥测，同时监听云端 Device Shadow 下发的目标温度阈值；云端通过 **IoT Rules Engine** 将超温告警（`temp_c > 85`）实时路由至 Lambda/SNS 触发停机告警，并将全量遥测流写入 Kinesis Data Streams。

### 遵循最小权限原则的 IoT Policy（绑定设备证书）

利用 `${iot:Connection.Thing.ThingName}` 策略变量确保设备只能连接与自身 ThingName 一致的 Client ID，且仅能发布到自身遥测主题：

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": "iot:Connect",
      "Resource": "arn:aws:iot:us-east-1:123456789012:client/${iot:Connection.Thing.ThingName}"
    },
    {
      "Effect": "Allow",
      "Action": "iot:Publish",
      "Resource": [
        "arn:aws:iot:us-east-1:123456789012:topic/factory/${iot:Connection.Thing.ThingName}/telemetry",
        "arn:aws:iot:us-east-1:123456789012:topic/$aws/things/${iot:Connection.Thing.ThingName}/shadow/update"
      ]
    },
    {
      "Effect": "Allow",
      "Action": ["iot:Subscribe", "iot:Receive"],
      "Resource": [
        "arn:aws:iot:us-east-1:123456789012:topicfilter/$aws/things/${iot:Connection.Thing.ThingName}/shadow/update/delta",
        "arn:aws:iot:us-east-1:123456789012:topic/$aws/things/${iot:Connection.Thing.ThingName}/shadow/update/delta"
      ]
    }
  ]
}
```

### 使用 Python AWS IoT Device SDK v2（MQTT 5.0）上报遥测并订阅影子 Delta

```python
import json
import time
from concurrent.futures import Future
from awscrt import mqtt5
from awsiot import mqtt5_client_builder

ENDPOINT = "a1b2c3d4e5f6g7-ats.iot.us-east-1.amazonaws.com"
THING_NAME = "press-sensor-042"
TELEMETRY_TOPIC = f"factory/{THING_NAME}/telemetry"
SHADOW_DELTA_TOPIC = f"$aws/things/{THING_NAME}/shadow/update/delta"

connection_ready = Future()


def on_publish_received(publish_packet_data: mqtt5.PublishReceivedData) -> None:
    pkt = publish_packet_data.publish_packet
    payload = json.loads(pkt.payload.decode("utf-8"))
    print(f"[Shadow Delta] Topic={pkt.topic}, DesiredState={payload.get('state')}")


def on_lifecycle_connection_success(event: mqtt5.LifecycleConnectSuccessData) -> None:
    if not connection_ready.done():
        connection_ready.set_result(event)


def main() -> None:
    client = mqtt5_client_builder.mtls_from_path(
        endpoint=ENDPOINT,
        cert_filepath="/etc/iot/certs/device.pem.crt",
        pri_key_filepath="/etc/iot/certs/private.pem.key",
        ca_filepath="/etc/iot/certs/AmazonRootCA1.pem",
        client_id=THING_NAME,
        clean_session=False,
        keep_alive_secs=30,
        on_publish_received=on_publish_received,
        on_lifecycle_connection_success=on_lifecycle_connection_success,
    )

    client.start()
    connection_ready.result(timeout=10)

    # 订阅云端 Device Shadow 下发的状态差异指令（QoS 1）
    client.subscribe(
        mqtt5.SubscribePacket(
            subscriptions=[
                mqtt5.Subscription(
                    topic_filter=SHADOW_DELTA_TOPIC,
                    qos=mqtt5.QoS.AT_LEAST_ONCE,
                )
            ]
        )
    ).result(timeout=10)

    # 周期性发布设备遥测数据（QoS 1，避免不支持的 QoS 2）
    for seq in range(3):
        msg = {
            "device_id": THING_NAME,
            "temp_c": 88.4 if seq == 2 else 72.1,
            "ts": int(time.time()),
        }
        client.publish(
            mqtt5.PublishPacket(
                topic=TELEMETRY_TOPIC,
                payload=json.dumps(msg).encode("utf-8"),
                qos=mqtt5.QoS.AT_LEAST_ONCE,
            )
        ).result(timeout=10)
        time.sleep(5)

    client.stop()


if __name__ == "__main__":
    main()
```

### 使用 AWS CLI 创建 IoT Rules Engine 规则路由超温故障告警

```bash
# 仅当温度超过 85°C 时提取设备 ID（topic(2)）并推送至 SNS 故障告警主题与 Lambda
aws iot create-topic-rule \
  --rule-name factory_overtemp_alert \
  --topic-rule-payload '{
    "sql": "SELECT topic(2) AS device_id, temp_c, ts FROM '\''factory/+/telemetry'\'' WHERE temp_c > 85",
    "awsIotSqlVersion": "2016-03-23",
    "ruleDisabled": false,
    "actions": [
      {
        "sns": {
          "targetArn": "arn:aws:sns:us-east-1:123456789012:factory-overtemp-alerts",
          "roleArn": "arn:aws:iam::123456789012:role/IoTRulesToSNSRole",
          "messageFormat": "RAW"
        }
      },
      {
        "lambda": {
          "functionArn": "arn:aws:lambda:us-east-1:123456789012:function:handle-overtemp-shutdown"
        }
      }
    ]
  }'
```
