#!/usr/bin/env python3
"""Generate all 25 Next AI Draw.io (mxgraph.aws4) .drawio architecture diagrams + drawio/diagrams.json.

Visual grammar strictly matches DayuanJiang/next-ai-draw-io (aws-ha.svg & aws4.md):
- Standard mxgraph.aws4 group boundaries (AWS Cloud, Region, VPC, AZ, Public/Private Subnets, ASG, Corporate DC)
- Official category-colored mxgraph.aws4 icons (strictly validated against bundled aws4.md)
- Clean orthogonal routing with explicit exit/entry ports, obstacle-avoiding waypoints,
  and side/top label placement on vertical-port icons so zero edges cross icons or text labels
- Zero html=1 (using &#10; line breaks) so draw.io exports native SVG <text><tspan> cleanly
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DRAWIO_DIR = ROOT / "drawio"
DRAWIO_DIR.mkdir(parents=True, exist_ok=True)
AWS4_REF = ROOT / "_tools/drawio-renderer/node_modules/@next-ai-drawio/mcp-server/dist/shape-libraries/aws4.md"

VALID_AWS4_SHAPES: set[str] = set()
if AWS4_REF.is_file():
    VALID_AWS4_SHAPES = set(re.findall(r"^- `([a-z0-9_]+)`$", AWS4_REF.read_text(encoding="utf-8"), re.M))

# Official AWS4 category colors
C_COMPUTE = "#ED7100"
C_STORAGE = "#3F8624"
C_DATABASE = "#C925D1"
C_NETWORK = "#8C4FFF"
C_SECURITY = "#DD344C"
C_INTEGRATION = "#E7157B"
C_ANALYTICS = "#8C4FFF"
C_MANAGEMENT = "#E7157B"
C_IOT = "#3F8624"
C_MOBILE = "#DD344C"
C_DARK = "#232F3D"

DIRECT_SHAPES = {
    "users",
    "client",
    "mobile_client",
    "internet_alt2",
    "application_load_balancer",
    "network_load_balancer",
    "nat_gateway",
    "internet_gateway",
    "endpoint",
    "endpoints",
    "elastic_ip_address",
    "ami",
    "rds_instance",
    "rds_postgresql_instance",
    "rds_mysql_instance",
    "aurora_instance",
    "rds_proxy",
    "ecs_service",
    "ecs_task",
    "lambda_function",
    "dynamodb_dax",
    "dynamodb_stream",
    "elastic_block_store_volume_gp3",
    "elastic_file_system_standard",
    "s3_express_one_zone",
    "glacier_deep_archive",
    "git_repository",
    "command_line_interface",
    "role",
}


class AwsDiagram:
    def __init__(self, name: str, width: int = 1160, height: int = 760) -> None:
        self.name = name
        self.width = width
        self.height = height
        self.cells: list[str] = [
            '<mxCell id="0"/>',
            '<mxCell id="1" parent="0"/>',
        ]

    @staticmethod
    def _val(text: str) -> str:
        return escape(text).replace("\n", "&#10;")

    def group(
        self,
        cid: str,
        label: str,
        kind: str,
        x: int,
        y: int,
        w: int,
        h: int,
        parent: str = "1",
    ) -> str:
        base = "verticalAlign=top;align=left;spacingLeft=30;container=1;collapsible=0;pointerEvents=0;fontSize=12;fontStyle=1;html=0;"
        styles = {
            "cloud": f"shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_aws_cloud_alt;strokeColor=#232F3E;fillColor=none;fontColor=#232F3E;{base}",
            "region": f"shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_region;strokeColor=#00A4A6;fillColor=none;fontColor=#147EBA;dashed=1;{base}",
            "vpc": f"shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_vpc2;strokeColor=#8C4FFF;fillColor=none;fontColor=#8C4FFF;{base}",
            "az": "fillColor=none;strokeColor=#147EBA;dashed=1;verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontColor=#147EBA;container=1;collapsible=0;pointerEvents=0;fontSize=12;fontStyle=1;html=0;",
            "public": f"shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_security_group;grStroke=0;strokeColor=#7AA116;fillColor=#F2F6E8;fontColor=#248814;{base}",
            "private": f"shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_security_group;grStroke=0;strokeColor=#00A4A6;fillColor=#E6F6F7;fontColor=#147EBA;{base}",
            "asg": "shape=mxgraph.aws4.groupCenter;grIcon=mxgraph.aws4.group_auto_scaling_group;grStroke=1;strokeColor=#D86613;fillColor=none;verticalAlign=top;align=center;fontColor=#D86613;dashed=1;spacingTop=26;container=1;collapsible=0;pointerEvents=0;fontSize=11;fontStyle=1;html=0;",
            "sg": "fillColor=none;strokeColor=#DD3522;verticalAlign=top;align=left;spacingLeft=10;spacingTop=4;fontColor=#DD3522;container=1;collapsible=0;pointerEvents=0;fontSize=11;fontStyle=1;html=0;",
            "datacenter": f"shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_corporate_data_center;strokeColor=#7D8998;fillColor=#F8FAFC;fontColor=#5A6C86;{base}",
            "account": f"shape=mxgraph.aws4.group;grIcon=mxgraph.aws4.group_account;strokeColor=#CD2264;fillColor=none;fontColor=#CD2264;{base}",
            "zone": "rounded=1;fillColor=#F8FAFC;strokeColor=#94A3B8;dashed=1;verticalAlign=top;align=left;spacingLeft=12;spacingTop=6;fontColor=#334155;container=1;collapsible=0;pointerEvents=0;fontSize=12;fontStyle=1;html=0;",
        }
        style = styles[kind]
        self.cells.append(
            f'<mxCell id="{cid}" value="{self._val(label)}" style="{style}" vertex="1" parent="{parent}">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/>'
            f"</mxCell>"
        )
        return cid

    def icon(
        self,
        cid: str,
        label: str,
        shape: str,
        color: str,
        x: int,
        y: int,
        parent: str = "1",
        size: int = 56,
        direct: bool | None = None,
        label_pos: str = "bottom",
    ) -> str:
        if VALID_AWS4_SHAPES and shape not in VALID_AWS4_SHAPES:
            raise ValueError(f"[{self.name}] Invalid mxgraph.aws4 shape '{shape}' (not in aws4.md)")
        use_direct = (shape in DIRECT_SHAPES) if direct is None else direct
        if label_pos == "bottom":
            lbl_style = "verticalLabelPosition=bottom;verticalAlign=top;align=center;"
        elif label_pos == "top":
            lbl_style = "verticalLabelPosition=top;verticalAlign=bottom;align=center;spacingBottom=4;"
        elif label_pos == "right":
            lbl_style = "labelPosition=right;verticalLabelPosition=middle;align=left;verticalAlign=middle;spacingLeft=6;"
        elif label_pos == "bottom_right":
            lbl_style = "labelPosition=right;verticalLabelPosition=bottom;align=left;verticalAlign=top;spacingLeft=4;spacingTop=2;"
        elif label_pos == "bottom_left":
            lbl_style = "labelPosition=left;verticalLabelPosition=bottom;align=right;verticalAlign=top;spacingRight=4;spacingTop=2;"
        else:
            lbl_style = "labelPosition=left;verticalLabelPosition=middle;align=right;verticalAlign=middle;spacingRight=6;"

        if use_direct:
            style = f"shape=mxgraph.aws4.{shape};fillColor={color};strokeColor=none;{lbl_style}fontColor=#232F3E;fontSize=11;html=0;"
        else:
            style = f"shape=mxgraph.aws4.resourceIcon;resIcon=mxgraph.aws4.{shape};fillColor={color};strokeColor=#ffffff;{lbl_style}fontColor=#232F3E;fontSize=11;html=0;"
        self.cells.append(
            f'<mxCell id="{cid}" value="{self._val(label)}" style="{style}" vertex="1" parent="{parent}">'
            f'<mxGeometry x="{x}" y="{y}" width="{size}" height="{size}" as="geometry"/>'
            f"</mxCell>"
        )
        return cid

    def edge(
        self,
        cid: str,
        source: str,
        target: str,
        label: str = "",
        exit_xy: tuple[float, float] = (1.0, 0.5),
        entry_xy: tuple[float, float] = (0.0, 0.5),
        waypoints: list[tuple[int, int]] | None = None,
        dashed: bool = False,
        color: str = "#545B64",
        bidirectional: bool = False,
    ) -> str:
        dash = "dashed=1;" if dashed else ""
        start = "startArrow=classic;startFill=1;" if bidirectional else ""
        style = (
            f"edgeStyle=orthogonalEdgeStyle;rounded=1;orthogonalLoop=1;jettySize=auto;"
            f"strokeColor={color};strokeWidth=1.4;{dash}{start}"
            f"endArrow=classic;endFill=1;fontColor=#232F3E;fontSize=10;labelBackgroundColor=#ffffff;"
            f"exitX={exit_xy[0]};exitY={exit_xy[1]};exitDx=0;exitDy=0;"
            f"entryX={entry_xy[0]};entryY={entry_xy[1]};entryDx=0;entryDy=0;html=0;"
        )
        if waypoints:
            pts = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in waypoints)
            geom = f'<mxGeometry relative="1" as="geometry"><Array as="points">{pts}</Array></mxGeometry>'
        else:
            geom = '<mxGeometry relative="1" as="geometry"/>'
        self.cells.append(
            f'<mxCell id="{cid}" value="{self._val(label)}" style="{style}" edge="1" parent="1" source="{source}" target="{target}">'
            f"{geom}</mxCell>"
        )
        return cid

    def save(self, filename: str) -> Path:
        body = "\n        ".join(self.cells)
        xml = (
            f'<mxfile host="next-ai-draw-io" modified="2026-12-07T00:00:00.000Z" version="24.0.0" type="device">\n'
            f'  <diagram id="{self.name}" name="{escape(self.name)}">\n'
            f'    <mxGraphModel dx="{self.width}" dy="{self.height}" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="{self.width}" pageHeight="{self.height}" math="0" shadow="0">\n'
            f"      <root>\n"
            f"        {body}\n"
            f"      </root>\n"
            f"    </mxGraphModel>\n"
            f"  </diagram>\n"
            f"</mxfile>\n"
        )
        p = DRAWIO_DIR / filename
        p.write_text(xml, encoding="utf-8")
        return p


def build_01_global_infra() -> None:
    d = AwsDiagram("01-global-infra", 1140, 640)
    d.icon("users", "全球用户", "users", C_DARK, 24, 250)
    cloud = d.group("cloud", "AWS Cloud (Global Infrastructure)", "cloud", 125, 20, 990, 590)

    edge_zone = d.group("edge", "Global Edge Network (边缘节点)", "zone", 28, 46, 230, 510, parent=cloud)
    d.icon("r53", "Amazon Route 53\n(全球 Anycast DNS)", "route_53", C_NETWORK, 86, 76, parent=edge_zone)
    d.icon("cf", "Amazon\nCloudFront", "cloudfront", C_NETWORK, 118, 234, parent=edge_zone, label_pos="top")
    d.icon("waf", "AWS WAF / Shield\n(边缘安全防护)", "waf", C_SECURITY, 118, 378, parent=edge_zone, label_pos="bottom")

    reg = d.group("reg", "Region (如 ap-northeast-1 东京 / us-east-1)", "region", 295, 46, 665, 510, parent=cloud)
    vpc = d.group("vpc", "VPC (跨可用区逻辑隔离网络)", "vpc", 24, 46, 430, 434, parent=reg)
    aza = d.group("aza", "Availability Zone A (独立电力/网络)", "az", 20, 42, 390, 175, parent=vpc)
    d.icon("ec2a", "EC2 / ECS", "ec2", C_COMPUTE, 60, 64, parent=aza)
    d.icon("rdsa", "RDS 主节点", "rds_instance", C_DATABASE, 246, 64, parent=aza, label_pos="right")

    azb = d.group("azb", "Availability Zone B (物理隔离容灾)", "az", 20, 238, 390, 175, parent=vpc)
    d.icon("ec2b", "EC2 / ECS", "ec2", C_COMPUTE, 60, 64, parent=azb, label_pos="top")
    d.icon("rdsb", "RDS 备节点", "rds_instance", C_DATABASE, 246, 64, parent=azb)

    d.icon("s3", "Amazon S3\n(区域级高持久存储)", "s3", C_STORAGE, 520, 118, parent=reg)
    d.icon("ddb", "Amazon DynamoDB\n(区域级自动多 AZ)", "dynamodb", C_DATABASE, 520, 310, parent=reg)

    d.edge("e1", "users", "r53", "DNS", (0.5, 0.0), (0.0, 0.5), waypoints=[(52, 170)])
    d.edge("e2", "users", "cf", "HTTPS", (1.0, 0.5), (0.0, 0.5), waypoints=[(140, 278), (140, 328)])
    d.edge("e3", "waf", "cf", "过滤", (0.5, 0.0), (0.5, 1.0), dashed=True, color=C_SECURITY)
    d.edge("e4", "cf", "ec2a", "动态回源", (1.0, 0.35), (0.0, 0.5))
    d.edge("e5", "cf", "ec2b", "动态回源", (1.0, 0.65), (0.0, 0.5))
    d.edge("e6", "ec2a", "rdsa", "读写", (1.0, 0.5), (0.0, 0.5))
    d.edge("e7", "rdsa", "rdsb", "同步复制", (0.5, 1.0), (0.5, 0.0), dashed=True)
    d.edge("e8", "ec2a", "s3", "区域 API", (0.5, 0.0), (0.0, 0.5), waypoints=[(552, 206)])
    d.edge("e9", "ec2b", "ddb", "区域 API", (0.5, 1.0), (0.0, 0.5), waypoints=[(552, 540), (892, 540), (892, 404)])
    d.save("01-global-infra.drawio")


def build_02_multi_account_iac() -> None:
    d = AwsDiagram("02-multi-account-iac", 1160, 620)
    d.icon("eng", "研发 / SRE 团队", "users", C_DARK, 28, 140)
    d.icon("cli", "AWS CLI v2 /\nBoto3 / Git", "command_line_interface", C_DARK, 28, 360)

    cloud = d.group("cloud", "AWS Organizations (多账号统一治理)", "cloud", 150, 20, 980, 570)
    mgmt = d.group("mgmt", "Management Account (管理与身份入口)", "account", 28, 46, 305, 490, parent=cloud)
    d.icon("org", "AWS Organizations\n(OU 与 SCP 护栏)", "organizations", C_MANAGEMENT, 118, 56, parent=mgmt)
    d.icon("sso", "IAM Identity Center\n(统一 SSO 临时凭证)", "single_sign_on", C_SECURITY, 118, 204, parent=mgmt)
    d.icon("cfn", "CloudFormation\nStackSets (IaC 编排)", "cloudformation", C_MANAGEMENT, 118, 356, parent=mgmt)

    # Wide vertical routing corridor between x=483 and x=585
    prod = d.group("prod", "Workload Accounts (Dev / Staging / Prod)", "account", 435, 46, 515, 232, parent=cloud)
    d.icon("role", "IAM Role\n(最小权限)", "role", C_SECURITY, 48, 86, parent=prod)
    d.icon("ec2", "业务资源 (VPC/EC2/ECS)", "ec2", C_COMPUTE, 224, 86, parent=prod, label_pos="top")
    d.icon("cw", "CloudWatch\n指标与日志", "cloudwatch", C_MANAGEMENT, 398, 86, parent=prod)

    sec = d.group("sec", "Log Archive & Security Account (独立审计账号)", "account", 435, 306, 515, 230, parent=cloud)
    d.icon("ct", "AWS CloudTrail\n(全账号 API 审计)", "cloudtrail", C_MANAGEMENT, 60, 76, parent=sec)
    d.icon("kms", "AWS KMS\n(审计日志加密)", "key_management_service", C_SECURITY, 228, 76, parent=sec)
    d.icon("s3", "Amazon S3\n(Object Lock 归档)", "s3", C_STORAGE, 396, 76, parent=sec)

    d.edge("e1", "eng", "sso", "SSO 登录", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "cli", "cfn", "部署模板", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "org", "prod", "SCP 策略限制", (1.0, 0.5), (0.0, 0.25), dashed=True, color=C_SECURITY)
    d.edge("e4", "sso", "role", "STS AssumeRole", (1.0, 0.5), (0.0, 0.5), waypoints=[(515, 298), (515, 180)])
    # Route CloudFormation StackSets up the clean middle corridor into Workload Account (never crossing Security Account!)
    d.edge("e5", "cfn", "prod", "跨账号编排", (1.0, 0.5), (0.0, 0.78), waypoints=[(548, 450), (548, 247)])
    d.edge("e6", "role", "ec2", "鉴权调用", (1.0, 0.5), (0.0, 0.5))
    d.edge("e7", "ec2", "cw", "上报指标", (1.0, 0.5), (0.0, 0.5))
    d.edge("e8", "ec2", "ct", "API 事件流", (0.5, 1.0), (0.5, 0.0), waypoints=[(837, 304), (673, 304)])
    d.edge("e9", "ct", "kms", "加密", (1.0, 0.5), (0.0, 0.5))
    d.edge("e10", "kms", "s3", "落盘不可篡改", (1.0, 0.5), (0.0, 0.5))
    d.save("02-multi-account-iac.drawio")


def build_03_security_defense() -> None:
    d = AwsDiagram("03-security-defense", 1160, 620)
    d.icon("users", "HTTPS 客户端", "users", C_DARK, 24, 250)
    cloud = d.group("cloud", "AWS Cloud (纵深安全防护体系)", "cloud", 125, 20, 1010, 570)

    d.icon("waf", "AWS WAF v2 +\nAWS Shield", "waf", C_SECURITY, 46, 118, parent=cloud)
    d.icon("acm", "AWS ACM\n(TLS 证书托管)", "certificate_manager", C_SECURITY, 46, 372, parent=cloud)
    d.icon("cf", "Amazon\nCloudFront", "cloudfront", C_NETWORK, 196, 232, parent=cloud, label_pos="bottom_right")

    vpc = d.group("vpc", "VPC (私有边界与最小权限)", "vpc", 336, 48, 646, 490, parent=cloud)
    pub = d.group("pub", "Public subnet", "public", 24, 52, 165, 410, parent=vpc)
    d.icon("alb", "ALB\n(HTTPS 卸载)", "application_load_balancer", C_NETWORK, 52, 162, parent=pub)

    priv = d.group("priv", "Private subnet (无公网暴露)", "private", 220, 52, 400, 410, parent=vpc)
    d.icon("ecs", "业务计算 (EC2 / ECS)", "ec2", C_COMPUTE, 48, 162, parent=priv, label_pos="top")
    d.icon("iam", "IAM Role\n(STS 临时凭证)", "identity_and_access_management", C_SECURITY, 48, 306, parent=priv)
    d.icon("kms", "AWS KMS (CMK 信封加密)", "key_management_service", C_SECURITY, 250, 74, parent=priv, label_pos="top")
    d.icon("rds", "RDS / Aurora\n(静态加密)", "rds", C_DATABASE, 250, 192, parent=priv)
    d.icon("s3", "Amazon S3\n(SSE-KMS)", "s3", C_STORAGE, 250, 316, parent=priv)

    d.edge("e1", "users", "cf", "TLS 1.3", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "waf", "cf", "Web ACL 规则", (1.0, 0.5), (0.5, 0.0), dashed=True, color=C_SECURITY)
    d.edge("e3", "acm", "cf", "绑定证书", (1.0, 0.5), (0.5, 1.0), dashed=True, color=C_SECURITY)
    d.edge("e4", "cf", "alb", "受控回源", (1.0, 0.5), (0.0, 0.5))
    d.edge("e5", "alb", "ecs", "Security Group\n最小放行", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "iam", "ecs", "临时凭证注入", (0.5, 0.0), (0.5, 1.0), dashed=True, color=C_SECURITY)
    d.edge("e7", "ecs", "rds", "加密连接", (1.0, 0.5), (0.0, 0.5))
    d.edge("e8", "ecs", "s3", "VPC Endpoint", (1.0, 0.8), (0.0, 0.5))
    d.edge("e9", "kms", "rds", "数据密钥", (0.5, 1.0), (0.5, 0.0), dashed=True, color=C_SECURITY)
    d.edge("e10", "kms", "s3", "数据密钥", (1.0, 0.5), (1.0, 0.5), waypoints=[(1050, 222), (1050, 464)], dashed=True, color=C_SECURITY)
    d.save("03-security-defense.drawio")


def build_04_vpc_privatelink() -> None:
    d = AwsDiagram("04-vpc-privatelink", 1180, 680)
    d.icon("inet", "Internet", "internet_alt2", C_DARK, 24, 290)
    cloud = d.group("cloud", "AWS Cloud", "cloud", 125, 20, 1030, 635)
    reg = d.group("reg", "Region", "region", 24, 38, 982, 575, parent=cloud)
    vpc = d.group("vpc", "VPC (10.0.0.0/16 · NACL + Route Tables)", "vpc", 24, 42, 720, 505, parent=reg)

    d.icon("igw", "Internet\nGateway", "internet_gateway", C_NETWORK, 34, 224, parent=vpc, label_pos="right")

    aza = d.group("aza", "Availability Zone A", "az", 145, 36, 550, 210, parent=vpc)
    pub_a = d.group("pubA", "Public subnet (10.0.1.0/24)", "public", 16, 30, 195, 162, parent=aza)
    d.icon("natA", "NAT Gateway", "nat_gateway", C_NETWORK, 24, 52, parent=pub_a)
    d.icon("eipA", "Elastic IP\n($0.005/hr)", "elastic_ip_address", C_NETWORK, 118, 52, parent=pub_a)
    priv_a = d.group("privA", "Private subnet (10.0.11.0/24)", "private", 235, 30, 295, 162, parent=aza)
    d.icon("ec2a", "EC2 / ECS\n(Security Group)", "ec2", C_COMPUTE, 36, 52, parent=priv_a)
    d.icon("enip", "PrivateLink\nInterface ENI", "endpoint", C_NETWORK, 194, 52, parent=priv_a)

    azb = d.group("azb", "Availability Zone B", "az", 145, 270, 550, 210, parent=vpc)
    pub_b = d.group("pubB", "Public subnet (10.0.2.0/24)", "public", 16, 30, 195, 162, parent=azb)
    d.icon("natB", "NAT Gateway", "nat_gateway", C_NETWORK, 24, 52, parent=pub_b)
    d.icon("eipB", "Elastic IP", "elastic_ip_address", C_NETWORK, 118, 52, parent=pub_b)
    priv_b = d.group("privB", "Private subnet (10.0.12.0/24)", "private", 235, 30, 295, 162, parent=azb)
    d.icon("ec2b", "EC2 / ECS\n(Security Group)", "ec2", C_COMPUTE, 36, 52, parent=priv_b)
    d.icon("gwep", "S3 / DynamoDB\nGateway Endpoint", "endpoints", C_NETWORK, 194, 52, parent=priv_b)

    d.icon("kms", "KMS / SQS /\nECR (私网直连)", "privatelink", C_NETWORK, 810, 188, parent=reg)
    d.icon("s3", "Amazon S3 /\nDynamoDB (零 NAT 费)", "s3", C_STORAGE, 810, 422, parent=reg)

    d.edge("e1", "inet", "igw", "公网出入口", (1.0, 0.5), (0.0, 0.5), bidirectional=True)
    d.edge("e2", "igw", "natA", "0.0.0.0/0", (0.5, 0.0), (0.0, 0.5), waypoints=[(235, 224)])
    d.edge("e3", "igw", "natB", "0.0.0.0/0", (0.5, 1.0), (0.0, 0.5), waypoints=[(235, 458)])
    d.edge("e4", "ec2a", "natA", "公网出站", (0.0, 0.5), (1.0, 0.5), waypoints=[(530, 224), (490, 224)])
    d.edge("e5", "ec2b", "natB", "公网出站", (0.0, 0.5), (1.0, 0.5), waypoints=[(530, 458), (490, 458)])
    d.edge("e6", "ec2a", "enip", "私网 DNS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e7", "enip", "kms", "AWS 骨干网", (1.0, 0.5), (0.0, 0.5))
    d.edge("e8", "ec2b", "gwep", "路由表前缀", (1.0, 0.5), (0.0, 0.5))
    d.edge("e9", "gwep", "s3", "免费私网通道", (1.0, 0.5), (0.0, 0.5))
    d.save("04-vpc-privatelink.drawio")


def build_04_edge_cdn_elb() -> None:
    d = AwsDiagram("04-edge-cdn-elb", 1180, 675)
    d.icon("users", "全球用户", "users", C_DARK, 24, 260)
    cloud = d.group("cloud", "AWS Cloud (全球边缘分发与四/七层负载均衡)", "cloud", 125, 20, 1030, 625)

    d.icon("r53", "Amazon Route 53\n(延迟/健康检查路由)", "route_53", C_NETWORK, 62, 80, parent=cloud)
    d.icon("cf", "Amazon\nCloudFront", "cloudfront", C_NETWORK, 102, 232, parent=cloud, label_pos="top")
    d.icon("acm", "AWS ACM\n(us-east-1 证书)", "certificate_manager", C_SECURITY, 102, 386, parent=cloud, label_pos="bottom")

    d.icon("s3", "Amazon S3\n(静态资源 · OAC)", "s3", C_STORAGE, 310, 80, parent=cloud)

    vpc = d.group("vpc", "VPC (多可用区负载均衡入口)", "vpc", 285, 196, 718, 370, parent=cloud)
    d.icon("alb", "ALB (L7 HTTP/gRPC)", "application_load_balancer", C_NETWORK, 54, 86, parent=vpc, label_pos="bottom")
    d.icon("nlb", "NLB (L4 TCP/UDP)\n固定静态 IP", "network_load_balancer", C_NETWORK, 54, 236, parent=vpc, label_pos="top")

    tg1 = d.group("tg1", "Target Group A (Web / API)", "private", 240, 44, 448, 135, parent=vpc)
    d.icon("web1", "Web 服务 (AZ-A)", "ec2", C_COMPUTE, 52, 42, parent=tg1)
    d.icon("web2", "Web 服务 (AZ-B)", "ec2", C_COMPUTE, 280, 42, parent=tg1)

    tg2 = d.group("tg2", "Target Group B (实时长连接 / MQTT)", "private", 240, 204, 448, 138, parent=vpc)
    d.icon("tcp1", "长连接节点 (AZ-A)", "ecs", C_COMPUTE, 52, 46, parent=tg2)
    d.icon("tcp2", "长连接节点 (AZ-B)", "ecs", C_COMPUTE, 280, 46, parent=tg2, label_pos="top")

    d.edge("e1", "users", "r53", "DNS 解析", (0.5, 0.0), (0.0, 0.5), waypoints=[(52, 128)])
    d.edge("e2", "users", "cf", "HTTPS", (1.0, 0.5), (0.0, 0.5), waypoints=[(140, 288), (140, 280)])
    d.edge("e3", "acm", "cf", "TLS 证书", (0.5, 0.0), (0.5, 1.0), dashed=True, color=C_SECURITY)
    d.edge("e4", "cf", "s3", "/static/* OAC", (1.0, 0.25), (0.0, 0.5))
    d.edge("e5", "cf", "alb", "/api/* 动态回源", (1.0, 0.65), (0.0, 0.5))
    # Route TCP/TLS direct completely BELOW AWS ACM (y=588) and up to NLB left side!
    d.edge("e6", "users", "nlb", "TCP / TLS 直连", (0.5, 1.0), (0.0, 0.5), waypoints=[(52, 608), (370, 608), (370, 480)])
    d.edge("e7", "alb", "web1", "HTTP/2", (1.0, 0.5), (0.0, 0.5))
    d.edge("e8", "alb", "web2", "跨 AZ 均衡", (0.5, 0.0), (0.5, 0.0), waypoints=[(492, 246), (958, 246)], dashed=True)
    d.edge("e9", "nlb", "tcp1", "源 IP 透传", (1.0, 0.5), (0.0, 0.5))
    d.edge("e10", "nlb", "tcp2", "跨 AZ 均衡", (0.5, 1.0), (0.5, 1.0), waypoints=[(492, 560), (958, 560)], dashed=True)
    d.save("04-edge-cdn-elb.drawio")


def build_04_hybrid_direct_connect() -> None:
    d = AwsDiagram("04-hybrid-direct-connect", 1195, 570)
    dc = d.group("dc", "Corporate Data Center (本地 IDC)", "datacenter", 24, 90, 225, 385)
    d.icon("router", "Customer Router\n(BGP 动态路由)", "client", C_DARK, 84, 114, parent=dc, label_pos="top")
    d.icon("onprem", "核心业务系统 /\n本地数据库", "rds", C_DARK, 84, 260, parent=dc)

    dx_loc = d.group("dxloc", "Direct Connect Location (物理接入点)", "zone", 295, 90, 245, 385)
    d.icon("dx", "AWS Direct Connect\n(1G / 10G / 100G 专线)", "direct_connect", C_NETWORK, 94, 110, parent=dx_loc)
    d.icon("vpn", "Site-to-Site VPN\n(公网加密备线)", "vpc", C_SECURITY, 94, 260, parent=dx_loc)

    cloud = d.group("cloud", "AWS Cloud", "cloud", 580, 20, 590, 520)
    d.icon("dxgw", "Direct Connect\nGateway", "transit_gateway", C_NETWORK, 40, 120, parent=cloud)
    d.icon("tgw", "AWS Transit\nGateway", "transit_gateway", C_NETWORK, 178, 224, parent=cloud, label_pos="left")

    vpc1 = d.group("vpc1", "VPC A (生产集群)", "vpc", 322, 44, 240, 198, parent=cloud)
    d.icon("app1", "ECS / EC2", "ec2", C_COMPUTE, 40, 64, parent=vpc1)
    d.icon("r53r", "Route 53\nResolver", "route_53_resolver", C_NETWORK, 146, 64, parent=vpc1)

    vpc2 = d.group("vpc2", "VPC B (数据平台)", "vpc", 322, 280, 240, 198, parent=cloud)
    d.icon("app2", "Redshift / RDS", "rds", C_DATABASE, 40, 64, parent=vpc2)
    d.icon("pl", "PrivateLink\nEndpoint", "privatelink", C_NETWORK, 146, 64, parent=vpc2)

    d.edge("e1", "onprem", "router", "内网", (0.5, 0.0), (0.5, 1.0), bidirectional=True)
    d.edge("e2", "router", "dx", "光纤直连 (主)", (1.0, 0.5), (0.0, 0.5), bidirectional=True)
    d.edge("e3", "router", "vpn", "IPsec (备)", (1.0, 0.8), (0.0, 0.5), dashed=True, color=C_SECURITY, bidirectional=True)
    d.edge("e4", "dx", "dxgw", "Transit VIF", (1.0, 0.5), (0.0, 0.5), bidirectional=True)
    d.edge("e5", "dxgw", "tgw", "骨干网聚合", (1.0, 0.5), (0.5, 0.0), bidirectional=True)
    d.edge("e6", "vpn", "tgw", "故障自动切换", (1.0, 0.5), (0.5, 1.0), dashed=True, color=C_SECURITY)
    d.edge("e7", "tgw", "vpc1", "私网路由", (1.0, 0.3), (0.0, 0.5), bidirectional=True)
    d.edge("e8", "tgw", "vpc2", "私网路由", (1.0, 0.7), (0.0, 0.5), bidirectional=True)
    d.save("04-hybrid-direct-connect.drawio")


def build_05_storage_lifecycle() -> None:
    d = AwsDiagram("05-storage-lifecycle", 1160, 645)
    d.icon("users", "终端用户 / 客户端", "users", C_DARK, 24, 154)
    cloud = d.group("cloud", "AWS Cloud (对象、归档、块与文件全栈存储)", "cloud", 125, 20, 1010, 600)

    obj = d.group("obj", "对象存储与生命周期自动沉降 (11 个 9 持久性)", "zone", 30, 44, 950, 245, parent=cloud)
    d.icon("cf", "CloudFront\n(OAC 私有访问)", "cloudfront", C_NETWORK, 34, 92, parent=obj)
    d.icon("s3s", "S3 Standard\n(热数据 0–30 天)", "s3", C_STORAGE, 210, 92, parent=obj, label_pos="top")
    d.icon("s3it", "S3 Intelligent-\nTiering / IA", "s3", C_STORAGE, 390, 92, parent=obj)
    d.icon("glac", "S3 Glacier\nFlexible Retrieval", "glacier", C_STORAGE, 580, 92, parent=obj)
    d.icon("deep", "S3 Glacier\nDeep Archive", "glacier_deep_archive", C_STORAGE, 770, 92, parent=obj)
    d.icon("kms", "AWS KMS\n(SSE-KMS)", "key_management_service", C_SECURITY, 880, 14, parent=obj, size=40, label_pos="left")

    vpc = d.group("vpc", "VPC (计算层挂载块存储 EBS 与跨 AZ 共享文件存储 EFS)", "vpc", 30, 318, 950, 255, parent=cloud)
    aza = d.group("aza", "Availability Zone A", "az", 24, 38, 360, 185, parent=vpc)
    d.icon("ec2a", "EC2 实例 A", "ec2", C_COMPUTE, 40, 64, parent=aza, label_pos="top")
    d.icon("ebsa", "EBS gp3 卷\n(单 AZ 块存储)", "elastic_block_store_volume_gp3", C_STORAGE, 210, 64, parent=aza)

    azb = d.group("azb", "Availability Zone B", "az", 408, 38, 220, 185, parent=vpc)
    d.icon("ec2b", "EC2 / ECS 任务 B", "ec2", C_COMPUTE, 80, 64, parent=azb)

    d.icon("efs", "Amazon EFS\n(跨 AZ NFSv4 共享)", "elastic_file_system_standard", C_STORAGE, 740, 102, parent=vpc, label_pos="top")

    d.edge("e1", "users", "cf", "HTTPS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "cf", "s3s", "OAC 签名", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "s3s", "s3it", "30 天后沉降", (1.0, 0.5), (0.0, 0.5))
    d.edge("e4", "s3it", "glac", "90 天后归档", (1.0, 0.5), (0.0, 0.5))
    d.edge("e5", "glac", "deep", "365 天冷归档", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "ec2a", "ebsa", "高 IOPS 本地盘", (1.0, 0.5), (0.0, 0.5), bidirectional=True)
    d.edge("e7", "ebsa", "s3s", "增量 Snapshot", (0.5, 0.0), (0.5, 1.0), dashed=True, color=C_STORAGE)
    d.edge("e8", "ec2a", "efs", "Mount Target (NFS)", (0.5, 1.0), (0.5, 1.0), waypoints=[(247, 578), (923, 578)])
    d.edge("e9", "ec2b", "efs", "并发共享读写", (1.0, 0.5), (0.0, 0.5), bidirectional=True)
    d.save("05-storage-lifecycle.drawio")


def build_06_compute_asg_ami() -> None:
    d = AwsDiagram("06-compute-asg-ami", 1160, 660)
    d.icon("users", "客户端流量", "users", C_DARK, 24, 340)
    cloud = d.group("cloud", "AWS Cloud (黄金镜像流水线与跨可用区弹性伸缩)", "cloud", 125, 20, 1010, 615)

    pipe = d.group("pipe", "Golden AMI 构建流水线 (不可变基础设施)", "zone", 30, 44, 950, 150, parent=cloud)
    d.icon("git", "代码 / Ansible /\n构建脚本", "git_repository", C_DARK, 44, 48, parent=pipe, size=48)
    d.icon("ib", "EC2 Image Builder", "ec2_image_builder", C_COMPUTE, 256, 48, parent=pipe, size=48)
    d.icon("ami", "Golden AMI\n(预装依赖与补丁)", "ami", C_COMPUTE, 486, 48, parent=pipe, size=48)
    d.icon("lt", "Launch Template (IMDSv2)", "ec2", C_COMPUTE, 740, 56, parent=pipe, size=48, label_pos="top")

    vpc = d.group("vpc", "VPC (跨双可用区弹性计算)", "vpc", 30, 220, 950, 368, parent=cloud)
    d.icon("alb", "Application\nLoad Balancer", "application_load_balancer", C_NETWORK, 46, 150, parent=vpc, label_pos="top")

    asg = d.group("asg", "EC2 Auto Scaling Group (Target Tracking + Warm Pool)", "asg", 196, 44, 530, 296, parent=vpc)
    aza = d.group("aza", "Availability Zone A", "az", 20, 56, 232, 214, parent=asg)
    d.icon("ec2a", "EC2 (Graviton)\nOn-Demand / Spot", "ec2", C_COMPUTE, 36, 68, parent=aza)
    d.icon("ebsa", "EBS gp3", "elastic_block_store_volume_gp3", C_STORAGE, 146, 68, parent=aza)

    azb = d.group("azb", "Availability Zone B", "az", 276, 56, 232, 214, parent=asg)
    d.icon("ec2b", "EC2 (Graviton)\nOn-Demand / Spot", "ec2", C_COMPUTE, 36, 76, parent=azb, label_pos="top")
    d.icon("ebsb", "EBS gp3", "elastic_block_store_volume_gp3", C_STORAGE, 146, 76, parent=azb)

    d.icon("cw", "CloudWatch\nCPU / 请求数告警", "cloudwatch", C_MANAGEMENT, 810, 150, parent=vpc)

    d.edge("e1", "git", "ib", "触发构建", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "ib", "ami", "安全加固打包", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "ami", "lt", "更新模板版本", (1.0, 0.5), (0.0, 0.5))
    d.edge("e4", "lt", "asg", "Instance Refresh", (0.5, 1.0), (0.75, 0.0), dashed=True, color=C_COMPUTE)
    d.edge("e5", "users", "alb", "HTTPS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "alb", "ec2a", "健康检查与分发", (1.0, 0.5), (0.0, 0.5))
    d.edge("e7", "alb", "ec2b", "跨 AZ 分发", (0.5, 1.0), (0.5, 1.0), waypoints=[(229, 564), (691, 564)], dashed=True)
    d.edge("e8", "ec2a", "ebsa", "挂载", (1.0, 0.5), (0.0, 0.5))
    d.edge("e9", "ec2b", "ebsb", "挂载", (1.0, 0.5), (0.0, 0.5))
    d.edge("e10", "asg", "cw", "指标上报", (1.0, 0.35), (0.0, 0.35))
    d.edge("e11", "cw", "asg", "触发扩缩容", (0.0, 0.65), (1.0, 0.65), dashed=True, color=C_MANAGEMENT)
    d.save("06-compute-asg-ami.drawio")


def build_06_batch_compute() -> None:
    d = AwsDiagram("06-batch-compute", 1120, 520)
    cloud = d.group("cloud", "AWS Cloud (大规模离线批处理计算管线)", "cloud", 24, 20, 1070, 475)

    d.icon("s3in", "Amazon S3\n(待处理原始数据)", "s3", C_STORAGE, 44, 196, parent=cloud)
    d.icon("eb", "EventBridge /\nLambda 触发器", "eventbridge", C_INTEGRATION, 210, 196, parent=cloud)
    d.icon("jq", "AWS Batch\nJob Queue (优先级)", "batch", C_COMPUTE, 385, 196, parent=cloud)

    ce = d.group("ce", "Managed Compute Environment (自动弹性扩缩至 0)", "private", 535, 64, 300, 360, parent=cloud)
    d.icon("spot", "EC2 Spot 实例池\n(成本降低 70%–90%)", "ec2", C_COMPUTE, 120, 62, parent=ce)
    d.icon("fg", "AWS Fargate Spot\n(无服务器短作业)", "fargate", C_COMPUTE, 120, 216, parent=ce)

    d.icon("ecr", "Amazon ECR\n(作业容器镜像)", "ecr", C_COMPUTE, 385, 360, parent=cloud)
    d.icon("s3out", "Amazon S3\n(计算结果输出)", "s3", C_STORAGE, 920, 120, parent=cloud)
    d.icon("ddb", "DynamoDB\n(任务状态与元数据)", "dynamodb", C_DATABASE, 920, 290, parent=cloud)

    d.edge("e1", "s3in", "eb", "对象创建事件", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "eb", "jq", "SubmitJob", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "jq", "spot", "大规模 Array Job", (1.0, 0.35), (0.0, 0.5))
    d.edge("e4", "jq", "fg", "轻量容器作业", (1.0, 0.65), (0.0, 0.5))
    d.edge("e5", "ecr", "ce", "拉取镜像", (1.0, 0.5), (0.0, 0.8), dashed=True)
    d.edge("e6", "spot", "s3out", "写入产物", (1.0, 0.5), (0.0, 0.5))
    d.edge("e7", "fg", "ddb", "更新作业状态", (1.0, 0.5), (0.0, 0.5))
    d.save("06-batch-compute.drawio")


def build_07_rds_aurora_cache() -> None:
    d = AwsDiagram("07-rds-aurora-cache", 1160, 640)
    cloud = d.group("cloud", "AWS Cloud (高性能数据库、连接池与内存缓存联动)", "cloud", 24, 20, 1110, 595)
    vpc = d.group("vpc", "VPC (私有子网数据层)", "vpc", 28, 44, 880, 525, parent=cloud)

    app = d.group("app", "App Subnets (无状态应用层)", "private", 24, 48, 175, 445, parent=vpc)
    d.icon("ecs1", "ECS / Lambda\n应用实例", "ecs", C_COMPUTE, 58, 95, parent=app)
    d.icon("ecs2", "ECS / Lambda\n应用实例", "lambda", C_COMPUTE, 58, 280, parent=app)

    cache = d.group("cache", "ElastiCache (Valkey / Redis Replication Group)", "private", 245, 48, 605, 185, parent=vpc)
    d.icon("cp", "Primary 节点\n(AZ-A · 写/强一致)", "elasticache_for_valkey", C_DATABASE, 90, 56, parent=cache)
    d.icon("cr", "Replica 节点\n(AZ-B · 高并发只读)", "elasticache_for_valkey", C_DATABASE, 390, 56, parent=cache)

    db = d.group("db", "Amazon Aurora Cluster (存储计算分离 · 6 副本跨 3 AZ 共享存储)", "private", 245, 262, 605, 230, parent=vpc)
    d.icon("proxy", "RDS Proxy\n(连接池复用)", "rds_proxy", C_DATABASE, 46, 98, parent=db, label_pos="top")
    d.icon("writer", "Aurora Writer\n(AZ-A)", "aurora_instance", C_DATABASE, 250, 98, parent=db, label_pos="top")
    d.icon("reader", "Aurora Reader\n(AZ-B · 自动扩展)", "aurora_instance", C_DATABASE, 456, 98, parent=db, label_pos="top")

    d.icon("s3", "Amazon S3\n(快照 / Parquet 导出)", "s3", C_STORAGE, 965, 260, parent=cloud)
    d.icon("rs", "Amazon Redshift\n(Zero-ETL 分析)", "redshift", C_ANALYTICS, 965, 440, parent=cloud)

    d.edge("e1", "ecs1", "cp", "Cache-Aside 读写", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "cp", "cr", "异步复制", (1.0, 0.5), (0.0, 0.5), dashed=True)
    d.edge("e3", "ecs2", "proxy", "高并发短连接", (1.0, 0.5), (0.0, 0.5))
    d.edge("e4", "proxy", "writer", "写端点", (1.0, 0.5), (0.0, 0.5))
    d.edge("e5", "proxy", "reader", "读端点", (0.5, 1.0), (0.5, 1.0), waypoints=[(371, 514), (781, 514)], dashed=True)
    d.edge("e6", "writer", "reader", "共享存储卷", (1.0, 0.5), (0.0, 0.5), dashed=True)
    d.edge("e7", "reader", "s3", "快照/导出", (1.0, 0.3), (0.0, 0.5))
    d.edge("e8", "writer", "rs", "Zero-ETL", (0.5, 1.0), (0.0, 0.5), waypoints=[(575, 550), (945, 550), (945, 488)], dashed=True)
    d.save("07-rds-aurora-cache.drawio")


def build_07_dynamodb_cdc() -> None:
    d = AwsDiagram("07-dynamodb-cdc", 1180, 540)
    d.icon("client", "Web / 移动客户端", "mobile_client", C_DARK, 24, 220)
    cloud = d.group("cloud", "AWS Cloud (DynamoDB 毫秒级读写与 Streams CDC 流水线)", "cloud", 125, 20, 1030, 490)

    d.icon("apigw", "API Gateway\n(HTTP API)", "api_gateway", C_INTEGRATION, 42, 200, parent=cloud)
    d.icon("l1", "AWS Lambda\n(单表模型读写)", "lambda", C_COMPUTE, 198, 200, parent=cloud)
    d.icon("dax", "DynamoDB DAX\n(微秒级读缓存)", "dynamodb_dax", C_DATABASE, 360, 106, parent=cloud, label_pos="top")
    d.icon("ddb", "DynamoDB\n(On-Demand / Global)", "dynamodb", C_DATABASE, 360, 270, parent=cloud, label_pos="bottom_left")
    d.icon("stream", "DynamoDB\nStreams (CDC)", "dynamodb_stream", C_DATABASE, 545, 270, parent=cloud)
    d.icon("l2", "Lambda 消费者\n(异步投影/索引)", "lambda", C_COMPUTE, 710, 270, parent=cloud)
    d.icon("s3", "Amazon S3\n(PITR 导出数据湖)", "s3", C_STORAGE, 875, 106, parent=cloud)
    d.icon("fh", "Data Firehose /\nOpenSearch 检索", "kinesis_data_firehose", C_ANALYTICS, 875, 270, parent=cloud)

    d.edge("e1", "client", "apigw", "HTTPS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "apigw", "l1", "代理调用", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "l1", "dax", "热点读", (1.0, 0.3), (0.0, 0.5))
    d.edge("e4", "dax", "ddb", "穿透回源", (0.5, 1.0), (0.5, 0.0), dashed=True)
    d.edge("e5", "l1", "ddb", "直写 / 事务", (1.0, 0.7), (0.0, 0.5))
    d.edge("e6", "ddb", "stream", "变更事件", (1.0, 0.5), (0.0, 0.5))
    d.edge("e7", "stream", "l2", "Event Source", (1.0, 0.5), (0.0, 0.5))
    d.edge("e8", "l2", "fh", "近实时索引", (1.0, 0.5), (0.0, 0.5))
    # Route PITR export along bottom + outer right perimeter (x=1120) so it NEVER crosses any arrow!
    d.edge("e9", "ddb", "s3", "定时全量/增量导出", (0.5, 1.0), (1.0, 0.5), waypoints=[(513, 455), (1120, 455), (1120, 154)], dashed=True)
    d.save("07-dynamodb-cdc.drawio")


def build_08_containers_fargate() -> None:
    d = AwsDiagram("08-containers-fargate", 1180, 650)
    d.icon("users", "客户端请求", "users", C_DARK, 24, 280)
    cloud = d.group("cloud", "AWS Cloud (ECS / EKS 容器编排与 Fargate 无服务器算力)", "cloud", 125, 20, 1030, 605)
    vpc = d.group("vpc", "VPC (awsvpc 独立 ENI 网络模式)", "vpc", 28, 44, 775, 535, parent=cloud)

    d.icon("alb", "Application\nLoad Balancer", "application_load_balancer", C_NETWORK, 34, 224, parent=vpc)

    aza = d.group("aza", "Availability Zone A · Private subnet", "private", 170, 44, 405, 205, parent=vpc)
    d.icon("ecs", "ECS Service /\nEKS Deployment", "ecs_service", C_COMPUTE, 46, 62, parent=aza)
    d.icon("fgA", "AWS Fargate\nTasks / Pods", "fargate", C_COMPUTE, 244, 62, parent=aza)

    azb = d.group("azb", "Availability Zone B · Private subnet", "private", 170, 286, 405, 205, parent=vpc)
    d.icon("eks", "EKS / Karpenter\n弹性工作负载", "eks", C_COMPUTE, 46, 62, parent=azb)
    d.icon("fgB", "AWS Fargate\nTasks / Pods", "fargate", C_COMPUTE, 244, 62, parent=azb, label_pos="top")

    d.icon("efs", "Amazon EFS\n(共享持久卷)", "elastic_file_system_standard", C_STORAGE, 650, 236, parent=vpc, label_pos="right")

    d.icon("ecr", "Amazon ECR\n(私有容器镜像库)", "ecr", C_COMPUTE, 875, 92, parent=cloud)
    d.icon("iam", "IAM Task Role /\nEKS Pod Identity", "identity_and_access_management", C_SECURITY, 875, 250, parent=cloud)
    d.icon("cw", "CloudWatch\nContainer Insights", "cloudwatch", C_MANAGEMENT, 875, 430, parent=cloud)

    d.edge("e1", "users", "alb", "HTTPS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "alb", "ecs", "IP Target", (1.0, 0.35), (0.0, 0.5))
    d.edge("e3", "alb", "eks", "IP Target", (1.0, 0.65), (0.0, 0.5))
    d.edge("e4", "ecs", "fgA", "托管运行", (1.0, 0.5), (0.0, 0.5))
    d.edge("e5", "eks", "fgB", "托管运行", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "fgA", "efs", "Access Point", (1.0, 0.78), (0.0, 0.25), waypoints=[(740, 214), (740, 314)])
    d.edge("e7", "fgB", "efs", "Access Point", (1.0, 0.5), (0.0, 0.75), waypoints=[(740, 440), (740, 342)])
    d.edge("e8", "ecr", "fgA", "拉取镜像", (0.0, 0.5), (0.5, 0.0), waypoints=[(595, 140)], dashed=True)
    # Route IAM Role cleanly ABOVE Access Point & EFS with zero line crossings
    d.edge("e9", "iam", "fgA", "最小权限", (0.0, 0.3), (1.0, 0.3), waypoints=[(935, 287), (935, 187)], dashed=True, color=C_SECURITY)
    d.edge("e10", "fgB", "cw", "awslogs / 指标", (0.5, 1.0), (0.0, 0.5), waypoints=[(595, 576), (945, 576), (945, 478)])
    d.save("08-containers-fargate.drawio")


def build_08_serverless_workflow() -> None:
    d = AwsDiagram("08-serverless-workflow", 1140, 560)
    d.icon("client", "Web / API 调用方", "client", C_DARK, 24, 252)
    cloud = d.group("cloud", "AWS Cloud (无服务器 API 与 Step Functions 分布式 Saga 编排)", "cloud", 125, 20, 990, 515)

    d.icon("apigw", "API Gateway\n(REST / HTTP API)", "api_gateway", C_INTEGRATION, 40, 232, parent=cloud)
    d.icon("auth", "Lambda / JWT Authorizer", "identity_and_access_management", C_SECURITY, 40, 90, parent=cloud, label_pos="top")
    d.icon("sfn", "AWS Step Functions\n(Standard / Express 状态机)", "step_functions", C_INTEGRATION, 225, 232, parent=cloud)

    wf = d.group("wf", "多步骤任务执行与失败补偿 (Saga Pattern)", "zone", 405, 52, 340, 425, parent=cloud)
    d.icon("l1", "Lambda: 扣减库存", "lambda", C_COMPUTE, 46, 56, parent=wf)
    d.icon("l2", "Lambda: 支付结算", "lambda", C_COMPUTE, 46, 180, parent=wf)
    d.icon("l3", "Lambda: 失败回滚补偿", "lambda", C_COMPUTE, 46, 304, parent=wf)
    d.icon("sqs", "SQS 履约队列", "sqs", C_INTEGRATION, 218, 180, parent=wf)

    d.icon("ddb", "DynamoDB\n(订单与幂等状态)", "dynamodb", C_DATABASE, 830, 108, parent=cloud)
    d.icon("s3", "Amazon S3\n(发票/凭证存储)", "s3", C_STORAGE, 830, 232, parent=cloud)
    d.icon("sns", "Amazon SNS\n(结果通知)", "sns", C_INTEGRATION, 830, 356, parent=cloud)

    d.edge("e1", "client", "apigw", "HTTPS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "auth", "apigw", "鉴权", (0.5, 1.0), (0.5, 0.0), dashed=True, color=C_SECURITY)
    d.edge("e3", "apigw", "sfn", "StartExecution", (1.0, 0.5), (0.0, 0.5))
    d.edge("e4", "sfn", "l1", "Step 1", (1.0, 0.25), (0.0, 0.5))
    d.edge("e5", "sfn", "l2", "Step 2", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "sfn", "l3", "Catch/Compensate", (1.0, 0.75), (0.0, 0.5), dashed=True, color=C_SECURITY)
    d.edge("e7", "l1", "ddb", "条件写入", (1.0, 0.5), (0.0, 0.5))
    d.edge("e8", "l2", "sqs", "投递履约", (1.0, 0.5), (0.0, 0.5))
    d.edge("e9", "sqs", "s3", "生成归档", (1.0, 0.5), (0.0, 0.5))
    d.edge("e10", "l3", "sns", "异常告警", (1.0, 0.5), (0.0, 0.5))
    d.save("08-serverless-workflow.drawio")


def build_09_messaging_fanout() -> None:
    d = AwsDiagram("09-messaging-fanout", 1140, 580)
    cloud = d.group("cloud", "AWS Cloud (SNS + SQS 扇出解耦、死信队列与 SES 邮件投递)", "cloud", 24, 20, 1090, 535)

    d.icon("order", "订单核心服务\n(ECS / Lambda)", "ecs", C_COMPUTE, 44, 226, parent=cloud)
    d.icon("sns", "Amazon SNS Topic\n(含 Subscription Filter)", "sns", C_INTEGRATION, 225, 226, parent=cloud)

    d.icon("q1", "SQS: 邮件通知队列", "sqs", C_INTEGRATION, 445, 72, parent=cloud)
    d.icon("q2", "SQS: 仓储履约队列\n(FIFO 严格保序)", "sqs", C_INTEGRATION, 445, 226, parent=cloud)
    d.icon("q3", "SQS: 财务对账队列", "sqs", C_INTEGRATION, 445, 380, parent=cloud)
    d.icon("dlq", "SQS Dead-Letter\nQueue (DLQ)", "sqs", C_SECURITY, 645, 380, parent=cloud)

    d.icon("w1", "Lambda: 邮件渲染", "lambda", C_COMPUTE, 645, 72, parent=cloud)
    d.icon("w2", "Lambda: 履约处理", "lambda", C_COMPUTE, 645, 226, parent=cloud)

    d.icon("ses", "Amazon SES\n(DKIM/SPF 邮件发送)", "simple_email_service", C_INTEGRATION, 875, 72, parent=cloud)
    d.icon("ddb", "DynamoDB\n(幂等履约记录)", "dynamodb", C_DATABASE, 875, 226, parent=cloud)
    d.icon("cw", "CloudWatch Alarm\n(DLQ 消息数 > 0)", "cloudwatch", C_MANAGEMENT, 875, 380, parent=cloud)

    d.edge("e1", "order", "sns", "Publish 一次", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "sns", "q1", "扇出 (all)", (1.0, 0.25), (0.0, 0.5))
    d.edge("e3", "sns", "q2", "扇出 (paid)", (1.0, 0.5), (0.0, 0.5))
    d.edge("e4", "sns", "q3", "扇出 (paid)", (1.0, 0.75), (0.0, 0.5))
    d.edge("e5", "q1", "w1", "长轮询批量拉取", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "q2", "w2", "按订单组保序", (1.0, 0.5), (0.0, 0.5))
    d.edge("e7", "q3", "dlq", "超过重试次数", (1.0, 0.5), (0.0, 0.5), dashed=True, color=C_SECURITY)
    d.edge("e8", "w1", "ses", "SendEmail", (1.0, 0.5), (0.0, 0.5))
    d.edge("e9", "w2", "ddb", "幂等落库", (1.0, 0.5), (0.0, 0.5))
    d.edge("e10", "dlq", "cw", "触发人工排查", (1.0, 0.5), (0.0, 0.5), dashed=True, color=C_SECURITY)
    d.save("09-messaging-fanout.drawio")


def build_10_streaming_analytics() -> None:
    d = AwsDiagram("10-streaming-analytics", 1160, 560)
    d.icon("prod", "日志 / 点击流 /\n业务事件源", "client", C_DARK, 24, 225)
    cloud = d.group("cloud", "AWS Cloud (实时流采集、数据湖 ETL 与湖仓 BI 分析全链路)", "cloud", 125, 20, 1010, 515)

    d.icon("kds", "Kinesis Data\nStreams (毫秒流)", "kinesis_data_streams", C_ANALYTICS, 42, 205, parent=cloud)
    d.icon("kdf", "Amazon Data Firehose\n(原 Kinesis Firehose)", "kinesis_data_firehose", C_ANALYTICS, 235, 118, parent=cloud)
    d.icon("lrt", "Lambda / Flink\n(实时风控告警)", "lambda", C_COMPUTE, 235, 320, parent=cloud)

    d.icon("s3", "Amazon S3 数据湖\n(Parquet / Iceberg)", "s3", C_STORAGE, 450, 118, parent=cloud, label_pos="top")
    d.icon("emr", "Amazon EMR\n(Spark / Trino ETL)", "emr", C_ANALYTICS, 450, 320, parent=cloud)

    d.icon("rs", "Amazon Redshift\n(RA3 / Serverless)", "redshift", C_ANALYTICS, 680, 205, parent=cloud)
    d.icon("qs", "Amazon QuickSight\n(SPICE BI 仪表盘)", "quicksight", C_ANALYTICS, 875, 205, parent=cloud)

    d.edge("e1", "prod", "kds", "PutRecords", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "kds", "kdf", "缓冲/格式转换", (1.0, 0.3), (0.0, 0.5))
    d.edge("e3", "kds", "lrt", "低延迟消费", (1.0, 0.7), (0.0, 0.5))
    d.edge("e4", "kdf", "s3", "批量写入 Parquet", (1.0, 0.5), (0.0, 0.5))
    d.edge("e5", "s3", "emr", "EMRFS 读写", (0.5, 1.0), (0.5, 0.0), bidirectional=True)
    d.edge("e6", "s3", "rs", "COPY / Spectrum", (1.0, 0.5), (0.0, 0.3))
    d.edge("e7", "emr", "rs", "宽表装载", (1.0, 0.5), (0.0, 0.7))
    d.edge("e8", "rs", "qs", "BI 查询/SPICE", (1.0, 0.5), (0.0, 0.5))
    d.save("10-streaming-analytics.drawio")


def build_11_observability_iac() -> None:
    d = AwsDiagram("11-observability-iac", 1120, 560)
    cloud = d.group("cloud", "AWS Cloud (基础设施即代码、可观测性与自动化自愈)", "cloud", 24, 20, 1070, 515)

    d.icon("git", "IaC 模板库\n(YAML / CDK)", "git_repository", C_DARK, 44, 128, parent=cloud)
    d.icon("cfn", "AWS CloudFormation\n(Stacks & Drift 检测)", "cloudformation", C_MANAGEMENT, 225, 128, parent=cloud)
    d.icon("ec2", "受管基础设施\n(EC2 / ECS / RDS)", "ec2", C_COMPUTE, 430, 128, parent=cloud, label_pos="top")
    d.icon("ssm", "AWS Systems Manager\n(State Manager 替代 OpsWorks)", "systems_manager", C_MANAGEMENT, 430, 330, parent=cloud)

    obs = d.group("obs", "Amazon CloudWatch (统一可观测性闭环)", "zone", 615, 50, 420, 430, parent=cloud)
    d.icon("cw", "CloudWatch Metrics\n& Logs Insights", "cloudwatch", C_MANAGEMENT, 46, 82, parent=obs)
    d.icon("al", "Composite Alarms\n(复合阈值告警)", "cloudwatch_2", C_SECURITY, 250, 82, parent=obs, label_pos="top")
    d.icon("sns", "Amazon SNS\n(值班告警分发)", "sns", C_INTEGRATION, 250, 265, parent=obs)
    d.icon("lam", "Lambda / SSM\n自动修复执行", "lambda", C_COMPUTE, 46, 265, parent=obs)

    d.edge("e1", "git", "cfn", "Change Set", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "cfn", "ec2", "声明式编排", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "ssm", "ec2", "补丁/配置基线", (0.5, 0.0), (0.5, 1.0), dashed=True)
    d.edge("e4", "ec2", "cw", "Agent 上报指标/日志", (1.0, 0.5), (0.0, 0.5))
    d.edge("e5", "cw", "al", "指标评估", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "al", "sns", "触发告警", (0.5, 1.0), (0.5, 0.0))
    d.edge("e7", "sns", "lam", "调用自愈", (0.0, 0.5), (1.0, 0.5))
    d.edge("e8", "lam", "ssm", "执行 Runbook", (0.0, 0.5), (1.0, 0.5), dashed=True, color=C_MANAGEMENT)
    d.save("11-observability-iac.drawio")


def build_12_mobile_amplify_qa() -> None:
    d = AwsDiagram("12-mobile-amplify-qa", 1120, 560)
    d.icon("dev", "移动端 / 前端团队", "users", C_DARK, 24, 150)
    d.icon("mob", "iOS / Android /\nWeb 终端用户", "mobile_client", C_DARK, 24, 345)

    cloud = d.group("cloud", "AWS Cloud (AWS Amplify 全栈演进与 Device Farm 真机测试)", "cloud", 135, 20, 960, 515)
    d.icon("amp", "AWS Amplify\n(原 Mobile Hub 演进)", "amplify", C_MOBILE, 54, 130, parent=cloud)
    d.icon("df", "AWS Device Farm\n(iOS/Android 真机集群)", "device_farm", C_MOBILE, 265, 65, parent=cloud)
    d.icon("cf", "CloudFront + S3\n(静态托管与分发)", "cloudfront", C_NETWORK, 265, 235, parent=cloud)

    be = d.group("be", "Amplify Gen 2 托管无服务器后端", "zone", 455, 58, 470, 420, parent=cloud)
    d.icon("apigw", "API Gateway /\nAppSync GraphQL", "api_gateway", C_INTEGRATION, 54, 165, parent=be)
    d.icon("lam", "AWS Lambda\n(业务逻辑)", "lambda", C_COMPUTE, 215, 76, parent=be)
    d.icon("ddb", "DynamoDB\n(应用数据)", "dynamodb", C_DATABASE, 365, 165, parent=be)
    d.icon("sns", "Amazon SNS\n(移动 Push 推送)", "sns", C_INTEGRATION, 215, 275, parent=be)

    d.edge("e1", "dev", "amp", "Git Push CI/CD", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "amp", "df", "Appium/XCTest 回归", (1.0, 0.25), (0.0, 0.5))
    d.edge("e3", "amp", "cf", "自动发布前端", (1.0, 0.75), (0.0, 0.5))
    d.edge("e4", "mob", "cf", "访问资源", (1.0, 0.3), (0.0, 0.7))
    # Exit cleanly from mob right-lower side ABOVE its bottom text label
    d.edge("e5", "mob", "apigw", "HTTPS / GraphQL", (1.0, 0.75), (0.0, 0.65), waypoints=[(545, 387), (545, 280)])
    d.edge("e6", "apigw", "lam", "调用函数", (1.0, 0.35), (0.0, 0.5))
    d.edge("e7", "lam", "ddb", "读写", (1.0, 0.5), (0.5, 0.0))
    d.edge("e8", "apigw", "sns", "触发推送", (1.0, 0.65), (0.0, 0.5))
    d.save("12-mobile-amplify-qa.drawio")


def build_12_iot_greengrass() -> None:
    d = AwsDiagram("12-iot-greengrass", 1180, 560)
    edge = d.group("edge", "现场边缘侧 (工厂 / 车载 / 离线自治)", "datacenter", 24, 90, 295, 380)
    # Valid aws4 shape 'sensor' rendered via resourceIcon (not invalid iot_sensor!)
    d.icon("sen", "传感器 / 终端设备", "sensor", C_IOT, 34, 140, parent=edge, direct=False)
    d.icon("gg", "AWS IoT Greengrass\n(本地推理/断点续传)", "greengrass", C_IOT, 192, 140, parent=edge)

    cloud = d.group("cloud", "AWS Cloud (IoT Core 设备接入与云端数据闭环)", "cloud", 405, 20, 750, 515)
    d.icon("iot", "AWS IoT Core\n(MQTT5 + X.509 mTLS\n+ Device Shadow)", "iot_core", C_IOT, 54, 210, parent=cloud)
    d.icon("rules", "IoT Rules Engine\n(SQL 过滤路由)", "iot_core", C_IOT, 245, 210, parent=cloud)

    d.icon("kds", "Kinesis Data Streams\n(高频遥测流)", "kinesis_data_streams", C_ANALYTICS, 445, 76, parent=cloud)
    d.icon("lam", "AWS Lambda\n(异常检测)", "lambda", C_COMPUTE, 445, 210, parent=cloud)
    d.icon("ddb", "DynamoDB\n(设备最新状态)", "dynamodb", C_DATABASE, 445, 355, parent=cloud)

    d.icon("s3", "Amazon S3\n(历史遥测归档)", "s3", C_STORAGE, 630, 76, parent=cloud)
    d.icon("sns", "Amazon SNS\n(故障告警通知)", "sns", C_INTEGRATION, 630, 210, parent=cloud)

    d.edge("e1", "sen", "gg", "本地 MQTT", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "gg", "iot", "mTLS MQTT5", (1.0, 0.5), (0.0, 0.5), bidirectional=True)
    d.edge("e3", "iot", "rules", "主题匹配", (1.0, 0.5), (0.0, 0.5))
    d.edge("e4", "rules", "kds", "遥测流", (1.0, 0.25), (0.0, 0.5))
    d.edge("e5", "rules", "lam", "越界事件", (1.0, 0.5), (0.0, 0.5))
    d.edge("e6", "rules", "ddb", "状态落库", (1.0, 0.75), (0.0, 0.5))
    d.edge("e7", "kds", "s3", "批量归档", (1.0, 0.5), (0.0, 0.5))
    d.edge("e8", "lam", "sns", "告警推送", (1.0, 0.5), (0.0, 0.5))
    d.save("12-iot-greengrass.drawio")


# =============================================================================
# Chapter 13: Six Progressive Evolution Stages (following liduos.com logic)
# =============================================================================

def build_13_stage_1() -> None:
    d = AwsDiagram("13-stage-1-single-node", 1040, 490)
    d.icon("users", "客户端 / wrk 压测", "users", C_DARK, 30, 195)
    cloud = d.group("cloud", "AWS Cloud · 阶段一：最小可用单机闭环 (请求 -> 业务 -> 持久化)", "cloud", 145, 20, 865, 445)
    vpc = d.group("vpc", "VPC (10.0.0.0/16)", "vpc", 30, 44, 610, 370, parent=cloud)
    d.icon("igw", "Internet\nGateway", "internet_gateway", C_NETWORK, 24, 150, parent=vpc)
    pub = d.group("pub", "Public subnet (AZ-A)", "public", 135, 46, 445, 295, parent=vpc)
    sg = d.group("sg", "Security Group (仅开放 80/443)", "sg", 24, 42, 395, 230, parent=pub)
    d.icon("ec2", "EC2 单实例\nFlask + 本地数据库", "ec2", C_COMPUTE, 46, 84, parent=sg, label_pos="top")
    d.icon("ebs", "EBS gp3 卷\n(独立 IOPS + 索引优化)", "elastic_block_store_volume_gp3", C_STORAGE, 235, 84, parent=sg)

    d.icon("iam", "IAM Instance Role\n(无硬编码 AK/SK)", "identity_and_access_management", C_SECURITY, 710, 100, parent=cloud)
    d.icon("eip", "Elastic IP\n(固定公网入口)", "elastic_ip_address", C_NETWORK, 710, 270, parent=cloud)

    d.edge("e1", "users", "igw", "HTTP / 压测", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "igw", "ec2", "公网路由", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "ec2", "ebs", "本地磁盘读写", (1.0, 0.5), (0.0, 0.5), bidirectional=True)
    d.edge("e4", "iam", "ec2", "临时凭证", (0.0, 0.5), (1.0, 0.18), waypoints=[(760, 148), (476, 148), (476, 246)], dashed=True, color=C_SECURITY)
    d.edge("e5", "eip", "ec2", "绑定公网 IP", (0.0, 0.5), (0.5, 1.0), waypoints=[(760, 365), (408, 365)], dashed=True)
    d.save("13-stage-1-single-node.drawio")


def build_13_stage_2() -> None:
    d = AwsDiagram("13-stage-2-db-separation", 1140, 590)
    d.icon("users", "客户端请求", "users", C_DARK, 24, 240)
    cloud = d.group("cloud", "AWS Cloud · 阶段二：计算存储解耦 + 多 Worker 并发 + 托管 Multi-AZ 数据库", "cloud", 125, 20, 990, 545)
    vpc = d.group("vpc", "VPC (公私子网网络隔离)", "vpc", 28, 44, 775, 470, parent=cloud)

    aza = d.group("aza", "Availability Zone A", "az", 24, 38, 725, 198, parent=vpc)
    pub_a = d.group("pubA", "Public subnet", "public", 16, 30, 320, 150, parent=aza)
    d.icon("ec2", "EC2 (Gunicorn + gevent)\n多进程协程并发", "ec2", C_COMPUTE, 132, 42, parent=pub_a)
    priv_a = d.group("privA", "Private subnet (Data)", "private", 365, 30, 340, 150, parent=aza)
    d.icon("rds_p", "RDS PostgreSQL Primary", "rds_postgresql_instance", C_DATABASE, 140, 56, parent=priv_a, label_pos="top")

    azb = d.group("azb", "Availability Zone B (自动故障转移)", "az", 24, 254, 725, 196, parent=vpc)
    pub_b = d.group("pubB", "Public subnet (出站出口)", "public", 16, 30, 320, 146, parent=azb)
    d.icon("nat", "NAT Gateway", "nat_gateway", C_NETWORK, 132, 42, parent=pub_b)
    priv_b = d.group("privB", "Private subnet (Data Standby)", "private", 365, 30, 340, 146, parent=azb)
    d.icon("rds_s", "RDS PostgreSQL\nStandby (同步热备)", "rds_postgresql_instance", C_DATABASE, 140, 42, parent=priv_b)

    d.icon("kms", "AWS KMS\n(静态数据加密)", "key_management_service", C_SECURITY, 865, 148, parent=cloud)
    d.icon("s3", "Amazon S3\n(自动备份与 WAL)", "s3", C_STORAGE, 865, 330, parent=cloud)

    d.edge("e1", "users", "ec2", "HTTP", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "ec2", "rds_p", "仅允许 App SG 5432", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "rds_p", "rds_s", "跨 AZ 同步复制", (0.5, 1.0), (0.5, 0.0), dashed=True)
    d.edge("e4", "kms", "rds_p", "密钥加密", (0.0, 0.5), (1.0, 0.5), dashed=True, color=C_SECURITY)
    d.edge("e5", "rds_s", "s3", "时间点恢复备份", (1.0, 0.5), (0.0, 0.5), dashed=True)
    d.save("13-stage-2-db-separation.drawio")


def build_13_stage_3() -> None:
    d = AwsDiagram("13-stage-3-alb-cdn-asg", 1200, 690)
    d.icon("users", "终端用户", "users", C_DARK, 24, 310)
    cloud = d.group("cloud", "AWS Cloud · 阶段三：反向代理 ALB + 动静分离 CDN + 跨 AZ 自动扩缩容", "cloud", 125, 20, 1050, 645)

    d.icon("r53", "Amazon\nRoute 53", "route_53", C_NETWORK, 46, 80, parent=cloud)
    d.icon("acm", "AWS ACM\n(HTTPS 证书)", "certificate_manager", C_SECURITY, 46, 204, parent=cloud, label_pos="right")
    d.icon("cf", "Amazon\nCloudFront", "cloudfront", C_NETWORK, 46, 332, parent=cloud, label_pos="bottom_right")
    d.icon("s3", "Amazon S3\n(静态资源 OAC)", "s3", C_STORAGE, 46, 496, parent=cloud)

    vpc = d.group("vpc", "VPC (应用下沉至私有子网，消除公网暴露)", "vpc", 200, 44, 825, 575, parent=cloud)
    d.icon("alb", "Application\nLoad Balancer", "application_load_balancer", C_NETWORK, 36, 250, parent=vpc)

    aza = d.group("aza", "Availability Zone A", "az", 160, 40, 640, 246, parent=vpc)
    app_a = d.group("appA", "Private subnet (App · ASG)", "private", 20, 34, 280, 192, parent=aza)
    d.icon("ec2a", "EC2 实例 A\n(Gunicorn + gevent)", "ec2", C_COMPUTE, 110, 66, parent=app_a)
    data_a = d.group("dataA", "Private subnet (Data)", "private", 330, 34, 285, 192, parent=aza)
    d.icon("rds_p", "RDS PostgreSQL Primary", "rds_postgresql_instance", C_DATABASE, 114, 72, parent=data_a, label_pos="top")

    azb = d.group("azb", "Availability Zone B", "az", 160, 306, 640, 244, parent=vpc)
    app_b = d.group("appB", "Private subnet (App · ASG)", "private", 20, 34, 280, 190, parent=azb)
    d.icon("ec2b", "EC2 实例 B\n(Auto Scaling 弹性)", "ec2", C_COMPUTE, 110, 62, parent=app_b)
    data_b = d.group("dataB", "Private subnet (Data)", "private", 330, 34, 285, 190, parent=azb)
    d.icon("rds_s", "RDS PostgreSQL\nStandby", "rds_postgresql_instance", C_DATABASE, 114, 62, parent=data_b)

    d.edge("e1", "users", "r53", "DNS", (0.5, 0.0), (0.0, 0.5), waypoints=[(52, 128)])
    d.edge("e2", "users", "cf", "HTTPS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "acm", "cf", "TLS", (0.5, 1.0), (0.5, 0.0), dashed=True, color=C_SECURITY)
    d.edge("e4", "cf", "s3", "静态资源直出", (0.5, 1.0), (0.5, 0.0))
    d.edge("e5", "cf", "alb", "动态 API 回源", (1.0, 0.35), (0.0, 0.5), waypoints=[(260, 372), (260, 342)])
    d.edge("e6", "alb", "ec2a", "HTTP 均衡", (1.0, 0.3), (0.0, 0.5), waypoints=[(450, 331), (450, 232)])
    d.edge("e7", "alb", "ec2b", "HTTP 均衡", (1.0, 0.7), (0.0, 0.5), waypoints=[(450, 353), (450, 494)])
    d.edge("e8", "ec2a", "rds_p", "SQL 读写", (1.0, 0.5), (0.0, 0.5))
    d.edge("e9", "ec2b", "rds_p", "SQL 读写", (1.0, 0.3), (0.0, 0.8), waypoints=[(780, 446), (780, 256)])
    d.edge("e10", "rds_p", "rds_s", "同步复制", (0.5, 1.0), (0.5, 0.0), dashed=True)
    d.save("13-stage-3-alb-cdn-asg.drawio")


def build_13_stage_4() -> None:
    d = AwsDiagram("13-stage-4-cache-waf-ha", 1240, 770)
    d.icon("users", "Users", "users", C_DARK, 22, 345)

    cloud = d.group("cloud", "AWS Cloud · 阶段四：高并发洪峰防护 (WAF 限流 + ElastiCache 热点缓存 + Aurora 读写分离)", "cloud", 118, 20, 1100, 730)
    d.icon("r53", "Amazon\nRoute 53", "route_53", C_NETWORK, 34, 92, parent=cloud)
    d.icon("waf", "AWS WAF\n(速率限流)", "waf", C_SECURITY, 34, 214, parent=cloud, label_pos="right")
    d.icon("cf", "Amazon\nCloudFront", "cloudfront", C_NETWORK, 34, 342, parent=cloud, label_pos="bottom_right")
    d.icon("s3", "Amazon S3\n(静态资源 OAC)", "s3", C_STORAGE, 34, 520, parent=cloud)

    reg = d.group("region", "Region (多可用区生产区域)", "region", 226, 38, 850, 670, parent=cloud)
    vpc = d.group("vpc", "VPC (10.0.0.0/16)", "vpc", 20, 38, 810, 550, parent=reg)

    d.icon("alb", "Application\nLoad Balancer", "application_load_balancer", C_NETWORK, 24, 244, parent=vpc, size=60)

    aza = d.group("aza", "Availability Zone A", "az", 125, 34, 665, 238, parent=vpc)
    app_a = d.group("appA", "Private subnet (App)", "private", 16, 30, 160, 190, parent=aza)
    d.icon("fgA", "ECS Fargate\nWeb Tasks", "fargate", C_COMPUTE, 52, 90, parent=app_a)
    data_a = d.group("dataA", "Private subnet (Data)", "private", 196, 30, 300, 190, parent=aza)
    d.icon("redisP", "ElastiCache\nValkey/Redis 主", "elasticache_for_valkey", C_DATABASE, 34, 90, parent=data_a, label_pos="top")
    d.icon("writer", "Aurora PostgreSQL\nWriter", "aurora_instance", C_DATABASE, 192, 90, parent=data_a, label_pos="top")
    pub_a = d.group("pubA", "Public subnet", "public", 516, 30, 132, 190, parent=aza)
    d.icon("natA", "NAT Gateway", "nat_gateway", C_NETWORK, 38, 90, parent=pub_a)

    azb = d.group("azb", "Availability Zone B", "az", 125, 290, 665, 238, parent=vpc)
    app_b = d.group("appB", "Private subnet (App)", "private", 16, 30, 160, 190, parent=azb)
    d.icon("fgB", "ECS Fargate\nWeb Tasks", "fargate", C_COMPUTE, 52, 74, parent=app_b)
    data_b = d.group("dataB", "Private subnet (Data)", "private", 196, 30, 300, 190, parent=azb)
    d.icon("redisR", "ElastiCache\nValkey/Redis 从", "elasticache_for_valkey", C_DATABASE, 34, 74, parent=data_b)
    d.icon("reader", "Aurora PostgreSQL\nReader", "aurora_instance", C_DATABASE, 192, 74, parent=data_b)
    pub_b = d.group("pubB", "Public subnet", "public", 516, 30, 132, 190, parent=azb)
    d.icon("natB", "NAT Gateway", "nat_gateway", C_NETWORK, 38, 74, parent=pub_b)

    d.icon("cw", "Amazon CloudWatch (实时延迟 / 命中率 / 告警)", "cloudwatch", C_MANAGEMENT, 320, 600, parent=reg, label_pos="right")

    d.edge("e_dns", "users", "r53", "DNS 解析", (0.5, 0.0), (0.0, 0.5), waypoints=[(50, 140)])
    d.edge("e_https", "users", "cf", "HTTPS", (1.0, 0.5), (0.0, 0.5))
    d.edge("e_waf", "waf", "cf", "Web ACL", (0.5, 1.0), (0.5, 0.0), dashed=True, color=C_SECURITY)
    d.edge("e_static", "cf", "s3", "静态资源", (0.5, 1.0), (0.5, 0.0))
    d.edge("e_dyn", "cf", "alb", "动态请求", (1.0, 0.35), (0.0, 0.5), waypoints=[(270, 382), (270, 370)])
    d.edge("e_alb_a", "alb", "fgA", "HTTP", (1.0, 0.3), (0.0, 0.5))
    d.edge("e_alb_b", "alb", "fgB", "HTTP", (1.0, 0.7), (0.0, 0.5))
    d.edge("e_c_a", "fgA", "redisP", "热点缓存", (1.0, 0.5), (0.0, 0.5))
    d.edge("e_w_a", "fgA", "writer", "写/回源", (0.5, 0.0), (0.0, 0.25), waypoints=[(585, 198), (826, 198), (826, 264)])
    d.edge("e_c_b", "fgB", "redisR", "只读缓存", (1.0, 0.5), (0.0, 0.5))
    d.edge("e_r_b", "fgB", "reader", "只读回源", (0.5, 0.0), (0.5, 0.0), waypoints=[(585, 454), (924, 454)])
    d.edge("e_rr", "redisP", "redisR", "主从复制", (0.5, 1.0), (0.5, 0.0), dashed=True)
    d.edge("e_ar", "writer", "reader", "共享存储", (0.5, 1.0), (0.5, 0.0), dashed=True)
    d.save("13-stage-4-cache-waf-ha.drawio")


def build_13_stage_5() -> None:
    d = AwsDiagram("13-stage-5-observability-iac", 1180, 640)
    cloud = d.group("cloud", "AWS Cloud · 阶段五：云原生自愈、集中式日志监控与 IaC 治理 (替代单机 Supervisor)", "cloud", 24, 20, 1130, 595)

    iac = d.group("iac", "基础设施即代码与发布控制", "zone", 28, 48, 225, 510, parent=cloud)
    d.icon("git", "Git 仓库 (YAML)", "git_repository", C_DARK, 84, 82, parent=iac, label_pos="top")
    d.icon("cfn", "AWS CloudFormation\n(环境一致性编排)", "cloudformation", C_MANAGEMENT, 84, 224, parent=iac)
    d.icon("ecr", "Amazon ECR\n(不可变容器镜像)", "ecr", C_COMPUTE, 84, 375, parent=iac)

    vpc = d.group("vpc", "VPC (自动健康检查与崩溃替换)", "vpc", 285, 48, 385, 510, parent=cloud)
    d.icon("alb", "ALB (/health 探针)", "application_load_balancer", C_NETWORK, 164, 68, parent=vpc, label_pos="top")
    priv = d.group("priv", "ECS Service / Auto Scaling (跨 AZ 自愈)", "private", 24, 208, 336, 280, parent=vpc)
    d.icon("fgA", "Fargate\nTask A", "fargate", C_COMPUTE, 46, 68, parent=priv, label_pos="right")
    d.icon("fgB", "Fargate\nTask B", "fargate", C_COMPUTE, 218, 68, parent=priv, label_pos="left")
    d.icon("db", "Aurora + ElastiCache", "aurora", C_DATABASE, 132, 192, parent=priv)

    obs = d.group("obs", "集中可观测性、告警与低成本日志归档", "zone", 702, 48, 400, 510, parent=cloud)
    d.icon("cwl", "CloudWatch Logs", "cloudwatch_logs", C_MANAGEMENT, 52, 82, parent=obs, label_pos="top")
    d.icon("cwm", "CloudWatch\nAlarms", "cloudwatch", C_MANAGEMENT, 240, 82, parent=obs, label_pos="right")
    d.icon("sns", "Amazon SNS\n(PagerDuty / 邮件)", "sns", C_INTEGRATION, 240, 240, parent=obs)
    d.icon("s3", "Amazon S3\n(长期日志)", "s3", C_STORAGE, 52, 240, parent=obs, label_pos="right")
    d.icon("glac", "S3 Glacier\n(合规冷归档)", "glacier", C_STORAGE, 52, 390, parent=obs)

    d.edge("e1", "git", "cfn", "CI/CD", (0.5, 1.0), (0.5, 0.0))
    d.edge("e2", "cfn", "vpc", "栈更新/回滚", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "ecr", "priv", "拉取镜像", (1.0, 0.5), (0.0, 0.7), dashed=True)
    d.edge("e4", "alb", "fgA", "健康摘除/恢复", (0.3, 1.0), (0.5, 0.0), waypoints=[(490, 228), (407, 228)])
    d.edge("e5", "alb", "fgB", "健康摘除/恢复", (0.7, 1.0), (0.5, 0.0), waypoints=[(512, 228), (579, 228)])
    d.edge("e6", "fgA", "db", "业务读写", (0.5, 1.0), (0.2, 0.0))
    d.edge("e7", "fgB", "db", "业务读写", (0.5, 1.0), (0.8, 0.0))
    d.edge("e8", "fgB", "cwl", "awslogs 驱动", (1.0, 0.5), (0.0, 0.5), waypoints=[(695, 372), (695, 178)])
    d.edge("e9", "alb", "cwm", "P99 延迟 / 5xx", (1.0, 0.5), (0.5, 0.0), waypoints=[(586, 164), (586, 114), (994, 114)], dashed=True)
    d.edge("e10", "cwl", "cwm", "Metric Filter", (1.0, 0.5), (0.0, 0.5))
    d.edge("e11", "cwm", "sns", "阈值告警", (0.5, 1.0), (0.5, 0.0))
    d.edge("e12", "cwl", "s3", "导出/订阅", (0.5, 1.0), (0.5, 0.0))
    d.edge("e13", "s3", "glac", "生命周期沉降", (0.5, 1.0), (0.5, 0.0))
    d.save("13-stage-5-observability-iac.drawio")


def build_13_stage_6() -> None:
    d = AwsDiagram("13-stage-6-async-workers", 1200, 650)
    d.icon("users", "客户端 (提交耗时任务\n立即返回 202 Accepted)", "users", C_DARK, 22, 260)
    cloud = d.group("cloud", "AWS Cloud · 阶段六：耗时任务异步队列与分布式 Worker 解耦 (对标 Celery Broker/Worker/Result Store)", "cloud", 135, 20, 1040, 605)

    d.icon("alb", "ALB / API Gateway\n(同步低延迟入口)", "application_load_balancer", C_NETWORK, 34, 240, parent=cloud)
    d.icon("web", "Web API 服务\n(ECS Fargate)", "fargate", C_COMPUTE, 185, 240, parent=cloud)

    broker = d.group("broker", "Message Broker 队列层", "zone", 320, 52, 215, 520, parent=cloud)
    d.icon("sns", "Amazon SNS\n(任务广播)", "sns", C_INTEGRATION, 80, 68, parent=broker, label_pos="top")
    d.icon("sqs", "Amazon SQS\n(任务队列)", "sqs", C_INTEGRATION, 80, 212, parent=broker, label_pos="bottom_left")
    d.icon("dlq", "SQS DLQ\n(毒丸消息隔离)", "sqs", C_SECURITY, 80, 382, parent=broker)

    workers = d.group("workers", "Worker 执行池与编排", "private", 570, 52, 220, 520, parent=cloud)
    d.icon("lam", "AWS Lambda\n(轻量短任务 <15m)", "lambda", C_COMPUTE, 82, 68, parent=workers)
    d.icon("batch", "ECS / AWS Batch\n(重型/长耗时计算)", "batch", C_COMPUTE, 82, 212, parent=workers)
    d.icon("sfn", "Step Functions\n(多步任务编排)", "step_functions", C_INTEGRATION, 82, 382, parent=workers)

    store = d.group("store", "Result Store 与通知", "zone", 825, 52, 185, 520, parent=cloud)
    d.icon("ddb", "DynamoDB\n(任务进度与状态)", "dynamodb", C_DATABASE, 64, 72, parent=store)
    d.icon("s3", "Amazon S3\n(导出报表/视频产物)", "s3", C_STORAGE, 64, 216, parent=store)
    d.icon("ses", "Amazon SES\n(完成通知邮件)", "simple_email_service", C_INTEGRATION, 64, 382, parent=store)

    d.edge("e1", "users", "alb", "POST /jobs", (1.0, 0.5), (0.0, 0.5))
    d.edge("e2", "alb", "web", "快速受理", (1.0, 0.5), (0.0, 0.5))
    d.edge("e3", "web", "sns", "发事件", (1.0, 0.25), (0.0, 0.5))
    d.edge("e4", "web", "sqs", "SendMessage", (1.0, 0.5), (0.0, 0.5))
    d.edge("e5", "sns", "sqs", "扇出投递", (0.5, 1.0), (0.5, 0.0))
    d.edge("e6", "sqs", "dlq", "失败超限转入", (0.5, 1.0), (0.5, 0.0), dashed=True, color=C_SECURITY)
    d.edge("e7", "sqs", "lam", "ESM 触发", (1.0, 0.3), (0.0, 0.5))
    d.edge("e8", "sqs", "batch", "Worker 拉取", (1.0, 0.5), (0.0, 0.5))
    d.edge("e9", "sqs", "sfn", "复杂编排", (1.0, 0.7), (0.0, 0.5))
    d.edge("e10", "lam", "ddb", "写状态", (1.0, 0.5), (0.0, 0.5))
    d.edge("e11", "batch", "s3", "上传产物", (1.0, 0.5), (0.0, 0.5))
    d.edge("e12", "sfn", "ses", "发送通知", (1.0, 0.5), (0.0, 0.5))
    d.edge("e13", "web", "ddb", "轮询任务结果", (0.5, 0.0), (0.5, 0.0), waypoints=[(348, 52), (1052, 52)], dashed=True)
    d.save("13-stage-6-async-workers.drawio")


def build_14_data_transfer() -> None:
    d = AwsDiagram("14-data-transfer-topology", 1160, 675)
    d.icon("inet", "Internet\n公网用户", "internet_alt2", C_DARK, 24, 250)

    cloud = d.group("cloud", "AWS Cloud · 数据传输成本边界全景 (us-east-1 参考费率)", "cloud", 130, 20, 1005, 630)
    d.icon("cf", "CloudFront 边缘\n出网 $0.085/GB 起\n(回源 S3/EC2 免费)", "cloudfront", C_NETWORK, 34, 92, parent=cloud)

    reg1 = d.group("reg1", "Region A (如 us-east-1)", "region", 205, 44, 540, 560, parent=cloud)
    aza = d.group("aza", "Availability Zone A", "az", 24, 42, 492, 190, parent=reg1)
    d.icon("ec2a1", "EC2 A1 (私网 IP)", "ec2", C_COMPUTE, 40, 74, parent=aza, label_pos="top")
    d.icon("ec2a2", "EC2 A2\n(私网 IP)", "ec2", C_COMPUTE, 210, 74, parent=aza)
    d.icon("nat", "NAT Gateway\n处理费 $0.045/GB", "nat_gateway", C_SECURITY, 385, 74, parent=aza)

    azb = d.group("azb", "Availability Zone B", "az", 24, 254, 492, 145, parent=reg1)
    d.icon("ec2b", "EC2 / RDS (AZ-B)", "ec2", C_COMPUTE, 40, 54, parent=azb)
    d.icon("gwep", "VPC Gateway Endpoint\n($0 处理费直连 S3)", "endpoints", C_STORAGE, 300, 54, parent=azb, label_pos="top")

    d.icon("s3a", "Amazon S3 (Region A)", "s3", C_STORAGE, 330, 456, parent=reg1)

    reg2 = d.group("reg2", "Region B (跨区域)", "region", 778, 44, 200, 560, parent=cloud)
    d.icon("ec2r2", "EC2 / S3\n(Region B)", "ec2", C_COMPUTE, 70, 165, parent=reg2)
    d.icon("dx", "Direct Connect\n专线出网 $0.02/GB", "direct_connect", C_NETWORK, 70, 365, parent=reg2)

    d.edge("e1", "inet", "cf", "入网免费 $0", (0.5, 0.0), (0.0, 0.5), waypoints=[(52, 140)], color=C_STORAGE)
    d.edge("e2", "inet", "ec2a1", "入网 $0 / 出网 $0.09/GB", (1.0, 0.5), (0.0, 0.5), bidirectional=True, color=C_SECURITY)
    d.edge("e3", "ec2a1", "ec2a2", "同 AZ 私网 $0", (1.0, 0.5), (0.0, 0.5), color=C_STORAGE)
    d.edge("e4", "ec2a1", "ec2b", "跨 AZ $0.01/GB 双向", (0.5, 1.0), (0.5, 0.0), bidirectional=True, color=C_SECURITY)
    d.edge("e5", "ec2a2", "nat", "经 NAT 出网收费", (1.0, 0.5), (0.0, 0.5), color=C_SECURITY)
    d.edge("e6", "ec2b", "gwep", "走 Gateway Endpoint", (1.0, 0.5), (0.0, 0.5), color=C_STORAGE)
    d.edge("e7", "gwep", "s3a", "同区 S3 $0", (0.5, 1.0), (0.5, 0.0), color=C_STORAGE)
    d.edge("e8", "ec2a2", "ec2r2", "跨 Region $0.02/GB", (0.5, 0.0), (0.0, 0.5), waypoints=[(597, 130), (890, 130), (890, 257)], color=C_SECURITY)
    d.edge("e9", "s3a", "dx", "低价回传 IDC", (1.0, 0.5), (0.0, 0.5), dashed=True, color=C_NETWORK)
    d.save("14-data-transfer-topology.drawio")


def main() -> None:
    builders = [
        build_01_global_infra,
        build_02_multi_account_iac,
        build_03_security_defense,
        build_04_vpc_privatelink,
        build_04_edge_cdn_elb,
        build_04_hybrid_direct_connect,
        build_05_storage_lifecycle,
        build_06_compute_asg_ami,
        build_06_batch_compute,
        build_07_rds_aurora_cache,
        build_07_dynamodb_cdc,
        build_08_containers_fargate,
        build_08_serverless_workflow,
        build_09_messaging_fanout,
        build_10_streaming_analytics,
        build_11_observability_iac,
        build_12_mobile_amplify_qa,
        build_12_iot_greengrass,
        build_13_stage_1,
        build_13_stage_2,
        build_13_stage_3,
        build_13_stage_4,
        build_13_stage_5,
        build_13_stage_6,
        build_14_data_transfer,
    ]
    for fn in builders:
        fn()

    manifest = {
        "diagrams": [
            {"source": "01-global-infra.drawio", "outputs": ["01-general-overview/arch-global-infra.svg"]},
            {"source": "02-multi-account-iac.drawio", "outputs": ["02-operations-and-career/arch-multi-account-iac.svg"]},
            {"source": "03-security-defense.drawio", "outputs": ["03-security-identity/arch-security-defense.svg"]},
            {"source": "04-vpc-privatelink.drawio", "outputs": ["04-networking-cdn/01-vpc/arch-vpc-privatelink.svg"]},
            {"source": "04-edge-cdn-elb.drawio", "outputs": ["04-networking-cdn/arch-edge-cdn-elb.svg"]},
            {"source": "04-hybrid-direct-connect.drawio", "outputs": ["04-networking-cdn/08-direct-connect/arch-hybrid-direct-connect.svg"]},
            {"source": "05-storage-lifecycle.drawio", "outputs": ["05-storage/arch-storage-lifecycle.svg"]},
            {"source": "06-compute-asg-ami.drawio", "outputs": ["06-compute/arch-compute-asg-ami.svg"]},
            {"source": "06-batch-compute.drawio", "outputs": ["06-compute/05-batch/arch-batch-compute.svg"]},
            {"source": "07-rds-aurora-cache.drawio", "outputs": ["07-databases-caching/arch-rds-aurora-cache.svg"]},
            {"source": "07-dynamodb-cdc.drawio", "outputs": ["07-databases-caching/08-dynamodb/arch-dynamodb-cdc.svg"]},
            {"source": "08-containers-fargate.drawio", "outputs": ["08-containers-serverless/arch-containers-fargate.svg"]},
            {"source": "08-serverless-workflow.drawio", "outputs": ["08-containers-serverless/06-step-functions/arch-serverless-workflow.svg"]},
            {"source": "09-messaging-fanout.drawio", "outputs": ["09-messaging-integration/arch-messaging-fanout.svg"]},
            {"source": "10-streaming-analytics.drawio", "outputs": ["10-analytics-streaming/arch-streaming-analytics.svg"]},
            {"source": "11-observability-iac.drawio", "outputs": ["11-governance-automation/arch-observability-iac.svg"]},
            {"source": "12-mobile-amplify-qa.drawio", "outputs": ["12-mobile-iot/02-mobile-hub/arch-mobile-amplify-qa.svg"]},
            {"source": "12-iot-greengrass.drawio", "outputs": ["12-mobile-iot/03-iot/arch-iot-greengrass.svg"]},
            {"source": "13-stage-1-single-node.drawio", "outputs": ["13-architecture-evolution/stage-1-single-node.svg"]},
            {"source": "13-stage-2-db-separation.drawio", "outputs": ["13-architecture-evolution/stage-2-db-separation.svg"]},
            {"source": "13-stage-3-alb-cdn-asg.drawio", "outputs": ["13-architecture-evolution/stage-3-alb-cdn-asg.svg"]},
            {"source": "13-stage-4-cache-waf-ha.drawio", "outputs": ["13-architecture-evolution/stage-4-cache-waf-ha.svg"]},
            {"source": "13-stage-5-observability-iac.drawio", "outputs": ["13-architecture-evolution/stage-5-observability-iac.svg"]},
            {"source": "13-stage-6-async-workers.drawio", "outputs": ["13-architecture-evolution/stage-6-async-workers.svg"]},
            {"source": "14-data-transfer-topology.drawio", "outputs": ["14-ha-and-cost/arch-data-transfer-costs.svg"]},
        ]
    }
    (DRAWIO_DIR / "diagrams.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Generated & validated {len(builders)} .drawio diagrams (checked against {len(VALID_AWS4_SHAPES)} official aws4 shapes)")


if __name__ == "__main__":
    main()
