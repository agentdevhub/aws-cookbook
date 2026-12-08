---
title: 移动端测试开发与物联网服务
weight: 120
part_id: part-integration-data-iot
---

## 章节概览与终端延伸架构

云端微服务只是现代软件交付的后端半壁江山，终端侧涵盖 iOS/Android 移动客户端、Web 前端全栈应用，以及分布在工厂车间、车载终端与家庭场景中的海量物联网（IoT）边缘设备。终端设备碎片化严重、网络环境不稳定、本地离线自治要求高，使得终端开发、真机质量保障与设备安全接入形成了独立的云服务域。

本章围绕终端与边缘侧的三个核心方向展开：

1. **云端真机与浏览器质量保障（AWS Device Farm）**：免去自建手机机房与浏览器测试网格的硬件折旧与维护成本，直接在云端真实 iOS/Android 物理机与托管桌面浏览器集群上执行 Appium、XCTest、Espresso、Selenium 等自动化回归测试，并提供实时远程真机调试会话。
2. **全栈移动与前端开发演进（AWS Mobile Hub -> AWS Amplify）**：记录早期编排工具 AWS Mobile Hub 退役并全面演进为 **AWS Amplify** 的完整脉络，重点解析 **Amplify Hosting** 与 **Amplify Gen 2** 如何以 TypeScript 代码优先（Code-first）模式统一编排 Cognito、AppSync、DynamoDB、S3 与 Lambda，并与 Device Farm 衔接形成交付闭环。
3. **海量设备接入与边缘自治（AWS IoT Core & AWS IoT Greengrass）**：构建基于 X.509 双向 TLS（mTLS）与 MQTT 5.0 的百万级设备接入网关、离线状态同步机制（Device Shadow）与 SQL 规则路由（Rules Engine），并借助 **IoT Greengrass v2** 将本地消息代理、容器化组件与机器学习推理下沉至工业边缘网关，在断网环境下保持现场自治。

## 服务定位与演进速查

{{< table title="第 12 章移动端与物联网服务定位对照表" >}}
| 服务名称 | 生命周期状态 | 核心能力 | 典型对接服务 |
|---|---|---|---|
| AWS Device Farm | 活跃服务（仅位于 `us-west-2`） | 真实 iOS/Android 物理机自动化测试、远程调试与托管桌面浏览器测试 | CodeBuild、GitHub Actions、S3、VPC |
| AWS Mobile Hub -> **AWS Amplify** | Mobile Hub 已关闭；**AWS Amplify** 为现役主力 | 全栈 Web/移动应用托管 CI/CD、Amplify Gen 2 代码优先无服务器后端编排 | CloudFront、S3、Cognito、AppSync、DynamoDB、Lambda、SNS |
| AWS IoT Core & IoT Greengrass | 活跃核心服务（Greengrass 已演进至 v2） | MQTT 3.1.1/5.0 设备接入、X.509 mTLS、Device Shadow、Rules Engine 与边缘容器自治 | Kinesis Data Streams、Lambda、DynamoDB、S3、SNS、SageMaker |
{{< /table >}}
