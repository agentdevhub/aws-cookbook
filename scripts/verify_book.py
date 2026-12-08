#!/usr/bin/env python3
"""Automated quality, completeness, and pdf-book-exporter Markdown compliance auditor."""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_SERVICE_FILES = [
    # Ch 03 Security & Identity (4)
    "03-security-identity/01-iam/index.md",
    "03-security-identity/02-kms/index.md",
    "03-security-identity/03-acm/index.md",
    "03-security-identity/04-waf/index.md",
    # Ch 04 Networking & CDN (8)
    "04-networking-cdn/01-vpc/index.md",
    "04-networking-cdn/02-eip/index.md",
    "04-networking-cdn/03-elb/index.md",
    "04-networking-cdn/04-alb/index.md",
    "04-networking-cdn/05-clb/index.md",
    "04-networking-cdn/06-route53/index.md",
    "04-networking-cdn/07-cloudfront/index.md",
    "04-networking-cdn/08-direct-connect/index.md",
    # Ch 05 Storage (4)
    "05-storage/01-s3/index.md",
    "05-storage/02-glacier/index.md",
    "05-storage/03-ebs/index.md",
    "05-storage/04-efs/index.md",
    # Ch 06 Compute (5)
    "06-compute/01-ec2/index.md",
    "06-compute/02-amis/index.md",
    "06-compute/03-auto-scaling/index.md",
    "06-compute/04-elastic-beanstalk/index.md",
    "06-compute/05-batch/index.md",
    # Ch 07 Databases & Caching (9)
    "07-databases-caching/01-rds/index.md",
    "07-databases-caching/02-rds-mysql-mariadb/index.md",
    "07-databases-caching/03-rds-postgresql/index.md",
    "07-databases-caching/04-rds-sql-server/index.md",
    "07-databases-caching/05-rds-aurora/index.md",
    "07-databases-caching/06-rds-aurora-mysql/index.md",
    "07-databases-caching/07-rds-aurora-postgresql/index.md",
    "07-databases-caching/08-dynamodb/index.md",
    "07-databases-caching/09-elasticache/index.md",
    # Ch 08 Containers & Serverless (6)
    "08-containers-serverless/01-ecs/index.md",
    "08-containers-serverless/02-eks/index.md",
    "08-containers-serverless/03-fargate/index.md",
    "08-containers-serverless/04-lambda/index.md",
    "08-containers-serverless/05-api-gateway/index.md",
    "08-containers-serverless/06-step-functions/index.md",
    # Ch 09 Messaging & Integration (3)
    "09-messaging-integration/01-sqs/index.md",
    "09-messaging-integration/02-sns/index.md",
    "09-messaging-integration/03-ses/index.md",
    # Ch 10 Analytics & Streaming (5)
    "10-analytics-streaming/01-kinesis-streams/index.md",
    "10-analytics-streaming/02-kinesis-firehose/index.md",
    "10-analytics-streaming/03-emr/index.md",
    "10-analytics-streaming/04-redshift/index.md",
    "10-analytics-streaming/05-quicksight/index.md",
    # Ch 11 Governance & Automation (3)
    "11-governance-automation/01-cloudwatch/index.md",
    "11-governance-automation/02-cloudformation/index.md",
    "11-governance-automation/03-opsworks/index.md",
    # Ch 12 Mobile & IoT (3)
    "12-mobile-iot/01-device-farm/index.md",
    "12-mobile-iot/02-mobile-hub/index.md",
    "12-mobile-iot/03-iot/index.md",
]

EXPECTED_TOP_CHAPTERS = [
    "00-preface/index.md",
    "01-general-overview/index.md",
    "02-operations-and-career/index.md",
    "03-security-identity/_index.md",
    "04-networking-cdn/_index.md",
    "05-storage/_index.md",
    "06-compute/_index.md",
    "07-databases-caching/_index.md",
    "08-containers-serverless/_index.md",
    "09-messaging-integration/_index.md",
    "10-analytics-streaming/_index.md",
    "11-governance-automation/_index.md",
    "12-mobile-iot/_index.md",
    "13-architecture-evolution/index.md",
    "14-ha-and-cost/index.md",
]

FRONT_MATTER_RE = re.compile(r"\A---[ \t]*\n(.*?)\n---[ \t]*\n?(.*)\Z", re.S)
FENCE_RE = re.compile(r"^(`{3,}|~{3,})([^\n]*)\n.*?^\1[ \t]*$", re.S | re.M)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def strip_code_blocks(text: str) -> str:
    return FENCE_RE.sub("\n", text)


def check_markdown_file(path: Path, is_service: bool, errors: list[str], warnings: list[str]) -> dict[str, Any]:
    rel = str(path.relative_to(ROOT))
    raw = path.read_text(encoding="utf-8")
    m = FRONT_MATTER_RE.match(raw)
    if not m:
        errors.append(f"{rel}: missing valid YAML front matter")
        return {"links": 0, "aws_links": 0, "chars": len(raw)}
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError as exc:
        errors.append(f"{rel}: invalid YAML front matter ({exc})")
        return {"links": 0, "aws_links": 0, "chars": len(raw)}
    if not meta.get("title"):
        errors.append(f"{rel}: front matter missing 'title'")
    if "weight" not in meta:
        errors.append(f"{rel}: front matter missing 'weight'")

    body = m.group(2)

    # Check fenced code blocks have language tags
    for fm in FENCE_RE.finditer(body):
        lang = fm.group(2).strip()
        if not lang:
            warnings.append(f"{rel}: fenced code block without language tag")

    prose = strip_code_blocks(body)

    # 1. Check headings: no H1 (# ), no skipped levels, no manual leading numbering
    prev_level = 1
    for lineno, line in enumerate(prose.splitlines(), 1):
        hm = re.match(r"^(#{1,6})\s+(.+)", line)
        if hm:
            lvl = len(hm.group(1))
            if lvl == 1:
                errors.append(f"{rel}: body contains forbidden H1 heading: {line}")
            if lvl > prev_level + 1:
                errors.append(f"{rel}: skipped heading level H{prev_level} -> H{lvl}: {line}")
            if re.match(r"^\d+\.\s+", hm.group(2)):
                errors.append(f"{rel}: heading has manual leading number (conflicts with auto numbering): {line}")
            prev_level = lvl

    # 2. Check unescaped $ in prose (outside inline code)
    prose_no_inline = INLINE_CODE_RE.sub("", prose)
    for lineno, line in enumerate(prose_no_inline.splitlines(), 1):
        unescaped = re.findall(r"(?<!\\)\$", line)
        if unescaped:
            errors.append(f"{rel}: unescaped '$' in prose (commonmark_x math hazard): {line.strip()[:100]}")

    # 3. Check Hugo paired shortcodes balanced
    for sc in ("callout", "table", "details"):
        opens = len(re.findall(rf"\{{\{{\s*<\s*{sc}\b", prose))
        closes = len(re.findall(rf"\{{\{{\s*<\s*/{sc}\s*>\s*\}}\}}", prose))
        if opens != closes:
            errors.append(f"{rel}: unbalanced shortcode '{sc}' (open={opens}, close={closes})")

    # 4. Check raw HTML inside Markdown table rows
    for line in prose.splitlines():
        if line.lstrip().startswith("|") and re.search(r"<(br|sup|a\b|div|span)\b", line, re.I):
            errors.append(f"{rel}: raw HTML tag in table row: {line.strip()[:100]}")

    # 5. Check tab bullets (-\t)
    if re.search(r"^\s*-\t", prose, re.M):
        errors.append(f"{rel}: contains tab-indented bullet '-\\t'")

    # 6. Check old http://docs.aws.amazon.com links
    if "http://docs.aws.amazon.com" in prose:
        errors.append(f"{rel}: contains unupgraded http://docs.aws.amazon.com link")

    # 7. Check all local image references exist and SVGs are clean
    img_refs = re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", prose)
    img_refs += re.findall(r'\{\{<\s*figure\b[^>]*\bsrc="([^"]+)"', prose)
    for src in img_refs:
        if src.startswith(("http://", "https://")):
            errors.append(f"{rel}: external remote image URL not allowed: {src}")
            continue
        candidate = (path.parent / src).resolve()
        if not candidate.is_file():
            candidate = (ROOT / src).resolve()
        if not candidate.is_file():
            errors.append(f"{rel}: referenced local image missing: {src}")
        else:
            if candidate.stat().st_size == 0:
                errors.append(f"{rel}: image file is empty: {src}")
            if candidate.suffix.lower() == ".svg":
                svg_txt = candidate.read_text(encoding="utf-8")
                if "<foreignObject" in svg_txt or "Text is not SVG" in svg_txt:
                    errors.append(f"{rel}: SVG contains foreignObject or draw.io warning: {src}")

    # 8. Service-specific completeness checks
    links = re.findall(r"\[[^\]]+\]\((https?://[^)]+)\)", prose)
    aws_links = [u for u in links if "amazon.com" in u or "aws" in u.lower()]
    if is_service:
        if len(body.strip()) < 1200:
            errors.append(f"{rel}: service chapter suspiciously short ({len(body)} chars)")
        if "基础概念" not in prose:
            errors.append(f"{rel}: missing '基础概念' section")
        if not ("实战技巧" in prose or "最佳实践" in prose):
            errors.append(f"{rel}: missing '实战技巧/最佳实践' section")
        if not ("坑点" in prose or "限制" in prose):
            errors.append(f"{rel}: missing '坑点/限制' section")
        if "应用示例" not in prose:
            errors.append(f"{rel}: missing required '应用示例' section")
        if len(aws_links) == 0:
            errors.append(f"{rel}: missing official AWS documentation links")

    return {"links": len(links), "aws_links": len(aws_links), "chars": len(body)}


def main() -> None:
    errors: list[str] = []
    warnings: list[str] = []

    # Check root _index.md and covers
    for req in ("_index.md", "cover.png", "back-cover.png", "drawio/diagrams.json"):
        if not (ROOT / req).is_file():
            errors.append(f"Missing required root file: {req}")

    # Verify all 25 drawio sources & rendered SVGs
    diag_manifest = json.loads((ROOT / "drawio/diagrams.json").read_text(encoding="utf-8"))
    for item in diag_manifest["diagrams"]:
        if not (ROOT / "drawio" / item["source"]).is_file():
            errors.append(f"Missing drawio source: drawio/{item['source']}")
        for out in item["outputs"]:
            p = ROOT / out
            if not p.is_file():
                errors.append(f"Missing rendered SVG: {out}")
            else:
                txt = p.read_text(encoding="utf-8")
                if "<foreignObject" in txt or "Text is not SVG" in txt:
                    errors.append(f"Unclean SVG: {out}")

    total_chars = 0
    total_links = 0
    total_aws_links = 0

    assert len(EXPECTED_SERVICE_FILES) == 50, f"Expected 50 services, got {len(EXPECTED_SERVICE_FILES)}"

    for rel in EXPECTED_TOP_CHAPTERS:
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"Missing chapter file: {rel}")
            continue
        st = check_markdown_file(p, is_service=False, errors=errors, warnings=warnings)
        total_chars += st["chars"]
        total_links += st["links"]
        total_aws_links += st["aws_links"]

    for rel in EXPECTED_SERVICE_FILES:
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"Missing service file: {rel}")
            continue
        st = check_markdown_file(p, is_service=True, errors=errors, warnings=warnings)
        total_chars += st["chars"]
        total_links += st["links"]
        total_aws_links += st["aws_links"]

    # Check Chapter 13 embeds all 6 progressive stages
    ch13 = ROOT / "13-architecture-evolution/index.md"
    if ch13.is_file():
        ch13_txt = ch13.read_text(encoding="utf-8")
        for stage in (
            "stage-1-single-node.svg",
            "stage-2-db-separation.svg",
            "stage-3-alb-cdn-asg.svg",
            "stage-4-cache-waf-ha.svg",
            "stage-5-observability-iac.svg",
            "stage-6-async-workers.svg",
        ):
            if stage not in ch13_txt:
                errors.append(f"13-architecture-evolution/index.md missing diagram reference: {stage}")

    # Optional EPUB3 post-build integrity check if dist/aws-cookbook.epub exists
    epub_path = ROOT / "dist/aws-cookbook.epub"
    if epub_path.is_file():
        with zipfile.ZipFile(epub_path) as zf:
            for name in sorted(zf.namelist()):
                if not name.endswith(".xhtml"):
                    continue
                html = zf.read(name).decode("utf-8", errors="ignore")
                cleaned = re.sub(r"<pre\b.*?</pre>|<code\b.*?</code>", "", html, flags=re.S)
                text = re.sub(r"<[^>]+>", "", cleaned)
                for line in text.splitlines():
                    if "**" in line:
                        errors.append(f"EPUB {name} contains unparsed '**': {line.strip()[:90]}")

    print("=" * 64)
    print(f"Chapters verified : {len(EXPECTED_TOP_CHAPTERS)} top chapters + {len(EXPECTED_SERVICE_FILES)} services = {len(EXPECTED_TOP_CHAPTERS) + len(EXPECTED_SERVICE_FILES)} files")
    print(f"Diagrams verified : {len(diag_manifest['diagrams'])} .drawio sources & pure-vector .svg outputs")
    print(f"Total body size   : {total_chars:,} chars")
    print(f"Total links       : {total_links} external links ({total_aws_links} AWS official links)")
    print(f"Warnings          : {len(warnings)}")
    print(f"Errors            : {len(errors)}")
    print("=" * 64)

    for w in warnings[:30]:
        print(f"WARN : {w}")
    for e in errors[:60]:
        print(f"ERROR: {e}")

    if errors:
        sys.exit(1)
    print("ALL VERIFICATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
