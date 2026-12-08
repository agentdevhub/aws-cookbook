---
title: AWS Mobile Hub（现演进为 AWS Amplify）
weight: 20
---

## 基础概念与核心机制

- **官方文档**：[AWS Amplify 产品主页](https://aws.amazon.com/amplify/) ∙ [Amplify Gen 2 官方文档](https://docs.amplify.aws/) ∙ [Amplify Hosting 指南](https://docs.aws.amazon.com/amplify/latest/userguide/welcome.html) ∙ [定价说明](https://aws.amazon.com/amplify/pricing/)

{{< callout warning "服务退役与演进公告：AWS Mobile Hub 已正式关闭，全面演进为 AWS Amplify" >}}
原 **AWS Mobile Hub** 已停止维护并彻底关闭服务（控制台与遗留 `awsmobile-cli` 均已退役）。AWS 将其全部移动与全栈 Web 后端编排能力演进并整合为现役旗舰平台 **[AWS Amplify](https://aws.amazon.com/amplify/)**（涵盖 **Amplify Hosting**、客户端多端库以及 2024 年发布的 TypeScript 代码优先全栈框架 **Amplify Gen 2**）。所有新项目应直接使用 **AWS Amplify**，切勿参考历史 Mobile Hub 控制台教程。
{{< /callout >}}

### 从 Mobile Hub 到 AWS Amplify 的架构脉络

回顾早期的 **AWS Mobile Hub**，其核心理念是“让移动端工程师无需逐一手工拼接数十个底层云服务，只需在一个项目（Project）中勾选功能模块即可自动编排完整的云端后端”：

- **历史 Mobile Hub 功能映射**：每个项目对应一套后端与多个客户端应用，内置用户登录（Amazon Cognito）、云逻辑（API Gateway + AWS Lambda）、NoSQL 数据库（Amazon DynamoDB）、用户文件存储（Amazon S3）、前端托管与流媒体（S3 + CloudFront）、对话机器人（Amazon Lex）、移动分析（Amazon Pinpoint）以及真机测试集成（AWS Device Farm），并提供 Android（Java）、iOS（Swift）、Web（JS）与 React Native SDK 以及 `awsmobile pull/push` 同步命令。
- **现代演进：AWS Amplify Hosting + Amplify Gen 2**：AWS Amplify 继承了上述“统一编排无服务器后端 + 开箱即用多端 SDK”的思想，并解决了早期 Mobile Hub 依赖控制台点击、难以纳入代码审查与版本管理的弊端：
  1. **Amplify Hosting**：面向前端与全栈框架（React、Next.js、Vue、Nuxt、Angular、静态站点）的托管 Git CI/CD 与全球 CDN 分发平台，基于 CloudFront + S3 + 无服务器 SSR 计算节点运行，支持按 Git 分支自动部署预览环境与 Pull Request 临时预览 URL。
  2. **Amplify Gen 2（代码优先 TypeScript 全栈后端）**：彻底抛弃早期 Gen 1 交互式问答 CLI（`amplify add ...`），开发者直接在项目源码目录（`amplify/`）中用纯 TypeScript 声明认证（`defineAuth` -> Cognito）、数据模型与实时 API（`defineData` -> AppSync GraphQL + DynamoDB）、对象存储（`defineStorage` -> S3）与无服务器函数（`defineFunction` -> Lambda）。底层通过 **AWS CDK 编译生成标准 CloudFormation 堆栈**，不仅天然兼容所有 GitOps 评审流程，还支持通过 `npx ampx sandbox` 为每位开发者一键拉起独立的云端个人沙箱环境，并允许用原生 CDK 代码自由扩展任意 AWS 服务（如 SNS 移动推送、SQS、EventBridge）。
  3. **多端客户端库（Amplify Libraries）**：为 Web（JS/TS）、React Native、iOS（Swift）、Android（Kotlin/Java）与 **Flutter** 提供统一的认证、GraphQL 数据同步、离线存储与文件上传 SDK。

{{< figure src="arch-mobile-amplify-qa.svg" caption="AWS Amplify 全栈构建交付与 Device Farm 真机自动化回归测试联动架构" >}}

上图展示了移动端与前端团队基于 **AWS Amplify** 与 **AWS Device Farm** 的现代交付闭环：开发者推送代码至 Git 仓库后，Amplify CI/CD 自动构建并发布前端资源至 CloudFront + S3，同时通过 Amplify Gen 2 编排 API Gateway / AppSync GraphQL、Lambda、DynamoDB 与 Amazon SNS 移动推送后端；移动端构建产物同步触发 AWS Device Farm 在真实 iOS/Android 设备集群上执行 Appium/XCTest 回归测试，确保发布质量。

## 选型替代与锁定风险

- **与 Firebase / Supabase 对比**：
  - **Google Firebase**：在移动端实时数据库（Firestore）、免配置崩溃监控（Crashlytics）、远程配置（Remote Config）与 Android 生态整合上开发者体验极其顺滑，是初创移动团队最常见的竞品。
  - **Supabase**：基于开源 PostgreSQL 的全栈 BaaS（Auth、PostgREST/GraphQL、Realtime、Storage、Edge Functions），最大优势是底层为标准关系型 PostgreSQL 且支持自托管，跨云迁移成本极低。
  - **Vercel / Cloudflare Pages**：如果团队只需要极致的 Next.js/前端边缘托管与预览体验、且后端已由独立微服务集群提供，Vercel 与 Cloudflare Pages 往往比 Amplify Hosting 的边缘定制能力更丰富。
- **锁定风险评估**：
  - **底层资源无专有黑盒**：Amplify Gen 2 编排出的全部是标准 AWS 服务（Cognito、AppSync、DynamoDB、S3、Lambda、CloudFormation），且前端静态资产本身完全可移植。
  - **客户端 SDK 与 AppSync Schema 耦合**：如果客户端深度绑定 Amplify GraphQL Data Client、Cognito JWT 令牌结构与 AppSync 实时订阅模型，未来迁移到其他云平台需要重写客户端数据访问与鉴权适配层。

## 实战技巧与最佳实践

- **利用个人云端沙箱（`ampx sandbox`）替代脆弱的共享开发环境**：在 Amplify Gen 2 中，每位工程师在本地运行 `npx ampx sandbox` 即可在 1–2 分钟内于 AWS 上拉起一套隔离的临时后端（带热重载文件监听），彻底告别旧时代多人共用一套 Mobile Hub/Dev 后端互相覆盖 Schema 的痛苦。
- **使用原生 AWS CDK 逃生舱集成存量与高级服务**：早期 Mobile Hub（以及 `awsmobile-cli`）在导入已有 Lambda 函数或自定义现有 AWS 资源时存在诸多粗糙的边缘问题。在 Amplify Gen 2 中，可以直接在 `amplify/backend.ts` 中通过 `backend.createStack()` 编写标准 AWS CDK 代码，无痛引入外部存量资源、VPC、SNS 移动推送、Step Functions 或自定义 IAM 策略。
- **清晰核算底层服务叠加账单**：与早年的 Mobile Hub 一样，Amplify 后端编排框架本身不收额外编排许可费（Amplify Hosting 仅对构建分钟数约 \$0.01/分钟、托管存储与 CloudFront 流量计费），但你必须为背后自动创建的所有底层 AWS 服务（Cognito 月活用户、AppSync 请求数、DynamoDB 读写、Lambda 执行、S3 存储与 CloudWatch 日志）分别付费，生产上线前务必为沙箱和预览分支配置自动销毁与账单告警。
- **在 CI/CD 测试阶段串联端到端验证**：Amplify Hosting 的 `amplify.yml` 原生内置了对 **Cypress** 端到端测试的支持；对于使用 **Playwright** 的 Web 团队，可在 GitHub Actions 中监听 Amplify 生成的 PR 预览 URL 触发 Playwright 回归测试，而原生 iOS/Android 构建则衔接 AWS Device Farm 完成真机回归。

## 常见坑点、配额与计费限制

{{< callout caution "严禁绕过 Amplify / CloudFormation 在控制台手工篡改底层资源" >}}
从早期的 Mobile Hub 到如今的 Amplify Gen 1/Gen 2，**底层始终依赖 AWS CloudFormation 驱动全部基础设施编排**。如果你在 AWS 控制台手工修改了由 Amplify 创建的 Cognito User Pool 属性、DynamoDB 表索引、AppSync 解析器或 Lambda 触发器，会立刻导致 CloudFormation 堆栈状态与本地代码定义发生漂移（Drift），引发后续部署报错甚至卡死在回滚状态。任何自定义调整都必须通过 `amplify/backend.ts` 中的 CDK 属性覆写（Escape Hatch）在代码中声明。
{{< /callout >}}

- **Cognito User Pool 关键属性创建后不可修改**：Amplify `defineAuth` 底层创建的 Amazon Cognito User Pool 一旦部署完成，部分核心属性（如登录标识类型 `loginWith.email` / `username`、标准必填属性等）无法原位修改；修改这些字段会触发 CloudFormation **销毁并重建整个 User Pool**，导致现有生产用户账号全部清空。生产上线前务必敲定身份模型并显式开启删除保护。
- **AppSync + DynamoDB 复杂聚合查询受限**：Amplify Gen 2 默认的数据层基于 AppSync GraphQL + DynamoDB。DynamoDB 擅长高并发主键与二级索引点查，**不擅长跨表 `JOIN`、模糊全文搜索与任意维度 `GROUP BY` 聚合**。如果业务包含大量复杂关系查询或报表分析，应使用 Amplify Gen 2 对接现有**Amazon RDS / Aurora PostgreSQL**，或通过 DynamoDB Streams 将数据同步至 Amazon OpenSearch / Redshift。
- **沙箱忘记清理产生闲置账单**：若工程师在个人沙箱中通过 CDK 添加了 NAT Gateway、RDS 实例或 OpenSearch 域，退出开发后必须运行 `npx ampx sandbox delete` 销毁沙箱堆栈，否则按小时计费的基础设施将持续扣费。

## 应用示例：典型场景与落地配置

**适用业务场景**：全栈团队构建一款跨端任务协作应用（Web + iOS/Android），使用 **AWS Amplify Gen 2** 以纯 TypeScript 在几分钟内定义 Cognito 邮箱登录、带所有者细粒度授权的 AppSync GraphQL + DynamoDB 数据模型、S3 附件存储以及一个自定义后端业务 Lambda，并通过 Git 推送自动部署至 Amplify Hosting。

### 定义数据模型与细粒度授权（`amplify/data/resource.ts`）

```typescript
import { type ClientSchema, a, defineData } from "@aws-amplify/backend";

const schema = a.schema({
  Task: a
    .model({
      title: a.string().required(),
      status: a.enum(["OPEN", "IN_PROGRESS", "DONE"]),
      attachmentKey: a.string(),
      dueDate: a.datetime(),
    })
    // 仅允许记录创建者（Cognito 用户）读写自己的任务
    .authorization((allow) => [allow.owner()]),
});

export type Schema = ClientSchema<typeof schema>;

export const data = defineData({
  schema,
  authorizationModes: {
    defaultAuthorizationMode: "userPool",
  },
});
```

### 统一装配认证、数据、存储与原生 CDK 扩展（`amplify/backend.ts`）

```typescript
import { defineBackend } from "@aws-amplify/backend";
import { defineAuth } from "@aws-amplify/backend";
import { defineStorage } from "@aws-amplify/backend";
import * as sns from "aws-cdk-lib/aws-sns";
import { data } from "./data/resource";

const auth = defineAuth({
  loginWith: { email: true },
});

const storage = defineStorage({
  name: "taskAttachments",
  access: (allow) => ({
    "attachments/{entity_id}/*": [
      allow.entity("identity").to(["read", "write", "delete"]),
    ],
  }),
});

const backend = defineBackend({ auth, data, storage });

// 使用原生 AWS CDK 逃生舱安全扩展移动推送主题（避免手工在控制台修改引发漂移）
const pushStack = backend.createStack("MobilePushStack");
new sns.Topic(pushStack, "TaskReminderPushTopic", {
  displayName: "TaskReminderNotifications",
});
```

### 本地个人沙箱热开发与 Amplify Hosting 构建配置（`amplify.yml`）

```bash
# 拉起个人隔离的云端开发沙箱（底层自动部署临时 CloudFormation 堆栈）
npx ampx sandbox

# 开发完成后彻底清理沙箱资源
npx ampx sandbox delete
```

```yaml
version: 1
backend:
  phases:
    build:
      commands:
        - npm ci --cache .npm --prefer-offline
        - npx ampx pipeline-deploy --branch $AWS_BRANCH --app-id $AWS_APP_ID
frontend:
  phases:
    build:
      commands:
        - npm run build
  artifacts:
    baseDirectory: .next
    files:
      - "**/*"
```
