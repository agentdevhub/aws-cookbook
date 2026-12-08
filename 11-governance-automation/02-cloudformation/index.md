---
title: AWS CloudFormation（基础设施即代码）
weight: 20
---

## 基础概念与核心机制

- **官方文档**：[产品主页](https://aws.amazon.com/cloudformation/) ∙ [用户指南](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/) ∙ [模板语法与资源参考](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/template-reference.html) ∙ [StackSets 概念指南](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/stacksets-concepts.html) ∙ [漂移检测指南](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-stack-drift.html) ∙ [常见问题 FAQ](https://aws.amazon.com/cloudformation/faqs/) ∙ [定价说明](https://aws.amazon.com/cloudformation/pricing/)

**AWS CloudFormation** 是 AWS 原生的基础设施即代码（Infrastructure as Code，[官方白皮书](https://docs.aws.amazon.com/whitepapers/latest/introduction-devops-aws/infrastructure-as-code.html)）编排引擎。开发者使用声明式 **[YAML 或 JSON 模板](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/template-formats.html)**（2016 年起原生支持更易读的 YAML 语法，彻底取代了早期冗长难读的纯 JSON 写法）定义所需的 AWS 资源集合，CloudFormation 将其作为单一逻辑单元 **[Stack（堆栈）](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-whatis-concepts.html)** 自动解析依赖拓扑、并行创建、原子化更新或在出错时自动回滚。

使用 CloudFormation 编排标准 AWS 资源本身**不收取额外服务费**，用户只需为模板创建的底层 AWS 资源付费（仅在高频调用第三方扩展或自定义资源处理程序超出免费额度后产生极低按次费用）。

### 核心编排能力

1. **Change Sets（变更集）**：在更新线上 Stack 前，先生成 Change Set 预览 CloudFormation 将对每个资源执行 `Add`、`Modify`、`Replace（先建后删或先删后建）` 还是 `Delete` 操作，防止意外触发数据库或核心网络资源的破坏性重建。
2. **StackSets（多账号多区域分发）**：借助 [StackSets](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/stacksets-concepts.html) 与 AWS Organizations 集成，一套模板可同时向组织内数十上百个 AWS 账号与多个 Region 统一部署安全基线、IAM 角色、GuardDuty 配置或全局应用栈，并支持按故障容忍度分批滚动发布。
3. **Drift Detection（漂移检测）**：定期扫描并比对 Stack 内部资源的实际线上配置与模板期望状态，快速揪出运维人员绕过 IaC 在控制台手工篡改的安全组规则、参数或标签。
4. **Custom Resources（自定义资源）**：当某个全新 AWS 特性尚未被 CloudFormation 原生支持，或需要在堆栈生命周期（创建/更新/删除）中执行任意业务逻辑（如初始化数据库表、查询最新 AMI、清理残留 S3 桶或 CloudWatch 日志组、执行冒烟测试）时，可通过 [Custom Resources](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/template-custom-resources.html) 挂载 AWS Lambda 函数扩展编排能力（参考官方 [Lambda AMI 查找示例](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/walkthrough-custom-resources-lambda-lookup-amiids.html)）。
5. **保护机制（DeletionPolicy / UpdateReplacePolicy / Stack Policy）**：通过为有状态核心资源（如 RDS、DynamoDB、S3、API Gateway）配置 `DeletionPolicy: Retain`（或 `Snapshot`）以及 `UpdateReplacePolicy: Retain`，即便整个 Stack 被删除或资源触发替换，底层核心数据依然安全保留。

## 选型替代与锁定风险

CloudFormation 是纯粹的 AWS 专有编排引擎，无法直接管理其他公有云资源。在现代云工程实践中，团队通常在以下几大主流 IaC 方案之间做权衡：

{{< table title="AWS CloudFormation、AWS CDK 与 Terraform / OpenTofu 工程对比" >}}
| 维度 | 原生 CloudFormation（YAML） | AWS CDK（底层编译为 CFN） | Terraform / OpenTofu（HCL） | Pulumi |
|---|---|---|---|---|
| 编写方式 | 声明式 YAML / JSON | 通用编程语言（TypeScript / Python / Go / Java） | 声明式 HCL | 通用编程语言（TS / Python / Go / C#） |
| 状态管理 | AWS 服务端全托管（零状态文件运维） | 由底层 CloudFormation 全托管 | 需自行维护远程 State（如 S3 + 锁） | 托管 SaaS 或自建 S3/GCS 后端 |
| 多云与 SaaS 支持 | 极弱（强绑定 AWS） | 弱（以 AWS 为主） | **极强**（AWS/GCP/Azure/K8s/Cloudflare/Datadog 全覆盖） | 强（复用 Terraform Provider 生态） |
| 执行速度与回滚 | 较慢，失败时自动原子回滚 | 继承 CFN 执行速度与回滚机制 | 并发执行极快，但失败不自动回滚（需手动修正再 Apply） | 执行快，支持编程式校验 |
| 新特性支持速度 | 部分新特性偶有滞后 | 依赖 CFN L1 资源覆盖 | 社区更新极快，但极少数冷门特性曾滞后（必要时可内嵌 CFN） | 同步上游 Provider |
{{< /table >}}

- **AWS CDK（Cloud Development Kit）**：AWS 官方主推的现代开发体验，用代码抽象出带安全默认值的 L2/L3 构造器，最终合成标准 CloudFormation 模板交付部署，彻底解决了手写数千行 YAML 重复冗余的痛点（早期社区也曾使用 Python 库 [Troposphere](https://github.com/cloudtools/troposphere) 搭配 [awacs](https://github.com/cloudtools/awacs) 生成模板与 IAM 策略，以及 [stacker](https://stacker.readthedocs.io/en/latest/) 编排多堆栈依赖，如今新项目已基本转向 AWS CDK）。
- **Terraform / OpenTofu 与 Pulumi**：[Terraform](https://developer.hashicorp.com/terraform)（及其开源分支 OpenTofu）与 [Pulumi](https://www.pulumi.com/) 是跨云与混合基础设施领域的事实标准。如果你的技术栈同时跨越 AWS、Kubernetes、GitHub、Cloudflare、Datadog 等多平台，Terraform/OpenTofu 的统一声明与快速 `plan/apply` 体验远胜原生 CloudFormation。但需注意早期也存在极少数 AWS 特性在第三方 Provider 尚未覆盖、需要通过 Terraform 内嵌 CloudFormation Stack 过渡的场景。
- **AWS SAM（Serverless Application Model）**：针对 Lambda、API Gateway 与 DynamoDB 等无服务器应用，AWS 提供了简化版模板语法 [AWS SAM](https://github.com/aws/serverless-application-model)，底层通过 CloudFormation Transform 自动展开为完整资源定义。

## 实战技巧与最佳实践

- **把模板与业务代码一同纳入 Git 版本控制并在独立账号验证**：在云原生体系中，应用等于“业务代码 + 运行它的基础设施”。将 CloudFormation/CDK 模板纳入版本控制，并遵循 Dev -> Staging -> Prod 的**跨账号分阶段验证发布**流程，能够最大程度释放可重复部署的价值。
- **上线前强制静态校验与 Change Set 审查**：每次提交 CI/CD 前运行 `aws cloudformation validate-template` 以及社区开源的 `cfn-lint` / `cfn-guard` 提前拦截语法、属性类型与安全合规错误，避免等到耗时十几分钟的部署中途才失败回滚。初学者也可借助控制台的可视化[模板设计器 / Infrastructure Composer](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/working-with-templates-cfn-designer-walkthrough-createbasicwebserver.html) 熟悉资源依赖关系。
- **开启 Termination Protection 与限制性 Stack Policy**：对所有生产堆栈务必开启 **[Termination Protection（终止保护）](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-protect-stacks.html)**，并附加限制性的 **[Stack Policy（堆栈策略）](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/protect-stack-resources.html)**，防止团队成员误操作删除或替换生产数据库引发严重事故。
- **严禁硬编码易变参数与显式物理资源名**：
  - 将 VPC ID、子网、AMI ID、实例规格等环境差异提取为 [Parameters](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/parameters-section-structure.html)，并配合 [Conditions（条件语句）](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/conditions-section-structure.html) 实现一套模板适配多套环境。
  - **尽量不要在模板中硬编码资源的物理名称**（如手动写死 DynamoDB 表名、IAM Role 名称或 S3 桶名）。一旦显式命名，不仅无法在同一账号内部署多套同名测试栈，更致命的是**当该资源需要触发 Replacement（替换重建）时，CloudFormation 无法先创建同名新资源，会直接报错失败**。应交由 CloudFormation 自动生成带随机后缀的名称，再通过 `Ref` / `Fn::GetAtt` 引用。
- **合理拆分层次并慎用跨栈引用（Exports）**：
  - 复用公共基础层时可使用嵌套堆栈（[`AWS::CloudFormation::Stack`](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-properties-stack.html)）。
  - 通过 [Outputs](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/outputs-section-structure.html) 导出资源的[物理 ID](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-properties-name.html) 供 `DescribeStacks` 查询或跨栈引用（[Cross-Stack References](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/walkthrough-crossstackref.html)）。**注意**：使用 `Fn::ImportValue` 会建立强耦合硬依赖，只要还有任意子堆栈引用了某项 Export，上游堆栈就**无法修改或删除该 Export**。生产实践中更推荐将共享物理 ID 写入 **SSM Parameter Store** 解耦堆栈生命周期。
- **配置 SNS 状态变更通知**：为关键生产堆栈绑定 [SNS 通知主题](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-add-tags.html)，在堆栈进入回滚或失败状态时第一时间告警或触发自动化处理。

## 常见坑点、配额与计费限制

{{< callout warning "手工篡改导致的 `UPDATE_ROLLBACK_FAILED` 卡死状态" >}}
尽量坚持“所有资源变更全部走 IaC 模板，控制台仅开放只读权限”的原则。如果有人在控制台手工修改或删除了 CloudFormation 纳管的资源，后续堆栈更新失败回滚时极易卡死在 **`UPDATE_ROLLBACK_FAILED`** 状态。此时既无法正常更新也无法直接修复，必须通过控制台或 CLI 执行 [`continue-update-rollback`](https://docs.aws.amazon.com/cli/latest/reference/cloudformation/continue-update-rollback.html) 命令恢复；若个别受损资源持续阻断回滚，需传入 `--resources-to-skip <LogicalResourceId>` 跳过该资源（随后再手工核对并运行 Drift Detection 消除漂移）。
{{< /callout >}}

- **不透明的状态机与偏弱的报错信息**：CloudFormation 内部维护了二十余种[堆栈状态](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/using-cfn-describing-stacks.html)，部分深层属性错误或 IAM 权限不足导致的报错信息十分晦涩，往往需要多次“观察事件日志 -> 调整模板 -> 重新部署”循环才能收敛。
- **大堆栈触发隐藏的 AWS 服务 API 限流**：单个大型堆栈并行创建数十上百个资源时，极易撞上底层 AWS 服务的低并发 API 速率限制（例如早期 API Gateway `CreateDeployment` 默认每分钟仅限 3 次请求、CloudWatch `PutMetricAlarm` 默认仅限 3 TPS，批量创建 DynamoDB 自动伸缩告警时极易触发 Throttling）。除了将单体巨无霸堆栈按业务域拆分为多个小堆栈外，临时变通方案是在模板中人为添加 `DependsOn` 串行化同类资源的创建顺序。
- **执行速度慢**：涉及 CloudFront 分发、Route 53 记录传播、RDS 实例初始化或 NAT Gateway 的堆栈，单次更新可能耗时 15–40 分钟，极大拉长排障迭代周期。
- **跨 Region 操作受限**：单次 CloudFormation 模板原生只作用于单个 Region，部分跨区域资源联动（例如跨 Region 的 SNS 订阅或跨区域 ACM 证书绑定）无法直接用原生资源声明，必须借助 Custom Resource 或 StackSets 曲线实现。
- **存量手建资源逆向纳管困难**：早期 AWS 提供的逆向模板工具 CloudFormer 早已年久失修且遗漏大量新属性（如 DynamoDB TTL 与自动伸缩配置）。现代方案建议优先使用 AWS 原生推出的 **CloudFormation IaC Generator**（可扫描账号存量资源生成模板并执行 Resource Import），或使用成熟的开源工具 [Former2](https://github.com/iann0036/former2)。
- **删除堆栈后存在残留“孤儿资源”**：并非所有由应用间接衍生的资源都会随 Stack 删除而自动清理。典型例子是 **Lambda 函数首次运行自动创建的 CloudWatch Log Group**，如果未在模板中显式声明对应的 `AWS::Logs::LogGroup` 资源，删除堆栈后这些日志组将永久残留在账号中继续产生存储费；非空的 S3 存储桶同样会导致堆栈删除失败。

## 应用示例：典型场景与落地配置

**适用业务场景**：为多环境 Web 应用编排一套安全的 DynamoDB 订单表与 CloudWatch 告警堆栈，遵循“多环境参数化、无硬编码冲突表名、生产环境强制保留数据防误删、通过 SSM Parameter Store 解耦跨栈共享”的全部生产最佳实践。

### 生产级 CloudFormation YAML 模板（`orders-storage.yaml`）

```yaml
AWSTemplateFormatVersion: "2010-09-09"
Description: Production-safe DynamoDB table with DeletionPolicy, Conditions, and SSM export.

Parameters:
  EnvName:
    Type: String
    Default: dev
    AllowedValues: [dev, staging, prod]

Conditions:
  IsProd: !Equals [!Ref EnvName, prod]

Resources:
  OrdersTable:
    Type: AWS::DynamoDB::Table
    # 生产数据防误删：即便 Stack 被删或发生替换，保留底层表数据
    DeletionPolicy: Retain
    UpdateReplacePolicy: Retain
    Properties:
      # 避免硬编码物理表名，允许同账号多套测试栈并行部署且支持安全替换
      BillingMode: PAY_PER_REQUEST
      PointInTimeRecoverySpecification:
        PointInTimeRecoveryEnabled: !If [IsProd, true, false]
      AttributeDefinitions:
        - AttributeName: order_id
          AttributeType: S
      KeySchema:
        - AttributeName: order_id
          KeyType: HASH
      Tags:
        - Key: Environment
          Value: !Ref EnvName

  # 通过 SSM Parameter Store 共享物理表名，避免 Cross-Stack Export 强耦合锁死
  OrdersTableNameParam:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/${EnvName}/orders/table-name"
      Type: String
      Value: !Ref OrdersTable

Outputs:
  OrdersTableName:
    Description: Generated physical DynamoDB table name
    Value: !Ref OrdersTable
```

### 使用 AWS CLI 验证模板、启用终止保护、预览 Change Set 并检测漂移

```bash
# 1. 静态语法验证
aws cloudformation validate-template \
  --template-body file://orders-storage.yaml

# 2. 创建变更集（Change Set）而非直接覆盖线上资源
aws cloudformation create-change-set \
  --stack-name orders-storage-prod \
  --change-set-name init-prod-v1 \
  --change-set-type CREATE \
  --template-body file://orders-storage.yaml \
  --parameters ParameterKey=EnvName,ParameterValue=prod

# 3. 审查变更差异（核查 Replacement 字段是否为 True）
aws cloudformation describe-change-set \
  --stack-name orders-storage-prod \
  --change-set-name init-prod-v1 \
  --query 'Changes[].ResourceChange.{Action:Action,LogicalId:LogicalResourceId,Replacement:Replacement}'

# 4. 确认无误后执行变更集并立即开启终止保护
aws cloudformation execute-change-set \
  --stack-name orders-storage-prod \
  --change-set-name init-prod-v1

aws cloudformation wait stack-create-complete --stack-name orders-storage-prod

aws cloudformation update-termination-protection \
  --stack-name orders-storage-prod \
  --enable-termination-protection

# 5. 定期发起漂移检测（Drift Detection）
DRIFT_ID=$(aws cloudformation detect-stack-drift \
  --stack-name orders-storage-prod \
  --query 'StackDriftDetectionId' \
  --output text)

aws cloudformation describe-stack-drift-detection-status \
  --stack-drift-detection-id "$DRIFT_ID"
```
