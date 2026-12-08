#!/usr/bin/env python3
"""Generate clean print-resolution A4 cover.png and back-cover.png via pure SVG + rsvg-convert."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP_DIR = ROOT / "_upstream" / "covers"
TMP_DIR.mkdir(parents=True, exist_ok=True)

COVER_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="2263" viewBox="0 0 1600 2263">
  <rect width="1600" height="2263" fill="#161E2E"/>
  <!-- Architectural grid & AWS boundary accent motif -->
  <rect x="96" y="96" width="1408" height="2071" fill="none" stroke="#2D3B50" stroke-width="2"/>
  <rect x="96" y="96" width="1408" height="14" fill="#FF9900"/>

  <!-- Top editorial bar -->
  <text x="150" y="196" fill="#FF9900" font-family="Helvetica, Arial, sans-serif" font-size="24" font-weight="700" letter-spacing="4">AWS ARCHITECTURE &amp; ENGINEERING COOKBOOK</text>
  <line x1="150" y1="226" x2="1450" y2="226" stroke="#2D3B50" stroke-width="1.5"/>

  <!-- Main Title Block -->
  <text x="150" y="420" fill="#FFFFFF" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="112" font-weight="700">AWS 实战手册</text>
  <text x="150" y="510" fill="#CBD5E1" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="40" font-weight="400">从核心单服务原理解析到高可用生产架构演进</text>
  <line x1="150" y1="566" x2="420" y2="566" stroke="#FF9900" stroke-width="6"/>

  <!-- Clean layered cloud topology schematic (purposeful architectural visual identity) -->
  <g transform="translate(150, 680)">
    <!-- AWS Cloud Frame -->
    <rect x="0" y="0" width="1300" height="860" rx="8" fill="#1E293B" stroke="#475569" stroke-width="2.5"/>
    <text x="32" y="44" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="22" font-weight="700">AWS Cloud</text>

    <!-- Edge Layer -->
    <rect x="44" y="88" width="240" height="716" rx="6" fill="#162032" stroke="#8C4FFF" stroke-width="2" stroke-dasharray="8 6"/>
    <text x="68" y="128" fill="#C4B5FD" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700">Edge &amp; Security</text>

    <rect x="74" y="176" width="180" height="92" rx="6" fill="#232F3E" stroke="#8C4FFF" stroke-width="2"/>
    <text x="164" y="216" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">Route 53</text>
    <text x="164" y="246" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">DNS / Routing</text>

    <rect x="74" y="328" width="180" height="92" rx="6" fill="#232F3E" stroke="#DD344C" stroke-width="2"/>
    <text x="164" y="368" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">AWS WAF</text>
    <text x="164" y="398" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">ACM / Edge ACL</text>

    <rect x="74" y="480" width="180" height="92" rx="6" fill="#232F3E" stroke="#8C4FFF" stroke-width="2"/>
    <text x="164" y="520" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">CloudFront</text>
    <text x="164" y="550" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">Global CDN</text>

    <rect x="74" y="632" width="180" height="92" rx="6" fill="#232F3E" stroke="#3F8624" stroke-width="2"/>
    <text x="164" y="672" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">Amazon S3</text>
    <text x="164" y="702" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">OAC / Glacier</text>

    <!-- VPC Frame -->
    <rect x="336" y="88" width="920" height="716" rx="6" fill="#162032" stroke="#00A4A6" stroke-width="2"/>
    <text x="364" y="128" fill="#5EEAD4" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700">VPC · Multi-AZ Production Architecture</text>

    <!-- Public / Compute Tier -->
    <rect x="368" y="164" width="250" height="608" rx="6" fill="#1B2838" stroke="#7AA116" stroke-width="1.5"/>
    <text x="390" y="200" fill="#A3E635" font-family="Helvetica, Arial, sans-serif" font-size="17" font-weight="700">Routing &amp; Compute</text>

    <rect x="396" y="240" width="194" height="96" rx="6" fill="#232F3E" stroke="#8C4FFF" stroke-width="2"/>
    <text x="493" y="282" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">ALB / API GW</text>
    <text x="493" y="312" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">L7 Ingress</text>

    <rect x="396" y="396" width="194" height="106" rx="6" fill="#232F3E" stroke="#ED7100" stroke-width="2"/>
    <text x="493" y="440" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">EC2 / ECS / EKS</text>
    <text x="493" y="472" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">Auto Scaling · Fargate</text>

    <rect x="396" y="562" width="194" height="96" rx="6" fill="#232F3E" stroke="#ED7100" stroke-width="2"/>
    <text x="493" y="604" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">AWS Lambda</text>
    <text x="493" y="634" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">Step Functions</text>

    <!-- Data & Async Tier -->
    <rect x="656" y="164" width="568" height="390" rx="6" fill="#1B2838" stroke="#00A4A6" stroke-width="1.5"/>
    <text x="680" y="200" fill="#38BDF8" font-family="Helvetica, Arial, sans-serif" font-size="17" font-weight="700">Private Subnets · Data, Cache &amp; Async</text>

    <rect x="688" y="238" width="234" height="110" rx="6" fill="#232F3E" stroke="#C925D1" stroke-width="2"/>
    <text x="805" y="284" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">Aurora / RDS</text>
    <text x="805" y="316" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">Multi-AZ Writer &amp; Reader</text>

    <rect x="956" y="238" width="234" height="110" rx="6" fill="#232F3E" stroke="#C925D1" stroke-width="2"/>
    <text x="1073" y="284" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">ElastiCache</text>
    <text x="1073" y="316" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">Valkey / Redis Cluster</text>

    <rect x="688" y="396" width="234" height="110" rx="6" fill="#232F3E" stroke="#E7157B" stroke-width="2"/>
    <text x="805" y="442" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">SNS + SQS</text>
    <text x="805" y="474" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">Fan-out · DLQ · Workers</text>

    <rect x="956" y="396" width="234" height="110" rx="6" fill="#232F3E" stroke="#C925D1" stroke-width="2"/>
    <text x="1073" y="442" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="20" font-weight="700" text-anchor="middle">DynamoDB</text>
    <text x="1073" y="474" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="15" text-anchor="middle">Streams · Global Tables</text>

    <!-- Governance & Analytics Strip -->
    <rect x="656" y="586" width="568" height="186" rx="6" fill="#1B2838" stroke="#E7157B" stroke-width="1.5"/>
    <text x="680" y="622" fill="#F472B6" font-family="Helvetica, Arial, sans-serif" font-size="17" font-weight="700">Observability, IaC &amp; Analytics</text>

    <rect x="688" y="648" width="154" height="94" rx="6" fill="#232F3E" stroke="#E7157B" stroke-width="2"/>
    <text x="765" y="688" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="18" font-weight="700" text-anchor="middle">CloudWatch</text>
    <text x="765" y="716" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="14" text-anchor="middle">Metrics &amp; Logs</text>

    <rect x="863" y="648" width="154" height="94" rx="6" fill="#232F3E" stroke="#E7157B" stroke-width="2"/>
    <text x="940" y="688" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="18" font-weight="700" text-anchor="middle">CloudFormation</text>
    <text x="940" y="716" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="14" text-anchor="middle">IaC &amp; Stacks</text>

    <rect x="1038" y="648" width="154" height="94" rx="6" fill="#232F3E" stroke="#8C4FFF" stroke-width="2"/>
    <text x="1115" y="688" fill="#FFFFFF" font-family="Helvetica, Arial, sans-serif" font-size="18" font-weight="700" text-anchor="middle">Kinesis / EMR</text>
    <text x="1115" y="716" fill="#94A3B8" font-family="Helvetica, Arial, sans-serif" font-size="14" text-anchor="middle">Redshift · BI</text>

    <!-- Clean orthogonal connectors -->
    <path d="M 254 526 L 320 526 L 320 288 L 396 288" fill="none" stroke="#FF9900" stroke-width="3"/>
    <path d="M 164 572 L 164 632" fill="none" stroke="#3F8624" stroke-width="2.5"/>
    <path d="M 493 336 L 493 396" fill="none" stroke="#FF9900" stroke-width="3"/>
    <path d="M 590 449 L 640 449 L 640 293 L 688 293" fill="none" stroke="#38BDF8" stroke-width="2.5"/>
    <path d="M 590 449 L 688 449" fill="none" stroke="#F472B6" stroke-width="2.5"/>
    <path d="M 590 610 L 640 610 L 640 451 L 688 451" fill="none" stroke="#F472B6" stroke-width="2.5"/>
  </g>

  <!-- Bottom metadata strip -->
  <line x1="150" y1="1860" x2="1450" y2="1860" stroke="#2D3B50" stroke-width="1.5"/>
  <text x="150" y="1930" fill="#F8FAFC" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="32" font-weight="600">全量覆盖 50 项核心 AWS 服务原理与最新官方文档</text>
  <text x="150" y="1986" fill="#94A3B8" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="26">配套 25 张高清晰度矢量架构图 · 六阶 Web 应用架构递进实战 · PDF / EPUB 双格式出版</text>
  <text x="150" y="2096" fill="#FF9900" font-family="Helvetica, Arial, sans-serif" font-size="26" font-weight="700">aws-cookbook · 2026 Edition</text>
</svg>
"""

BACK_COVER_SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="2263" viewBox="0 0 1600 2263">
  <rect width="1600" height="2263" fill="#161E2E"/>
  <rect x="96" y="96" width="1408" height="2071" fill="none" stroke="#2D3B50" stroke-width="2"/>
  <rect x="96" y="2153" width="1408" height="14" fill="#FF9900"/>

  <text x="180" y="280" fill="#FF9900" font-family="Helvetica, Arial, sans-serif" font-size="24" font-weight="700" letter-spacing="4">ABOUT THIS HANDBOOK</text>
  <text x="180" y="366" fill="#FFFFFF" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="60" font-weight="700">AWS 实战手册</text>
  <line x1="180" y1="416" x2="360" y2="416" stroke="#FF9900" stroke-width="5"/>

  <g fill="#CBD5E1" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="30">
    <text x="180" y="510">本书面向一线中文开发者编写，围绕真实生产实践系统梳理 AWS 核心服务原理、</text>
    <text x="180" y="564">最新官方文档规范与多服务联动架构设计方法。</text>

    <text x="180" y="670" fill="#FFFFFF" font-weight="700">核心内容亮点</text>
    <text x="180" y="732">•  系统覆盖 50 个独立 AWS 核心服务及周边生态，结构完整清晰</text>
    <text x="180" y="790">•  保留英文核心技术名词，地道中文工程表述，拒绝翻译腔与空洞比喻</text>
    <text x="180" y="848">•  全面核校最新官方文档：S3 强一致性、IPv4 计费新规、EBS gp3、</text>
    <text x="214" y="898">Valkey、Aurora Serverless v2、Amazon Data Firehose 与退役服务迁移</text>
    <text x="180" y="956">•  每个服务新增「典型应用示例」，配套 CLI / boto3 / IaC 实战配置</text>
    <text x="180" y="1014">•  25 张标准矢量架构图，以六阶瓶颈驱动逻辑串联高可用生产演进</text>
  </g>

  <rect x="180" y="1140" width="1240" height="360" rx="8" fill="#1E293B" stroke="#334155" stroke-width="2"/>
  <text x="224" y="1206" fill="#FF9900" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="28" font-weight="700">五大部分结构</text>
  <g fill="#E2E8F0" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="26">
    <text x="224" y="1264">第一部分 · 全局认知与运维基础（选型全景、跨云矩阵、CLI/Boto3 与认证）</text>
    <text x="224" y="1312">第二部分 · 安全、网络与存储基石（IAM/KMS/ACM/WAF、VPC/ELB/CDN、S3/EBS/EFS）</text>
    <text x="224" y="1360">第三部分 · 计算、数据库、容器与无服务器（EC2/ASG、RDS/Aurora/DynamoDB、ECS/EKS/Lambda）</text>
    <text x="224" y="1408">第四部分 · 应用集成、大数据、治理与终端（SQS/SNS/SES、Kinesis/EMR/Redshift、CloudWatch/IoT）</text>
    <text x="224" y="1456">第五部分 · 由浅及深：多服务联动架构六阶演进与高可用成本优化</text>
  </g>

  <line x1="180" y1="1940" x2="1420" y2="1940" stroke="#2D3B50" stroke-width="1.5"/>
  <text x="180" y="2005" fill="#94A3B8" font-family="PingFang SC, Noto Sans CJK SC, Heiti SC, sans-serif" font-size="24">本手册遵循 CC BY-SA 4.0 许可协议开放分享，持续同步最新 AWS 官方文档。</text>
  <text x="180" y="2052" fill="#64748B" font-family="Helvetica, Arial, sans-serif" font-size="22">AWS Architecture &amp; Engineering Cookbook · PDF &amp; EPUB3 Edition</text>
</svg>
"""


def render(svg_text: str, name: str) -> None:
    svg_path = TMP_DIR / f"{name}.svg"
    png_path = ROOT / f"{name}.png"
    svg_path.write_text(svg_text, encoding="utf-8")
    subprocess.run(
        ["rsvg-convert", "-w", "1600", "-h", "2263", "-o", str(png_path), str(svg_path)],
        check=True,
    )
    print(f"Generated {png_path} ({png_path.stat().st_size} bytes)")


if __name__ == "__main__":
    render(COVER_SVG, "cover")
    render(BACK_COVER_SVG, "back-cover")
