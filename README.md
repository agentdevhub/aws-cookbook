# AWS 实战手册 · AWS Cookbook

**中文（默认）** | [English](#english)

面向中文开发者的 AWS 服务与架构实践手册，基于 [open-guides/og-aws](https://github.com/open-guides/og-aws) 改编，包含 50 个服务章节、25 张可编辑架构图，以及六阶段 Web 应用架构演进。电子书正文为中文，README 提供中英双语说明。

**版权所有 © 2026 AgentDevHub。本项目原创内容版权归 AgentDevHub 所有。** 上游内容保留原作者的版权、署名与许可。

## 下载 0.1 版

| 格式 | 下载 | 用途 |
| --- | --- | --- |
| PDF | [aws-cookbook.pdf](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.pdf) | 桌面阅读、打印 |
| EPUB | [aws-cookbook.epub](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.epub) | 电子阅读器、手机阅读 |
| SHA-256 | [SHA256SUMS](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/SHA256SUMS) | 核对下载完整性 |

[全部版本](https://github.com/agentdevhub/aws-cookbook/releases) · [构建记录](https://github.com/agentdevhub/aws-cookbook/actions/workflows/release.yml)

## 目录

| 路径 | 内容 |
| --- | --- |
| `00-preface/` 至 `02-operations-and-career/` | 阅读指南、全局认知与运维基础 |
| `03-security-identity/` 至 `05-storage/` | 安全、网络、内容分发与存储 |
| `06-compute/` 至 `08-containers-serverless/` | 计算、数据库、缓存、容器与无服务器 |
| `09-messaging-integration/` 至 `12-mobile-iot/` | 消息、大数据、治理、移动端与物联网 |
| `13-architecture-evolution/`、`14-ha-and-cost/` | 六阶段架构演进、高可用与成本 |
| `drawio/`、`scripts/` | 可编辑架构图、校验与导出工具 |
| `_index.md`、封面 PNG | 书籍元数据、封面与封底 |

## 本地构建

需要 Python 3.12、Pandoc 3.8、Typst 0.15.1 与中文字体。Linux 安装 `fonts-noto-cjk`、`fonts-dejavu-core`、`fonts-liberation`。SVG 架构图已提交，导出电子书无需浏览器或 AWS 凭据。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
make all
```

结果位于 `dist/aws-cookbook.pdf` 与 `dist/aws-cookbook.epub`。可分别运行 `make check`、`make pdf`、`make epub`。导出器固定到 `requirements.txt` 中的提交。

重新渲染架构图：

```bash
npm ci --prefix _tools/drawio-renderer
make diagrams
```

需要本机 Chrome；Linux 默认 `/usr/bin/google-chrome`，其他路径可设置 `CHROME_PATH`。

## GitHub Actions 自动发布

推送版本标签后，工作流安装依赖、验证内容、从源码构建 PDF 与 EPUB、生成 SHA-256 校验文件，并创建包含这些附件的 GitHub Release：

```bash
git tag v0.2
git push origin v0.2
```

也可在 Actions 页面手动运行：分支构建只生成 Actions artifacts，标签构建会发布对应 Release。工作流使用自动提供的 `GITHUB_TOKEN`，无需个人令牌或 AWS 密钥。

## 忽略文件与敏感内容

`.gitignore` 排除以下内容：

- 凭据：`.env*`（示例模板除外）、`.aws/`、`.ssh/`、`secrets/`、`credentials*`、私钥和证书密钥容器。
- 基础设施状态：Terraform state、变量文件、本机 Terraform 配置与 Kubernetes 凭据。
- 构建产物：`dist/`、所有 PDF 和 EPUB；电子书通过 Release 附件分发。
- 本机环境：虚拟环境、`node_modules/`、Python 缓存、日志、临时文件与编辑器配置。
- 参考素材：`_upstream/`，包含本地上游资料与封面中间文件。

忽略规则不会清除已跟踪文件，也不能识别正文中的密钥。提交前仍须检查暂存内容；配置示例应使用占位符。

## 版权、许可与致谢

**版权所有 © 2026 AgentDevHub。本项目原创内容版权归 AgentDevHub 所有。**

本手册是 [The Open Guide to Amazon Web Services](https://github.com/open-guides/og-aws) 的中文改编与扩展，包括章节重组、中文内容、更新说明、应用示例与架构图。上游贡献者保留其原有版权。本手册内容按 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) 分享；使用时须署名，改编作品须以相同许可分享。版权声明不撤销该许可授予的权利。见 [LICENSE](LICENSE) 与 [NOTICE](NOTICE)。

导出管线使用 [rootsongjc/pdf-book-exporter](https://github.com/rootsongjc/pdf-book-exporter)，架构图工具使用 [DayuanJiang/next-ai-draw-io](https://github.com/DayuanJiang/next-ai-draw-io)。第三方软件及商标受各自条款约束。本项目不是 AWS 官方出版物。

---

## English

AWS Cookbook is a Chinese-language handbook adapted from [open-guides/og-aws](https://github.com/open-guides/og-aws). It includes 50 service chapters, 25 editable architecture diagrams and six stages of web application architecture evolution. This README is bilingual; the book text is in Chinese.

**Copyright © 2026 AgentDevHub. All original contributions to this project are copyrighted by AgentDevHub.** Upstream contributors retain their rights and attribution.

### Download version 0.1

[PDF](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.pdf) · [EPUB](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/aws-cookbook.epub) · [SHA-256 checksums](https://github.com/agentdevhub/aws-cookbook/releases/download/v0.1/SHA256SUMS) · [All releases](https://github.com/agentdevhub/aws-cookbook/releases)

### Build and publish

Install Python 3.12, Pandoc 3.8, Typst 0.15.1 and CJK fonts. Create a virtual environment, install `requirements.txt`, then run `make all`. Outputs are written to `dist/`. Use `make check`, `make pdf` or `make epub` for individual tasks. Committed SVGs allow builds without Chrome or AWS credentials. To regenerate diagrams, run `npm ci --prefix _tools/drawio-renderer` and `make diagrams`; set `CHROME_PATH` if necessary.

Push a version tag such as `v0.2` to trigger GitHub Actions. It validates sources, builds both ebook formats, generates checksums and publishes a GitHub Release. A manual branch run produces downloadable Actions artifacts.

### Ignored files

`.gitignore` excludes credentials and private keys, environment files, Terraform state and variables, Kubernetes credentials, local dependencies, caches, logs, upstream scratch material and generated PDF/EPUB files. Ignore rules do not remove tracked files or detect secrets embedded in source content. Review staged changes before publishing.

### Copyright and license

Copyright © 2026 AgentDevHub. Original contributions belong to AgentDevHub. This handbook adapts and extends The Open Guide to Amazon Web Services; upstream contributors retain their copyrights. Handbook content is shared under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), requiring attribution and the same license for adaptations. This copyright statement does not override those permissions. See [LICENSE](LICENSE) and [NOTICE](NOTICE). Third-party software and trademarks retain their own terms. This project is not an official AWS publication.
