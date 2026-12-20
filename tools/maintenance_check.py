#!/usr/bin/env python3
"""Repository-wide maintenance checks and evidence-based quality scoring.

The quality score is a maintenance indicator, not a semantic proof of
technical correctness and not a substitute for independent review.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import ssl
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import yaml


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.obsidian_compat import (  # noqa: E402
    LinkResolver,
    Target,
    collect_headings,
    output_path_for,
    source_files,
)


IGNORED_PARTS = {
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    "build",
    "site",
    "venv",
}
CONTENT_TYPES = {
    "knowledge",
    "module",
    "code-experiment",
    "algorithm-experiment",
    "framework",
    "roadmap",
}
AUTHORITATIVE_HOSTS = {
    "csrc.nist.gov",
    "nvlpubs.nist.gov",
    "doi.org",
    "link.springer.com",
    "www.rfc-editor.org",
    "datatracker.ietf.org",
    "shoup.net",
    "toc.cryptobook.us",
    "crypto.stanford.edu",
    "eprint.iacr.org",
    "www.iacr.org",
    "cambridge.org",
    "www.cambridge.org",
}
ROOT_SUPPORT_FILES = {
    "README.md",
    "CONTRIBUTING.md",
    "MAINTENANCE.md",
    "ROADMAP.md",
    "CHANGELOG.md",
}


@dataclass
class CheckResult:
    name: str
    ok: bool
    summary: str
    details: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class PageScore:
    path: str
    status: str
    technical: int
    sources: int
    completeness: int
    reproducibility: int | None
    links: int
    total: float
    notes: list[str] = field(default_factory=list)


def relative(path: Path) -> str:
    return path.relative_to(REPO_ROOT).as_posix()


def is_ignored(path: Path) -> bool:
    try:
        relative_parts = path.relative_to(REPO_ROOT).parts
    except ValueError:
        return True
    return any(
        part in IGNORED_PARTS or part.startswith(".lab-build-")
        for part in relative_parts
    )


def repository_markdown_files() -> list[Path]:
    return sorted(
        path
        for path in REPO_ROOT.rglob("*.md")
        if not is_ignored(path)
    )


def vault_source_paths() -> list[Path]:
    return source_files(REPO_ROOT)


def extract_frontmatter(path: Path) -> tuple[dict[str, Any], str, list[str]]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    errors: list[str] = []
    if not lines or lines[0].strip() != "---":
        return {}, text, ["missing opening frontmatter delimiter"]
    closing = next(
        (index for index in range(1, len(lines)) if lines[index].strip() == "---"),
        None,
    )
    if closing is None:
        return {}, text, ["missing closing frontmatter delimiter"]
    try:
        data = yaml.safe_load("\n".join(lines[1:closing])) or {}
    except yaml.YAMLError as error:
        return {}, text, [f"invalid YAML frontmatter: {error}"]
    if not isinstance(data, dict):
        errors.append("frontmatter must be a mapping")
        data = {}
    body = "\n".join(lines[closing + 1 :])
    return data, body, errors


def strip_code(text: str) -> str:
    text = re.sub(r"```[\s\S]*?```", "", text)
    text = re.sub(r"`[^`\r\n]*`", "", text)
    return text


def normalized_title(path: Path, body: str) -> str:
    match = re.search(r"(?m)^#\s+(.+?)\s*$", body)
    return match.group(1).strip() if match else path.stem


def extract_urls(text: str) -> set[str]:
    urls = set()
    for match in re.finditer(r"https?://[^\s<>\"')\]]+", text):
        url = match.group(0).rstrip(".,;:")
        parsed = urlparse(url)
        if parsed.hostname in {"127.0.0.1", "localhost"}:
            continue
        urls.add(url)
    return urls


def check_markdown_format() -> CheckResult:
    files = repository_markdown_files()
    vault_set = {relative(path) for path in vault_source_paths()}
    errors: list[str] = []
    warnings: list[str] = []

    for path in files:
        rel = relative(path)
        raw = path.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            errors.append(f"{rel}: UTF-8 BOM is not allowed")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as error:
            errors.append(f"{rel}: invalid UTF-8: {error}")
            continue
        if "\r\n" in text:
            errors.append(f"{rel}: CRLF line endings found; use LF")
        if not text.endswith("\n"):
            errors.append(f"{rel}: missing final newline")
        if re.search(r"(?:\n[ \t]*){3,}$", text):
            warnings.append(f"{rel}: multiple trailing blank lines")

        fence: str | None = None
        for line_number, line in enumerate(text.splitlines(), start=1):
            marker = re.match(r"^\s*(`{3,}|~{3,})", line)
            if marker:
                symbol = marker.group(1)[0]
                fence = None if fence == symbol else symbol if fence is None else fence
            if fence is None and re.search(r"[ \t]+$", line):
                errors.append(f"{rel}:{line_number}: trailing whitespace")
            if fence is None and "\t" in line:
                errors.append(f"{rel}:{line_number}: tab character outside code fence")
            if line.lstrip().startswith("|"):
                for link in re.findall(r"\[\[[^\]]+\]\]", line):
                    if re.search(r"(?<!\\)\|", link):
                        errors.append(
                            f"{rel}:{line_number}: unescaped WikiLink alias pipe in table"
                        )
        if fence is not None:
            errors.append(f"{rel}: unclosed fenced code block")

        if rel in vault_set:
            frontmatter, _, frontmatter_errors = extract_frontmatter(path)
            errors.extend(f"{rel}: {item}" for item in frontmatter_errors)
            for key in ("title", "type", "status", "created", "updated", "tags"):
                if key not in frontmatter:
                    errors.append(f"{rel}: frontmatter missing '{key}'")
            if frontmatter.get("status") == "Needs Update" and not frontmatter.get(
                "last_checked"
            ):
                warnings.append(f"{rel}: Needs Update should include last_checked")

    summary = f"{len(files)} Markdown files checked"
    return CheckResult(
        "markdown_format",
        not errors,
        summary,
        errors,
        warnings,
    )


def validate_wikilinks() -> tuple[CheckResult, dict[str, int]]:
    paths = vault_source_paths()
    texts = {relative(path): path.read_text(encoding="utf-8") for path in paths}
    targets = [
        Target(source=rel, output=output_path_for(rel), is_markdown=True)
        for rel in texts
    ]
    headings = {rel: collect_headings(text) for rel, text in texts.items()}
    resolver = LinkResolver(targets, headings)
    errors: list[str] = []
    per_file_links: dict[str, int] = {}
    link_count = 0
    anchor_count = 0

    for rel, text in texts.items():
        cleaned = strip_code(text)
        count = 0
        for match in re.finditer(r"\[\[([^\[\]\r\n]+)\]\]", cleaned):
            inside = match.group(1)
            pipe = inside.find("|")
            target_part = inside[:pipe].rstrip("\\") if pipe >= 0 else inside
            hash_index = target_part.find("#")
            target_name = (
                target_part[:hash_index].strip()
                if hash_index >= 0
                else target_part.strip()
            )
            anchor = (
                target_part[hash_index + 1 :].strip()
                if hash_index >= 0
                else ""
            )
            link_count += 1
            count += 1
            if target_name in {"README", "README.md"}:
                errors.append(f"{rel}: ambiguous bare README link")
                continue
            try:
                target = resolver.resolve(target_name, rel)
            except RuntimeError as error:
                errors.append(f"{rel}: {error}")
                continue
            if anchor:
                anchor_count += 1
                if not target.is_markdown:
                    errors.append(
                        f"{rel}: anchor used on non-Markdown target '{target_name}'"
                    )
                elif anchor not in resolver.headings.get(target.source, []):
                    errors.append(
                        f"{rel}: heading '#{anchor}' not found in {target.source}"
                    )
        per_file_links[rel] = count

    return (
        CheckResult(
            "source_internal_links",
            not errors,
            f"{link_count} WikiLinks and {anchor_count} anchors checked",
            errors,
        ),
        per_file_links,
    )


def check_standard_markdown_links() -> CheckResult:
    errors: list[str] = []
    checked = 0
    link_pattern = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")

    for path in repository_markdown_files():
        rel = relative(path)
        text = strip_code(path.read_text(encoding="utf-8"))
        for match in link_pattern.finditer(text):
            raw_target = match.group(1).strip()
            if raw_target.startswith("<") and ">" in raw_target:
                target = raw_target[1 : raw_target.find(">")]
            else:
                target = raw_target.split()[0]
            parsed = urlparse(target)
            if parsed.scheme or target.startswith("#"):
                continue
            local_path = unquote(target.split("#", 1)[0])
            if not local_path:
                continue
            checked += 1
            resolved = (path.parent / local_path).resolve()
            if not resolved.exists():
                errors.append(f"{rel}: missing local Markdown target '{target}'")

    return CheckResult(
        "standard_markdown_links",
        not errors,
        f"{checked} local Markdown links checked",
        errors,
    )


def check_completeness() -> CheckResult:
    errors: list[str] = []
    warnings: list[str] = []
    paths = vault_source_paths()

    content_dirs = [
        path
        for path in REPO_ROOT.iterdir()
        if path.is_dir()
        and len(path.name) >= 2
        and path.name[:2].isdigit()
    ]
    for content_dir in content_dirs:
        for directory in [content_dir, *content_dir.rglob("*")]:
            if directory.is_dir() and not (directory / "README.md").is_file():
                errors.append(
                    f"{relative(directory)}: directory missing README.md"
                )

    skeleton_count = 0
    for path in paths:
        rel = relative(path)
        frontmatter, body, fm_errors = extract_frontmatter(path)
        errors.extend(f"{rel}: {item}" for item in fm_errors)
        if rel.startswith("90-模板/"):
            continue
        page_type = frontmatter.get("type")
        status = frontmatter.get("status")
        headings = collect_headings(body)
        heading_text = "\n".join(headings)

        if page_type == "knowledge":
            required = (
                "中英文术语",
                "关联知识",
                "参考资料",
                "审校状态",
            )
            for item in required:
                if item not in heading_text:
                    errors.append(f"{rel}: knowledge article missing heading '{item}'")
            if "一句话定义" not in body and "定义" not in heading_text:
                errors.append(f"{rel}: knowledge article missing definition")
            if not frontmatter.get("last_checked"):
                errors.append(f"{rel}: knowledge article missing last_checked")

        module_id = str(frontmatter.get("module_id", ""))
        if page_type == "module" and module_id in {
            "01",
            "02",
            "03",
            "04",
            "05",
            "06",
            "07",
            "08",
        }:
            if status == "skeleton":
                skeleton_count += 1
                continue
            required_modules = (
                "模块介绍",
                "知识地图",
                "学习顺序",
                "核心概念索引",
                "重要算法索引",
                "参考教材",
                "权威资料来源",
            )
            for item in required_modules:
                if item not in heading_text:
                    errors.append(f"{rel}: module README missing section '{item}'")

        if page_type == "code-experiment":
            for phrase in (
                "实验目的",
                "输入",
                "输出",
                "运行方式",
                "测试用例",
                "代码分级",
            ):
                if phrase not in body:
                    errors.append(f"{rel}: code experiment missing '{phrase}'")

        if page_type == "algorithm-experiment":
            for phrase in ("执行命令", "实际结果", "结论", "验收"):
                if phrase not in body and phrase not in heading_text:
                    errors.append(f"{rel}: experiment note missing '{phrase}'")

    if skeleton_count:
        warnings.append(
            f"{skeleton_count} module README files remain structural stubs and score low by design"
        )

    return CheckResult(
        "document_completeness",
        not errors,
        f"{len(paths)} Vault documents checked; {skeleton_count} skeleton modules",
        errors,
        warnings,
    )


def run_command(
    command: list[str],
    cwd: Path,
) -> tuple[int, str]:
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    environment["PYTHONIOENCODING"] = "utf-8"
    completed = subprocess.run(
        command,
        cwd=cwd,
        env=environment,
        text=True,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    return completed.returncode, completed.stdout


def check_code_tests() -> CheckResult:
    lab = REPO_ROOT / "09-实验与代码" / "代码实验"
    runner = lab / "lab_runner.py"
    output_lines: list[str] = []
    errors: list[str] = []
    for command in (
        [sys.executable, str(runner), "validate"],
        [sys.executable, str(runner), "test-all"],
    ):
        code, output = run_command(command, lab)
        output_lines.extend(line for line in output.splitlines() if line.strip())
        if code != 0:
            errors.append(
                f"command failed ({code}): {' '.join(command)}\n{output}"
            )
    summary = next(
        (line for line in reversed(output_lines) if "All experiment tests" in line),
        "experiment runner completed",
    )
    return CheckResult("code_tests", not errors, summary, errors)


def check_site_build() -> CheckResult:
    code, output = run_command(
        [sys.executable, str(REPO_ROOT / "tools" / "build_site.py"), "build"],
        REPO_ROOT,
    )
    summary = next(
        (
            line
            for line in reversed(output.splitlines())
            if "Site build and internal link check" in line
        ),
        "MkDocs build completed",
    )
    errors = [] if code == 0 else [output]
    return CheckResult("site_build_and_html_links", not errors, summary, errors)


def check_duplicates() -> CheckResult:
    errors: list[str] = []
    warnings: list[str] = []
    all_files = [
        path
        for path in REPO_ROOT.rglob("*")
        if path.is_file() and not is_ignored(path)
    ]
    by_hash: dict[str, list[str]] = {}
    for path in all_files:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        by_hash.setdefault(digest, []).append(relative(path))
    for paths in by_hash.values():
        if len(paths) > 1:
            errors.append("identical files: " + ", ".join(paths))

    titles: dict[str, list[str]] = {}
    paragraphs: dict[str, list[str]] = {}
    for path in vault_source_paths():
        rel = relative(path)
        frontmatter, body, _ = extract_frontmatter(path)
        if frontmatter.get("type") == "knowledge":
            title = normalized_title(path, body).casefold()
            titles.setdefault(title, []).append(rel)

        cleaned = strip_code(body)
        cleaned = re.sub(r"(?m)^#{1,6}\s+.*$", "", cleaned)
        for block in re.split(r"\n\s*\n", cleaned):
            compact = re.sub(r"\s+", " ", block).strip()
            if len(compact) < 120:
                continue
            if compact.startswith(("|", ">", "-", "*", "1.")):
                continue
            if "暂无。后续内容需核实来源后按模板补充" in compact:
                continue
            normalized = unicodedata.normalize("NFKC", compact).casefold()
            paragraphs.setdefault(normalized, []).append(rel)

    for title, paths in titles.items():
        if len(paths) > 1:
            errors.append(f"duplicate knowledge title '{title}': {', '.join(paths)}")
    for block, paths in paragraphs.items():
        unique_paths = sorted(set(paths))
        if len(unique_paths) > 1:
            preview = block[:100]
            errors.append(
                f"duplicate long paragraph in {', '.join(unique_paths)}: {preview}..."
            )

    return CheckResult(
        "duplicate_content",
        not errors,
        f"{len(by_hash)} file hashes and {len(paragraphs)} long paragraphs checked",
        errors,
        warnings,
    )


def check_terminology() -> CheckResult:
    rules_path = REPO_ROOT / "tools" / "terminology_rules.json"
    rules = json.loads(rules_path.read_text(encoding="utf-8"))
    excluded = set(rules.get("excluded_files", []))
    errors: list[str] = []
    deprecated_count = 0

    for path in vault_source_paths():
        rel = relative(path)
        if rel in excluded:
            continue
        text = strip_code(path.read_text(encoding="utf-8")).casefold()
        for term in rules["canonical_terms"]:
            for deprecated in term.get("deprecated", []):
                if deprecated.casefold() in text:
                    deprecated_count += 1
                    errors.append(
                        f"{rel}: use '{term['zh']}' instead of '{deprecated}'"
                    )

    glossary_path = REPO_ROOT / "00-项目治理" / "术语表.md"
    if not glossary_path.is_file():
        errors.append("missing terminology glossary: 00-项目治理/术语表.md")
    else:
        glossary = glossary_path.read_text(encoding="utf-8").casefold()
        for term in rules["canonical_terms"]:
            if term["zh"].casefold() not in glossary:
                errors.append(f"glossary missing Chinese term: {term['zh']}")
            if term["en"].casefold() not in glossary:
                errors.append(f"glossary missing English term: {term['en']}")

    return CheckResult(
        "terminology_consistency",
        not errors,
        f"{len(rules['canonical_terms'])} canonical terms; {deprecated_count} deprecated usages",
        errors,
    )


def check_standards() -> CheckResult:
    registry_path = REPO_ROOT / "tools" / "standards_registry.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    standards = {item["id"]: item for item in registry["standards"]}
    errors: list[str] = []
    cited: set[str] = set()
    pattern = re.compile(
        r"\b(?:FIPS[ -]?\d+|RFC[ -]?\d+|SP 800-\d+[A-Za-z0-9.-]*)\b",
        re.I,
    )

    for path in vault_source_paths():
        rel = relative(path)
        text = strip_code(path.read_text(encoding="utf-8"))
        for match in pattern.finditer(text):
            normalized = re.sub(r"\s+", " ", match.group(0).upper())
            normalized = re.sub(
                r"^(FIPS|RFC)[ -]?(\d+)$",
                r"\1 \2",
                normalized,
            )
            cited.add(normalized)
            if normalized not in standards:
                errors.append(f"{rel}: cited standard not in registry: {normalized}")

        for obsolete in registry.get("obsolete_patterns", []):
            if obsolete["pattern"].casefold() in text.casefold():
                errors.append(
                    f"{rel}: obsolete standard '{obsolete['pattern']}' found; "
                    f"use {obsolete['replacement']}"
                )

    today = date.today()
    due_for_review: list[str] = []
    for standard_id, item in standards.items():
        review_date = date.fromisoformat(item["next_review"])
        if review_date < today:
            due_for_review.append(standard_id)
            if standard_id in cited:
                errors.append(
                    f"standard {standard_id} review overdue since {review_date}"
                )
        if item["status"] != "active" and standard_id in cited:
            errors.append(
                f"cited standard {standard_id} has status '{item['status']}'"
            )

    return CheckResult(
        "standards_freshness",
        not errors,
        f"{len(cited)} standard identifiers cited; {len(due_for_review)} overdue",
        errors,
    )


def fetch_url(url: str) -> dict[str, Any]:
    headers = {
        "User-Agent": "Cryptography-Wiki-Reference-Checker/1.0",
        "Accept": "text/html,application/pdf,application/json;q=0.9,*/*;q=0.8",
    }
    context = ssl.create_default_context()

    def request(method: str) -> tuple[int, str]:
        request_headers = dict(headers)
        req = urllib.request.Request(url, headers=request_headers, method=method)
        with urllib.request.urlopen(req, timeout=15, context=context) as response:
            return response.status, response.geturl()

    last_error = ""
    for method in ("HEAD", "GET"):
        try:
            status, final_url = request(method)
            if 200 <= status < 400:
                return {
                    "url": url,
                    "status": status,
                    "classification": "ok",
                    "final_url": final_url,
                }
        except urllib.error.HTTPError as error:
            status = error.code
            last_error = f"HTTP {status}"
            if method == "HEAD":
                continue
            if status in {404, 410}:
                return {
                    "url": url,
                    "status": status,
                    "classification": "broken",
                    "final_url": url,
                }
            if status in {401, 403, 405, 429}:
                return {
                    "url": url,
                    "status": status,
                    "classification": "manual_review",
                    "final_url": url,
                }
            return {
                "url": url,
                "status": status,
                "classification": "manual_review",
                "final_url": url,
            }
        except (urllib.error.URLError, TimeoutError, ssl.SSLError) as error:
            last_error = str(error)
            continue
    return {
        "url": url,
        "status": None,
        "classification": "manual_review",
        "final_url": url,
        "error": last_error,
    }


def check_external_references() -> CheckResult:
    urls: set[str] = set()
    for path in repository_markdown_files():
        rel = relative(path)
        if rel.startswith(("tools/", ".github/")):
            continue
        urls.update(extract_urls(path.read_text(encoding="utf-8")))

    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(fetch_url, url) for url in sorted(urls)]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    results.sort(key=lambda item: item["url"])
    broken = [item for item in results if item["classification"] == "broken"]
    manual = [
        item for item in results if item["classification"] == "manual_review"
    ]
    ok = [item for item in results if item["classification"] == "ok"]
    details = [
        f"{item['url']}: HTTP {item['status']} ({item['classification']})"
        for item in broken
    ]
    warnings = [
        f"{item['url']}: {item.get('error') or 'HTTP ' + str(item['status'])} "
        "(manual review)"
        for item in manual
    ]
    return CheckResult(
        "external_references",
        not broken,
        f"{len(ok)} reachable, {len(manual)} manual review, {len(broken)} broken",
        details,
        warnings,
    )


def compute_quality_scores(
    per_file_links: dict[str, int],
) -> tuple[list[PageScore], list[str]]:
    scores: list[PageScore] = []
    gate_errors: list[str] = []

    for path in vault_source_paths():
        rel = relative(path)
        if rel.startswith("90-模板/"):
            continue
        frontmatter, body, _ = extract_frontmatter(path)
        page_type = frontmatter.get("type")
        module_id = str(frontmatter.get("module_id", ""))
        if page_type not in CONTENT_TYPES:
            continue
        if page_type == "module" and module_id not in {
            "01",
            "02",
            "03",
            "04",
            "05",
            "06",
            "07",
            "08",
        }:
            continue
        status = str(frontmatter.get("status", "unknown"))
        headings = collect_headings(body)
        heading_text = "\n".join(headings)
        notes: list[str] = []

        technical_by_status = {
            "Verified": 20,
            "Reviewed": 14,
            "Draft": 8,
            "skeleton": 4,
            "Needs Update": 4,
        }
        technical = technical_by_status.get(status, 0)
        if status == "Verified" and not re.search(
            r"验证|测试|PASS|Verified", body, re.I
        ):
            technical = min(technical, 12)
            notes.append("Verified status lacks visible verification evidence")

        source_urls = extract_urls(str(frontmatter.get("sources", "")))
        source_urls.update(extract_urls(body))
        authoritative_count = 0
        for url in source_urls:
            host = (urlparse(url).hostname or "").casefold()
            if any(
                host == allowed or host.endswith("." + allowed)
                for allowed in AUTHORITATIVE_HOSTS
            ):
                authoritative_count += 1
        if authoritative_count >= 2:
            source_score = 20
        elif authoritative_count == 1:
            source_score = 14
        elif source_urls:
            source_score = 8
        elif re.search(r"FIPS 197|RFC 8017", body):
            source_score = 14
        elif page_type in {
            "framework",
            "roadmap",
            "code-experiment",
            "algorithm-experiment",
        } and re.search(r"验证|测试|PASS|状态|运行", body):
            source_score = 14
        else:
            source_score = 0

        completeness_items = [
            bool(frontmatter.get("title")),
            bool(re.search(r"定义|模块定位|用途|目标", body)),
            bool(
                re.search(
                    r"中英文术语|收录范围|实验目的|当前基线|目录结构", body
                )
            ),
            bool(headings),
            bool(re.search(r"关联知识|参考资料|权威资料来源|返回|理论文章", body)),
        ]
        completeness = sum(4 for item in completeness_items if item)

        is_code = page_type in {"code-experiment", "algorithm-experiment"}
        has_verification = "验证命令" in body and (
            "PASS" in body or "实际结果" in body
        )
        reproducibility: int | None = None
        if is_code or has_verification:
            reproducibility = 0
            if status == "Verified":
                reproducibility += 8
            if re.search(r"py -3|python|g\+\+|执行命令|运行命令", body, re.I):
                reproducibility += 4
            if re.search(r"PASS|通过|实测结果|实际结果", body):
                reproducibility += 4
            if re.search(r"\[\[[^\]]*(?:代码实验|算法实验|FRAMEWORK)", body):
                reproducibility += 4

        file_link_count = per_file_links.get(rel, 0)
        link_score = 20 if file_link_count > 0 else 0

        dimensions: list[int] = [
            technical,
            source_score,
            completeness,
            link_score,
        ]
        maxima = 80
        if reproducibility is not None:
            dimensions.append(reproducibility)
            maxima += 20
        total = round(sum(dimensions) / maxima * 100, 1)

        if status in {"Reviewed", "Verified"} and total < 80:
            gate_errors.append(
                f"{rel}: status {status} requires quality score >= 80, got {total}"
            )

        scores.append(
            PageScore(
                path=rel,
                status=status,
                technical=technical,
                sources=source_score,
                completeness=completeness,
                reproducibility=reproducibility,
                links=link_score,
                total=total,
                notes=notes,
            )
        )

    return scores, gate_errors


def grade(score: float) -> str:
    if score >= 90:
        return "A"
    if score >= 75:
        return "B"
    if score >= 60:
        return "C"
    return "D"


def write_report(
    path: Path,
    checks: list[CheckResult],
    scores: list[PageScore],
    gate_errors: list[str],
    mode: str,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")
    lines = [
        "# Cryptography Wiki Maintenance Report",
        "",
        f"- Generated: `{timestamp}`",
        f"- Mode: `{mode}`",
        f"- Checks: `{sum(item.ok for item in checks)}/{len(checks)} passed`",
        f"- Quality gate errors: `{len(gate_errors)}`",
        "",
        "> This score measures maintenance evidence and structural completeness.",
        "> It does not prove semantic technical correctness and is not an AI review.",
        "",
        "## Checks",
        "",
        "| Check | Result | Summary |",
        "|:---|:---|:---|",
    ]
    for check in checks:
        result = "PASS" if check.ok else "FAIL"
        lines.append(f"| {check.name} | {result} | {check.summary} |")

    for check in checks:
        if check.details or check.warnings:
            lines.extend(["", f"### {check.name}", ""])
            for item in check.details:
                lines.append(f"- FAIL: {item}")
            for item in check.warnings:
                lines.append(f"- WARN: {item}")

    if gate_errors:
        lines.extend(["", "## Quality Gate Errors", ""])
        lines.extend(f"- {item}" for item in gate_errors)

    lines.extend(
        [
            "",
            "## Quality Scores",
            "",
            "| Score | Grade | Status | Technical | Sources | Complete | Repro | Links | Path |",
            "|---:|:---:|:---:|---:|---:|---:|---:|---:|:---|",
        ]
    )
    for score in sorted(scores, key=lambda item: (item.total, item.path)):
        repro = "N/A" if score.reproducibility is None else str(score.reproducibility)
        lines.append(
            f"| {score.total} | {grade(score.total)} | {score.status} | "
            f"{score.technical} | {score.sources} | {score.completeness} | "
            f"{repro} | {score.links} | `{score.path}` |"
        )
        for note in score.notes:
            lines.append(f"|  |  |  |  |  |  |  |  | NOTE: {note} |")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Run repository maintenance checks and quality scoring."
    )
    parser.add_argument(
        "--mode",
        choices=("local", "ci", "scheduled"),
        default="local",
    )
    parser.add_argument("--check-external", action="store_true")
    parser.add_argument("--skip-code-tests", action="store_true")
    parser.add_argument("--skip-site-build", action="store_true")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    checks: list[CheckResult] = []
    markdown = check_markdown_format()
    checks.append(markdown)
    wikilinks, per_file_links = validate_wikilinks()
    checks.append(wikilinks)
    checks.append(check_standard_markdown_links())
    checks.append(check_completeness())
    if not args.skip_code_tests:
        checks.append(check_code_tests())
    if not args.skip_site_build:
        checks.append(check_site_build())
    checks.append(check_duplicates())
    checks.append(check_terminology())
    checks.append(check_standards())
    if args.check_external or args.mode == "scheduled":
        checks.append(check_external_references())

    scores, gate_errors = compute_quality_scores(per_file_links)
    report_path = args.report
    if report_path is not None and not report_path.is_absolute():
        report_path = REPO_ROOT / report_path
    if report_path is not None:
        write_report(report_path, checks, scores, gate_errors, args.mode)

    print("Cryptography Wiki maintenance checks")
    for check in checks:
        label = "PASS" if check.ok else "FAIL"
        print(f"{label} | {check.name}: {check.summary}")
        for item in check.details[:5]:
            print(f"  FAIL: {item}")
        for item in check.warnings[:5]:
            print(f"  WARN: {item}")
    if len(scores) > 0:
        average = round(sum(item.total for item in scores) / len(scores), 1)
        print(f"Quality score: {len(scores)} pages, average {average}/100")
        for item in sorted(scores, key=lambda score: (score.total, score.path))[:5]:
            print(
                f"  LOW {item.total:5.1f} {grade(item.total)} "
                f"{item.status:11} {item.path}"
            )
    print(f"Quality gate errors: {len(gate_errors)}")
    if gate_errors:
        for item in gate_errors:
            print(f"FAIL: {item}")
    if report_path is not None:
        print(f"Report: {report_path}")

    failed = any(not check.ok for check in checks) or bool(gate_errors)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

