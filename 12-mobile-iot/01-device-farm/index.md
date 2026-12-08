---
title: AWS Device Farm（真机与浏览器云端测试）
weight: 10
---

## 基础概念与核心机制

- **官方文档**：[产品主页](https://aws.amazon.com/device-farm/) ∙ [开发者指南](https://docs.aws.amazon.com/devicefarm/latest/developerguide/) ∙ [支持的测试框架列表](https://docs.aws.amazon.com/devicefarm/latest/developerguide/test-types-overview.html) ∙ [云端真机清单](https://aws.amazon.com/device-farm/device-list/) ∙ [桌面浏览器测试指南](https://docs.aws.amazon.com/devicefarm/latest/developerguide/testgrid.html) ∙ [常见问题 FAQ](https://aws.amazon.com/device-farm/faq/) ∙ [定价说明](https://aws.amazon.com/device-farm/pricing/)

**AWS Device Farm** 是 AWS 提供的云端真机与浏览器应用测试服务，允许移动和 Web 开发团队在 AWS 数据中心托管的**真实物理手机、平板设备**及**托管桌面浏览器**上并行运行自动化测试或交互式远程调试，无需自行采购和维护昂贵的真机实验室。

### 两大核心测试域

1. **移动应用真机测试（Mobile App Testing）**：
   - **真实物理设备**：覆盖主流 **iOS**、**Android**（含 Amazon Fire OS / Kindle Fire）真机以及移动浏览器 Web 应用，避免模拟器在 GPU 渲染、内存回收、传感器与厂商 ROM 行为上的失真。
   - **自动化测试运行（Automated Runs）**：支持打包上传 `.ipa` / `.apk` 应用包与测试套件，在选定的 **Device Pool（设备池）** 上并行执行 **Appium**（Java/Python/Node.js/Ruby）、**XCTest / XCUITest**（iOS）、**Espresso / Android Instrumentation** 等框架测试，自动采集每台设备的全程操作录像、截屏、Appium/系统日志（Logcat / Syslog）以及 CPU/内存性能采样曲线。
   - **远程交互式真机访问（Remote Access）**：通过浏览器直接滑动、点击、安装应用并实时查看日志，用于快速复现特定机型或特定操作系统版本下的线上疑难缺陷。
   - **私有设备（Private Devices）与 VPC 接入**：企业可租用独占的物理真机（免排队、可持久化特定配置与安全策略），并支持配置 Amazon VPC 连接以测试仅在内网可达的预发环境后端接口。
2. **桌面浏览器测试（Desktop Browser Testing）**：
   - 提供免运维的云端 **Selenium WebDriver** 网格（支持 Windows 上的 Chrome、Firefox 与 Microsoft Edge 多版本），通过 `CreateTestGridUrl` API 签发临时网格地址供本地或 CI 中的 Selenium（以及兼容 WebDriver 协议的自动化脚本）并发运行，自动留存测试会话视频与浏览器控制台日志，同样支持接入私有 VPC 测试内网 Web 应用。

## 选型替代与锁定风险

- **极低的锁定风险**：Device Farm 仅作为 CI/CD 流水线末端的测试执行基础设施，你的测试用例完全基于开放标准框架（Appium、XCTest、Espresso、Selenium 等）编写，迁移至其他云测平台几乎只需更换上传脚本与执行端点。
- **主要替代与互补方案**：
  - **BrowserStack / Sauce Labs / LambdaTest**：第三方商业云测平台，通常拥有更丰富的全球最新机型上新速度、更完善的桌面浏览器（含 macOS Safari 与原生 Playwright 云网格支持）以及更成熟的开箱即用 CI 插件生态。
  - **Firebase Test Lab（Google Cloud）**：在 Android 生态（尤其是 Android 虚拟设备与 Robo 探索测试）以及与 Firebase Crashlytics 联动方面体验极佳。
  - **中国大陆本土云测平台（如腾讯 WeTest、阿里云 EMAS 移动测试）**：由于 Device Farm 缺少中国本土手机厂商机型，面向国内 C 端用户的移动团队通常必须搭配国内真机云测平台覆盖华为、小米、OPPO、vivo、荣耀等主流国产 ROM。
  - **自建小型 OpenSTF / Appium 机架**：适合需要测试蓝牙外设、NFC、SIM 卡运营商通话/短信、特定国行定制硬件或合规严禁安装包离开内网的团队。

## 实战技巧与最佳实践

- **善用免费试用与合理选择计费模式**：Device Farm 为新账号提供一次性 **1,000 设备分钟**的免费评估试用额度。进入正式使用后提供三种计费模式：
  - **按设备分钟按量计费（Metered，约 \$0.17/设备分钟）**：适合每周发版前做少量回归测试、或测试频次不可预测的小型团队。
  - **不限时长设备槽位（Unmetered Device Slots，约 \$200/槽位/月）**：适合持续集成（每次 PR/每日构建）高频触发大规模自动化回归测试的团队，单月单槽位跑满超过约 1,176 分钟（约 19.6 小时）即比按量计费更划算。
  - **私有独占设备（Private Devices，约 \$200+/台/月起）**：适合金融/医疗等高合规场景或急需消除热门旗舰机型排队等待的团队。
- **使用多设备池随机轮询机制降低排队等待**：在公共设备池中，热门新机型经常处于繁忙排队状态。一个非常实用的实战技巧是**预先创建多个包含不同备选机型的 Device Pool**，每次 CI 触发时动态检查并随机挑选当前空闲的设备池执行测试，显著缩短流水线阻塞时间。
- **善用 Custom Test Environment（自定义测试环境 YAML）**：Device Farm 的自定义模式允许通过 `testspec.yml` 精确控制测试容器内的依赖安装、Appium 版本切换、测试前数据准备与报告收集，摆脱默认内置环境版本滞后的限制。
- **参考官方博客积累测试脚手架**：[AWS Front-End Web & Mobile 博客](https://aws.amazon.com/blogs/mobile/) 持续发布了大量将 Device Farm 集成至 CodeBuild、GitHub Actions 与移动应用流水线的实战范例。

## 常见坑点、配额与计费限制

{{< callout warning "真机硬件边界、国产安卓机型缺失与排队波动" >}}
- **所有云端真机均未插 SIM 卡**：Device Farm 的手机全部通过 Wi-Fi 联网，**没有实体 SIM 卡或蜂窝移动网络**，因此无法用于测试依赖运营商网络、短信验证码直收（SMS）、来电中断或 eSIM 切换的功能。
- **缺少主流中国大陆安卓厂商设备**：Device Farm 公共机房主要面向欧美与国际市场，**通常不包含华为（Huawei）、魅族（Meizu）、联想（Lenovo）等中国厂商的主力国内机型**，选型前务必实时核查[官方支持设备清单](https://aws.amazon.com/device-farm/device-list/)。
- **热门机型可用性不均**：公共真机资源池按先到先得调度，最新发布的热门旗舰机（如当年新款 iPhone 或 Galaxy 旗舰）需求远高于老旧机型，高峰期可能面临较长排队等待时间。
{{< /callout >}}

- **仅部署在单一区域（`us-west-2`）**：AWS Device Farm 目前仅在**美国西部（俄勒冈，`us-west-2`）** 区域提供服务。国内或亚太团队在使用远程交互调试会话时会感受到跨洋网络延迟，编写自动化脚本与 CLI 调用时也必须显式指定 `--region us-west-2`。
- **底层 API / CLI 繁琐，缺少开箱即用的全平台封装**：Device Farm 的原生 API 与 CLI 属于偏底层接口（触发一次自动化测试需要依次调用 `create-upload` 申请预签名 URL -> `curl` 上传安装包 -> 轮询状态为 `SUCCEEDED` -> 上传测试包 -> 上传 `testspec.yml` -> `schedule-run` -> 轮询结果），且 AWS 官方插件无法覆盖所有 CI/CD 工具链与定制需求，团队往往需要自行封装几十行 Python/Shell 脚手架脚本。
- **测试框架覆盖并非百分之百**：虽然支持主流移动端与 Web 框架，但对部分冷门跨端框架或极新版本运行时可能存在兼容性滞后，立项前务必核对[官方支持测试类型文档](https://docs.aws.amazon.com/devicefarm/latest/developerguide/test-types-overview.html)。
- **Playwright 支持现状说明**：Device Farm 的桌面浏览器测试（Test Grid）原生面向 **Selenium WebDriver** 协议设计；若团队使用 **Playwright**，在 AWS 上通常需要结合容器化 CI（如 CodeBuild / GitHub Actions 运行官方 Playwright 镜像）或经由兼容 Selenium Grid 的配置接入，切勿误以为 Device Farm Test Grid 提供原生 Playwright 协议直连。

## 应用示例：典型场景与落地配置

**适用业务场景**：移动研发团队在 GitHub Actions / AWS CodeBuild 完成 Android `.apk` 打包后，通过 Python `boto3` 封装脚本自动上传安装包与 Appium 测试包至位于 `us-west-2` 的 AWS Device Farm，在预设的 Android 真机池并行执行回归测试并等待测试结果回传 CI 门禁。

### Python `boto3` 自动化上传并触发真机测试运行

```python
import os
import time
import urllib.request
import boto3

# 注意：AWS Device Farm 仅位于 us-west-2 区域
df = boto3.client("devicefarm", region_name="us-west-2")


def upload_artifact(project_arn: str, file_path: str, upload_type: str) -> str:
    """申请预签名 URL、PUT 上传文件并等待 Device Farm 处理完成"""
    name = os.path.basename(file_path)
    upload = df.create_upload(
        projectArn=project_arn,
        name=name,
        type=upload_type,
        contentType="application/octet-stream",
    )["upload"]

    with open(file_path, "rb") as f:
        req = urllib.request.Request(
            upload["url"],
            data=f.read(),
            method="PUT",
            headers={"Content-Type": "application/octet-stream"},
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200

    # 轮询上传解析状态直至 SUCCEEDED
    while True:
        status = df.get_upload(arn=upload["arn"])["upload"]["status"]
        if status == "SUCCEEDED":
            return upload["arn"]
        if status == "FAILED":
            raise RuntimeError(f"Upload failed for {name}")
        time.sleep(3)


def run_android_regression(project_arn: str, device_pool_arn: str) -> None:
    app_arn = upload_artifact(project_arn, "build/app-release.apk", "ANDROID_APP")
    test_pkg_arn = upload_artifact(
        project_arn, "tests/appium-tests.zip", "APPIUM_PYTHON_TEST_PACKAGE"
    )

    run = df.schedule_run(
        projectArn=project_arn,
        appArn=app_arn,
        devicePoolArn=device_pool_arn,
        name="ci-android-smoke-regression",
        test={
            "type": "APPIUM_PYTHON",
            "testPackageArn": test_pkg_arn,
        },
        executionConfiguration={
            "jobTimeoutMinutes": 20,
            "accountsCleanup": True,
            "appPackagesCleanup": True,
            "videoCapture": True,
        },
    )["run"]

    print(f"Scheduled Device Farm Run: {run['arn']}")


if __name__ == "__main__":
    run_android_regression(
        project_arn="arn:aws:devicefarm:us-west-2:123456789012:project:example-id",
        device_pool_arn="arn:aws:devicefarm:us-west-2:123456789012:devicepool:example-id/pool-id",
    )
```

### 使用 AWS CLI 获取托管桌面浏览器 Selenium Test Grid URL

```bash
# 为托管桌面浏览器 Selenium 会话生成 5 分钟有效的远程 WebDriver URL
aws devicefarm create-test-grid-url \
  --region us-west-2 \
  --project-arn "arn:aws:devicefarm:us-west-2:123456789012:testgrid-project:example-grid-id" \
  --expires-in-seconds 300 \
  --query 'url' \
  --output text
```
