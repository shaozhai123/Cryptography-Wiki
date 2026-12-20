#!/usr/bin/env python3
"""Generate a MkDocs-compatible source tree from the Obsidian vault."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.check_site import base_path_from_site_url, check_site
from tools.obsidian_compat import (
    ConversionError,
    ConversionStats,
    LinkResolver,
    Target,
    collect_headings,
    convert_markdown,
    is_within,
    output_path_for,
    relative_posix,
    source_files,
)


BUILD_ROOT = REPO_ROOT / "build"
STAGING_ROOT = BUILD_ROOT / "mkdocs-src"
RUNTIME_TMP_ROOT = BUILD_ROOT / "mkdocs-tmp"
SITE_ROOT = REPO_ROOT / "site"
SITE_ASSETS = REPO_ROOT / "tools" / "site_assets"


def remove_generated_directory(path: Path) -> None:
    resolved = path.resolve()
    if not is_within(resolved, REPO_ROOT):
        raise RuntimeError(f"refusing to remove outside repository: {resolved}")
    allowed = {
        (BUILD_ROOT / "mkdocs-src").resolve(),
        (BUILD_ROOT / "mkdocs-tmp").resolve(),
        (REPO_ROOT / "site").resolve(),
    }
    if resolved not in allowed:
        raise RuntimeError(f"refusing to remove unexpected path: {resolved}")
    if resolved.exists():
        shutil.rmtree(resolved)


def copy_attachments() -> int:
    source = REPO_ROOT / "91-附件"
    destination = STAGING_ROOT / "91-附件"
    copied = 0
    if not source.is_dir():
        return copied
    for path in sorted(source.rglob("*")):
        if not path.is_file() or path.suffix.casefold() == ".md":
            continue
        relative = path.relative_to(source)
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1
    return copied


def copy_site_assets() -> int:
    copied = 0
    if not SITE_ASSETS.is_dir():
        return copied
    for path in sorted(SITE_ASSETS.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(SITE_ASSETS)
        target = STAGING_ROOT / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        copied += 1
    return copied


def generate_staging_source() -> ConversionStats:
    remove_generated_directory(STAGING_ROOT)
    STAGING_ROOT.mkdir(parents=True, exist_ok=True)

    markdown_paths = source_files(REPO_ROOT)
    targets: list[Target] = []
    headings: dict[str, list[str]] = {}
    source_texts: dict[str, str] = {}

    for path in markdown_paths:
        source = relative_posix(path, REPO_ROOT)
        output = output_path_for(source)
        targets.append(Target(source=source, output=output, is_markdown=True))
        text = path.read_text(encoding="utf-8")
        source_texts[source] = text
        headings[source] = collect_headings(text)

    attachment_root = REPO_ROOT / "91-附件"
    if attachment_root.is_dir():
        for path in sorted(attachment_root.rglob("*")):
            if not path.is_file() or path.suffix.casefold() == ".md":
                continue
            relative = relative_posix(path, REPO_ROOT)
            targets.append(
                Target(source=relative, output=relative, is_markdown=False)
            )

    resolver = LinkResolver(targets, headings)
    stats = ConversionStats()

    for path in markdown_paths:
        source = relative_posix(path, REPO_ROOT)
        output = STAGING_ROOT / output_path_for(source)
        output.parent.mkdir(parents=True, exist_ok=True)
        converted = convert_markdown(
            source_texts[source],
            source,
            resolver,
            stats,
        )
        output.write_text(converted, encoding="utf-8", newline="\n")
        stats.markdown_files += 1

    copy_attachments()
    copy_site_assets()
    return stats


def flatten_nav(items: list[object]) -> list[str]:
    paths: list[str] = []
    for item in items:
        if isinstance(item, str):
            paths.append(item)
        elif isinstance(item, dict):
            for value in item.values():
                if isinstance(value, str):
                    paths.append(value)
                elif isinstance(value, list):
                    paths.extend(flatten_nav(value))
    return paths


def check_nav_coverage() -> list[str]:
    from mkdocs.config import load_config

    config = load_config(config_file=str(REPO_ROOT / "mkdocs.yml"))
    nav_paths = flatten_nav(config.get("nav") or [])
    nav_set = set(nav_paths)
    expected = {
        output_path_for(relative_posix(path, REPO_ROOT))
        for path in source_files(REPO_ROOT)
    }
    errors: list[str] = []
    missing = sorted(expected - nav_set)
    extra = sorted(nav_set - expected)
    duplicates = sorted(
        path for path in nav_set if nav_paths.count(path) > 1
    )
    if missing:
        errors.append("pages missing from nav: " + ", ".join(missing))
    if extra:
        errors.append("nav references missing pages: " + ", ".join(extra))
    if duplicates:
        errors.append("duplicate nav entries: " + ", ".join(duplicates))
    if not errors:
        print(f"Navigation coverage: PASS ({len(expected)}/{len(expected)} pages)")
    return errors


def current_site_base_path() -> str:
    site_url = os.environ.get("SITE_URL", "http://127.0.0.1:8000/")
    return base_path_from_site_url(site_url)


def run_mkdocs(arguments: list[str]) -> int:
    command = [
        sys.executable,
        "-m",
        "mkdocs",
        *arguments,
        "-f",
        str(REPO_ROOT / "mkdocs.yml"),
    ]
    printable = " ".join(command)
    print(f"$ {printable}", flush=True)
    remove_generated_directory(RUNTIME_TMP_ROOT)
    RUNTIME_TMP_ROOT.mkdir(parents=True, exist_ok=True)
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    environment["PYTHONIOENCODING"] = "utf-8"
    environment["NO_MKDOCS_2_WARNING"] = "1"
    environment["TMP"] = str(RUNTIME_TMP_ROOT)
    environment["TEMP"] = str(RUNTIME_TMP_ROOT)
    environment["TMPDIR"] = str(RUNTIME_TMP_ROOT)
    try:
        completed = subprocess.run(
            command,
            cwd=REPO_ROOT,
            env=environment,
            check=False,
        )
        return completed.returncode
    finally:
        remove_generated_directory(RUNTIME_TMP_ROOT)


def build(strict: bool, keep_staging: bool) -> int:
    try:
        stats = generate_staging_source()
    except ConversionError as error:
        print(f"CONVERSION ERROR: {error}", file=sys.stderr)
        return 1

    print(
        "Converted: "
        f"{stats.markdown_files} Markdown files, "
        f"{stats.wiki_links} WikiLinks, "
        f"{stats.embeds} embeds, "
        f"{stats.callouts} callouts"
    )
    nav_errors = check_nav_coverage()
    if nav_errors:
        for error in nav_errors:
            print(f"NAV ERROR: {error}", file=sys.stderr)
        remove_generated_directory(STAGING_ROOT)
        return 1

    try:
        remove_generated_directory(SITE_ROOT)
        arguments = ["build", "--clean"]
        if strict:
            arguments.append("--strict")
        exit_code = run_mkdocs(arguments)
        if exit_code != 0:
            return exit_code

        (SITE_ROOT / ".nojekyll").write_text("", encoding="utf-8")
        result = check_site(SITE_ROOT, current_site_base_path())
        print(f"HTML pages: {result.html_pages}")
        print(f"Internal targets checked: {result.internal_targets}")
        print(f"Anchor checks: {result.anchors}")
        print(f"Broken internal links: {len(result.broken)}")
        if result.broken:
            for item in result.broken:
                print(f"FAIL | {item}")
            return 1
        print("Site build and internal link check: PASS")
        return 0
    finally:
        if not keep_staging:
            remove_generated_directory(STAGING_ROOT)


def serve(strict: bool, dev_addr: str) -> int:
    try:
        stats = generate_staging_source()
    except ConversionError as error:
        print(f"CONVERSION ERROR: {error}", file=sys.stderr)
        return 1
    print(
        "Converted: "
        f"{stats.markdown_files} Markdown files, "
        f"{stats.wiki_links} WikiLinks, "
        f"{stats.embeds} embeds, "
        f"{stats.callouts} callouts"
    )
    nav_errors = check_nav_coverage()
    if nav_errors:
        for error in nav_errors:
            print(f"NAV ERROR: {error}", file=sys.stderr)
        remove_generated_directory(STAGING_ROOT)
        return 1
    arguments = ["serve", "--dev-addr", dev_addr]
    if strict:
        arguments.append("--strict")
    try:
        return run_mkdocs(arguments)
    finally:
        remove_generated_directory(STAGING_ROOT)


def check() -> int:
    result = check_site(SITE_ROOT, current_site_base_path())
    print(f"HTML pages: {result.html_pages}")
    print(f"Internal targets checked: {result.internal_targets}")
    print(f"Anchor checks: {result.anchors}")
    print(f"Broken internal links: {len(result.broken)}")
    for item in result.broken:
        print(f"FAIL | {item}")
    return 1 if result.broken else 0


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Build or serve the Cryptography Wiki MkDocs site."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser("build")
    build_parser.add_argument("--no-strict", action="store_true")
    build_parser.add_argument("--keep-staging", action="store_true")

    serve_parser = subparsers.add_parser("serve")
    serve_parser.add_argument("--no-strict", action="store_true")
    serve_parser.add_argument("--dev-addr", default="127.0.0.1:8000")

    subparsers.add_parser("check")
    args = parser.parse_args()

    if args.command == "build":
        return build(
            strict=not args.no_strict,
            keep_staging=args.keep_staging,
        )
    if args.command == "serve":
        return serve(
            strict=not args.no_strict,
            dev_addr=args.dev_addr,
        )
    if args.command == "check":
        return check()
    parser.error(f"unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
