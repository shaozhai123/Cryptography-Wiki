"""Check internal links and anchors in the generated MkDocs HTML site."""

from __future__ import annotations

import argparse
import os
import posixpath
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


EXTERNAL_SCHEMES = {
    "data",
    "http",
    "https",
    "javascript",
    "mailto",
    "tel",
}


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()
        self.references: list[str] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        del tag
        for name, value in attrs:
            if value is None:
                continue
            if name in {"id", "name"}:
                self.ids.add(unquote(value))
            if name in {"href", "src"}:
                self.references.append(value)


@dataclass
class CheckResult:
    html_pages: int
    references: int
    internal_targets: int
    anchors: int
    broken: list[str]


def parse_html(path: Path) -> PageParser:
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def resolve_target(
    site_root: Path,
    current_file: Path,
    path_part: str,
    base_path: str = "/",
) -> tuple[Path | None, bool]:
    if path_part.startswith("/"):
        if base_path != "/":
            stripped_base = base_path.rstrip("/")
            if path_part == stripped_base:
                relative = ""
            elif path_part.startswith(base_path):
                relative = path_part[len(base_path) :]
            else:
                return None, False
        else:
            relative = path_part.lstrip("/")
        candidate = site_root / relative
    elif path_part == "":
        return current_file, False
    else:
        current_url_dir = (
            "/"
            + current_file.parent.relative_to(site_root).as_posix()
            + "/"
        )
        joined = posixpath.normpath(posixpath.join(current_url_dir, path_part))
        candidate = site_root / joined.lstrip("/")

    if candidate.is_dir():
        candidate = candidate / "index.html"
    elif not candidate.exists() and candidate.suffix == "":
        index_candidate = candidate / "index.html"
        if index_candidate.exists():
            candidate = index_candidate
    return candidate if candidate.exists() else None, candidate.suffix == ".html"


def normalize_base_path(value: str) -> str:
    if not value:
        return "/"
    normalized = "/" + value.strip("/")
    return normalized + "/" if normalized != "/" else "/"


def base_path_from_site_url(value: str) -> str:
    return normalize_base_path(urlsplit(value).path)


def check_site(site_root: Path, base_path: str = "/") -> CheckResult:
    base_path = normalize_base_path(base_path)
    html_files = sorted(site_root.rglob("*.html"))
    parsed = {path: parse_html(path) for path in html_files}
    references = 0
    internal_targets = 0
    anchors = 0
    broken: list[str] = []

    for current_file, parser in parsed.items():
        relative_page = current_file.relative_to(site_root).as_posix()
        for raw_reference in parser.references:
            references += 1
            split = urlsplit(raw_reference)
            if split.scheme in EXTERNAL_SCHEMES or raw_reference.startswith("//"):
                continue
            if raw_reference.startswith("#"):
                anchor = unquote(split.fragment)
                anchors += 1
                if anchor and anchor not in parser.ids:
                    broken.append(
                        f"{relative_page}: missing anchor #{anchor}"
                    )
                continue

            path_part = unquote(split.path)
            target, is_html = resolve_target(
                site_root,
                current_file,
                path_part,
                base_path,
            )
            internal_targets += 1
            if target is None:
                broken.append(
                    f"{relative_page}: missing target {raw_reference}"
                )
                continue
            if split.fragment and is_html:
                anchor = unquote(split.fragment)
                anchors += 1
                target_parser = parsed.get(target)
                if target_parser is None:
                    target_parser = parse_html(target)
                    parsed[target] = target_parser
                if anchor not in target_parser.ids:
                    broken.append(
                        f"{relative_page}: missing anchor "
                        f"{raw_reference}"
                    )

    return CheckResult(
        html_pages=len(html_files),
        references=references,
        internal_targets=internal_targets,
        anchors=anchors,
        broken=broken,
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check internal links in a generated MkDocs site."
    )
    parser.add_argument("site", type=Path)
    parser.add_argument(
        "--base-path",
        default=base_path_from_site_url(
            os.environ.get("SITE_URL", "http://127.0.0.1:8000/")
        ),
    )
    args = parser.parse_args()
    site_root = args.site.resolve()
    if not site_root.is_dir():
        parser.error(f"site directory does not exist: {site_root}")

    result = check_site(site_root, args.base_path)
    print(f"HTML pages: {result.html_pages}")
    print(f"HTML references: {result.references}")
    print(f"Internal targets checked: {result.internal_targets}")
    print(f"Anchor checks: {result.anchors}")
    print(f"Broken internal links: {len(result.broken)}")
    for item in result.broken:
        print(f"FAIL | {item}")
    return 1 if result.broken else 0


if __name__ == "__main__":
    raise SystemExit(main())
