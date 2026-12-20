"""Convert Obsidian Markdown syntax without changing the source vault."""

from __future__ import annotations

import posixpath
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote

from tools.mkdocs_slug import slugify


OUTPUT_OVERRIDES = {
    "Home.md": "index.md",
    "Index.md": "knowledge-index.md",
}
IMAGE_SUFFIXES = {
    ".avif",
    ".gif",
    ".jpeg",
    ".jpg",
    ".png",
    ".svg",
    ".webp",
}
CALLOUT_TYPES = {
    "abstract": "abstract",
    "attention": "warning",
    "bug": "bug",
    "caution": "warning",
    "check": "success",
    "cite": "quote",
    "danger": "danger",
    "error": "danger",
    "example": "example",
    "fail": "failure",
    "failure": "failure",
    "help": "question",
    "hint": "tip",
    "info": "info",
    "missing": "failure",
    "note": "note",
    "question": "question",
    "quote": "quote",
    "success": "success",
    "summary": "abstract",
    "tip": "tip",
    "todo": "info",
    "warning": "warning",
}


class ConversionError(RuntimeError):
    """Raised when an Obsidian link cannot be converted safely."""


@dataclass
class Target:
    source: str
    output: str
    is_markdown: bool


@dataclass
class ConversionStats:
    markdown_files: int = 0
    callouts: int = 0
    embeds: int = 0
    wiki_links: int = 0


class LinkResolver:
    def __init__(
        self,
        targets: Iterable[Target],
        headings: dict[str, list[str]],
    ) -> None:
        self.targets = list(targets)
        self.headings = headings
        self.exact: dict[str, Target] = {}
        self.by_basename: dict[str, list[Target]] = {}

        for target in self.targets:
            keys = {
                target.source.casefold(),
                target.output.casefold(),
            }
            if target.is_markdown:
                keys.add(re.sub(r"\.md$", "", target.source, flags=re.I).casefold())
                keys.add(re.sub(r"\.md$", "", target.output, flags=re.I).casefold())
            for key in keys:
                self.exact[key] = target

            basename = posixpath.basename(target.source)
            stem = re.sub(r"\.[^.]+$", "", basename)
            for key in {basename.casefold(), stem.casefold()}:
                self.by_basename.setdefault(key, []).append(target)

    def resolve(self, name: str, current_source: str) -> Target:
        normalized = (
            unquote(name)
            .strip()
            .lstrip("/")
            .replace("\\", "/")
            .casefold()
        )
        if not normalized:
            return self._find_by_source(current_source)

        candidates = [normalized]
        if not normalized.endswith(".md"):
            candidates.append(normalized + ".md")

        for candidate in candidates:
            target = self.exact.get(candidate)
            if target is not None:
                return target

        basename = posixpath.basename(normalized)
        matches = self.by_basename.get(basename, [])
        unique = {match.source: match for match in matches}
        if len(unique) == 1:
            return next(iter(unique.values()))
        if len(unique) > 1:
            choices = ", ".join(sorted(unique))
            raise ConversionError(
                f"ambiguous WikiLink target '{name}' in {current_source}: "
                f"{choices}"
            )
        raise ConversionError(
            f"WikiLink target '{name}' not found from {current_source}"
        )

    def _find_by_source(self, source: str) -> Target:
        for target in self.targets:
            if target.source == source:
                return target
        raise ConversionError(f"current page not found in target map: {source}")


def source_files(vault_root: Path) -> list[Path]:
    excluded_parts = {
        ".git",
        ".github",
        ".venv",
        "__pycache__",
        "build",
        "node_modules",
        "site",
        "tools",
        "venv",
    }
    markdown: list[Path] = []
    excluded_root_files = {
        "README.md",
        "CONTRIBUTING.md",
        "MAINTENANCE.md",
        "ROADMAP.md",
        "CHANGELOG.md",
        "CODE_OF_CONDUCT.md",
        "SECURITY.md",
    }
    for path in vault_root.rglob("*.md"):
        relative = path.relative_to(vault_root)
        if (
            len(relative.parts) == 1
            and relative.name in excluded_root_files
        ):
            continue
        if any(
            part in excluded_parts
            or part.startswith(".lab-build-")
            for part in relative.parts
        ):
            continue
        markdown.append(path)
    return sorted(markdown)


def relative_posix(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def output_path_for(source: str) -> str:
    return OUTPUT_OVERRIDES.get(source, source)


def collect_headings(text: str) -> list[str]:
    headings: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            symbol = marker.group(1)[0]
            fence = None if fence == symbol else symbol if fence is None else fence
            continue
        if fence is not None:
            continue
        match = re.match(r"^#{1,6}\s+(.+?)\s*$", line)
        if match:
            heading = re.sub(r"\s+#+\s*$", "", match.group(1)).strip()
            headings.append(heading)
    return headings


def split_wikilink(inside: str) -> tuple[str, str]:
    pipe_index = inside.find("|")
    if pipe_index >= 0:
        target_part = inside[:pipe_index].rstrip("\\")
        alias = inside[pipe_index + 1 :].strip()
    else:
        target_part = inside
        alias = ""
    return target_part, alias


def split_anchor(target: str) -> tuple[str, str]:
    hash_index = target.find("#")
    if hash_index >= 0:
        return target[:hash_index].strip(), target[hash_index + 1 :].strip()
    return target.strip(), ""


def escape_destination(destination: str) -> str:
    if any(character in destination for character in " ()<>"):
        return f"<{destination}>"
    return destination


def default_label(target: Target, source_name: str) -> str:
    if source_name in {"Home.md", "Home"}:
        return "首页"
    if source_name in {"Index.md", "Index"}:
        return "知识体系导航"
    basename = posixpath.basename(target.source)
    stem = re.sub(r"\.[^.]+$", "", basename)
    if stem.casefold() == "readme":
        return posixpath.basename(posixpath.dirname(target.source)) or "首页"
    return stem


def build_markdown_destination(
    current_output: str,
    target_output: str,
    anchor: str,
) -> str:
    current_dir = posixpath.dirname(current_output) or "."
    if target_output == current_output:
        destination = ""
    else:
        destination = posixpath.relpath(target_output, start=current_dir)
    if anchor:
        destination += "#" + slugify(anchor)
    return destination


def convert_wikilinks_in_segment(
    segment: str,
    current_source: str,
    current_output: str,
    resolver: LinkResolver,
    stats: ConversionStats,
) -> str:
    pattern = re.compile(r"(!?)\[\[([^\[\]\r\n]+)\]\]")

    def replace(match: re.Match[str]) -> str:
        embedded = match.group(1) == "!"
        inside = match.group(2)
        target_part, alias = split_wikilink(inside)
        target_name, anchor = split_anchor(target_part)
        target = resolver.resolve(target_name, current_source)
        alias = alias.replace("\\|", "|").strip()

        if embedded:
            stats.embeds += 1
            if target.is_markdown:
                raise ConversionError(
                    f"note embeds are not enabled: '{inside}' in {current_source}"
                )
            destination = build_markdown_destination(
                current_output,
                target.output,
                anchor,
            )
            label = alias or posixpath.basename(target.source)
            suffix = Path(target.source).suffix.casefold()
            prefix = "!" if suffix in IMAGE_SUFFIXES else ""
            return f"{prefix}[{label}]({escape_destination(destination)})"

        stats.wiki_links += 1
        if anchor and target.is_markdown:
            target_headings = resolver.headings.get(target.source, [])
            if anchor not in target_headings:
                raise ConversionError(
                    f"heading anchor '#{anchor}' not found in {target.source} "
                    f"while converting {current_source}"
                )

        destination = build_markdown_destination(
            current_output,
            target.output,
            anchor,
        )
        label = alias or default_label(target, target_name)
        return f"[{label}]({escape_destination(destination)})"

    return pattern.sub(replace, segment)


def transform_inline_links(
    line: str,
    current_source: str,
    current_output: str,
    resolver: LinkResolver,
    stats: ConversionStats,
) -> str:
    code_pattern = re.compile(r"(`+[^`]*`+)")
    parts = code_pattern.split(line)
    for index in range(0, len(parts), 2):
        parts[index] = convert_wikilinks_in_segment(
            parts[index],
            current_source,
            current_output,
            resolver,
            stats,
        )
    return "".join(parts)


def update_fence(fence: str | None, line: str) -> tuple[str | None, bool]:
    match = re.match(r"^\s*(`{3,}|~{3,})", line)
    if not match:
        return fence, fence is not None
    symbol = match.group(1)[0]
    if fence is None:
        return symbol, True
    if fence == symbol:
        return None, True
    return fence, True


def convert_callouts(
    lines: list[str],
    stats: ConversionStats,
) -> list[str]:
    output: list[str] = []
    fence: str | None = None
    index = 0

    while index < len(lines):
        line = lines[index]
        next_fence, fenced_line = update_fence(fence, line)
        fence = next_fence
        if fenced_line:
            output.append(line)
            index += 1
            continue

        callout = re.match(
            r"^>\s*\[!([A-Za-z-]+)\]([+-])?(?:\s+(.*))?$",
            line,
        )
        if not callout:
            output.append(line)
            index += 1
            continue

        source_type = callout.group(1).casefold()
        material_type = CALLOUT_TYPES.get(source_type, "note")
        modifier = "???" if callout.group(2) == "-" else "!!!"
        title = (callout.group(3) or "").strip().replace('"', '\\"')
        header = f"{modifier} {material_type}"
        if title:
            header += f' "{title}"'
        output.append(header)
        stats.callouts += 1

        index += 1
        while index < len(lines) and lines[index].startswith(">"):
            content = lines[index][1:]
            if content.startswith(" "):
                content = content[1:]
            output.append("    " + content if content else "    ")
            index += 1
        if index < len(lines) and lines[index].strip():
            output.append("")

    return output


def convert_markdown(
    text: str,
    current_source: str,
    resolver: LinkResolver,
    stats: ConversionStats,
) -> str:
    current_output = output_path_for(current_source)
    callout_lines = convert_callouts(text.splitlines(), stats)
    converted: list[str] = []
    fence: str | None = None

    for line in callout_lines:
        next_fence, fenced_line = update_fence(fence, line)
        fence = next_fence
        if fenced_line:
            converted.append(line)
        else:
            converted.append(
                transform_inline_links(
                    line,
                    current_source,
                    current_output,
                    resolver,
                    stats,
                )
            )

    trailing_newline = "\n" if text.endswith("\n") else ""
    return "\n".join(converted) + trailing_newline


def is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def normalized_name(value: str) -> str:
    return unicodedata.normalize("NFKC", value).casefold()
