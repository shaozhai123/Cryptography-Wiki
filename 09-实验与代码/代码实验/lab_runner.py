#!/usr/bin/env python3
"""Zero-dependency runner for educational cryptography experiments.

This runner executes Python scripts and compiles/runs standalone C++ programs.
Passing tests verifies only the stated experiment behavior. It does not prove
production security and does not constitute a security audit.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Iterable


LAB_ROOT = Path(__file__).resolve().parent
VAULT_ROOT = LAB_ROOT.parents[1]
ALLOWED_STATUSES = {"Draft", "Reviewed", "Verified", "Needs Update"}
ALLOWED_SECURITY_CLASSES = {"educational", "production"}
REQUIRED_README_PHRASES = (
    "实验目的",
    "输入",
    "输出",
    "运行方式",
    "测试用例",
    "代码分级",
)


def read_manifest(experiment_dir: Path) -> dict[str, Any]:
    manifest_path = experiment_dir / "experiment.json"
    with manifest_path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"manifest must be a JSON object: {manifest_path}")
    return data


def discover_experiments() -> list[tuple[Path, dict[str, Any]]]:
    experiments: list[tuple[Path, dict[str, Any]]] = []
    for directory in sorted(LAB_ROOT.iterdir(), key=lambda item: item.name):
        if not directory.is_dir() or not directory.name[:1].isdigit():
            continue
        manifest_path = directory / "experiment.json"
        if manifest_path.is_file():
            experiments.append((directory, read_manifest(directory)))
    return experiments


def validate_item_shape(
    item: Any, location: str, errors: list[str]
) -> None:
    if not isinstance(item, dict):
        errors.append(f"{location}: item must be an object")
        return

    for key in ("name", "language"):
        if not isinstance(item.get(key), str) or not item[key].strip():
            errors.append(f"{location}: missing string field '{key}'")

    language = item.get("language")
    if language == "python":
        if not isinstance(item.get("entry"), str):
            errors.append(f"{location}: Python item requires string 'entry'")
    elif language == "cpp":
        sources = item.get("sources")
        if not isinstance(sources, list) or not sources:
            errors.append(f"{location}: C++ item requires non-empty 'sources'")
    elif isinstance(language, str):
        errors.append(f"{location}: unsupported language '{language}'")


def validate_experiments() -> list[str]:
    errors: list[str] = []
    seen_ids: set[str] = set()

    for directory, manifest in discover_experiments():
        label = directory.name
        required_strings = (
            "id",
            "title",
            "directory",
            "status",
            "security_class",
            "purpose",
        )
        for key in required_strings:
            if not isinstance(manifest.get(key), str) or not manifest[key].strip():
                errors.append(f"{label}: missing string field '{key}'")

        experiment_id = manifest.get("id")
        if isinstance(experiment_id, str):
            if experiment_id in seen_ids:
                errors.append(f"{label}: duplicate experiment id '{experiment_id}'")
            seen_ids.add(experiment_id)

        if manifest.get("schema_version") != 1:
            errors.append(f"{label}: schema_version must be 1")
        if manifest.get("directory") != directory.name:
            errors.append(f"{label}: directory field must match folder name")
        if manifest.get("status") not in ALLOWED_STATUSES:
            errors.append(f"{label}: invalid status '{manifest.get('status')}'")
        if manifest.get("security_class") not in ALLOWED_SECURITY_CLASSES:
            errors.append(
                f"{label}: invalid security_class "
                f"'{manifest.get('security_class')}'"
            )

        if manifest.get("security_class") == "production":
            audit_evidence = manifest.get("audit_evidence")
            if not isinstance(audit_evidence, str) or not audit_evidence.strip():
                errors.append(
                    f"{label}: production code requires audit_evidence"
                )

        for list_key in ("theory_links", "inputs", "outputs", "tests", "benchmarks"):
            if not isinstance(manifest.get(list_key), list):
                errors.append(f"{label}: field '{list_key}' must be a list")

        theory_links = manifest.get("theory_links", [])
        if isinstance(theory_links, list):
            for link in theory_links:
                if not isinstance(link, str) or not link.strip():
                    errors.append(f"{label}: invalid theory link")
                    continue
                theory_path = VAULT_ROOT / link
                if not theory_path.is_file():
                    errors.append(
                        f"{label}: theory link does not exist: {link}"
                    )

        readme_path = directory / "README.md"
        if not readme_path.is_file():
            errors.append(f"{label}: missing README.md")
        else:
            readme = readme_path.read_text(encoding="utf-8")
            for phrase in REQUIRED_README_PHRASES:
                if phrase not in readme:
                    errors.append(
                        f"{label}: README.md missing required phrase '{phrase}'"
                    )

        tests = manifest.get("tests", [])
        if isinstance(tests, list):
            for index, item in enumerate(tests):
                validate_item_shape(item, f"{label}: tests[{index}]", errors)

        benchmarks = manifest.get("benchmarks", [])
        if isinstance(benchmarks, list):
            for index, item in enumerate(benchmarks):
                validate_item_shape(
                    item, f"{label}: benchmarks[{index}]", errors
                )

    if not discover_experiments():
        errors.append("no experiments discovered")
    return errors


def get_experiment(experiment_id: str) -> tuple[Path, dict[str, Any]]:
    for directory, manifest in discover_experiments():
        if manifest.get("id") == experiment_id:
            return directory, manifest
    raise ValueError(f"unknown experiment id: {experiment_id}")


def run_subprocess(
    command: list[str],
    cwd: Path,
    *,
    env: dict[str, str] | None = None,
) -> bool:
    printable = " ".join(f'"{part}"' if " " in part else part for part in command)
    print(f"$ {printable}", flush=True)
    completed = subprocess.run(command, cwd=cwd, env=env, check=False)
    if completed.returncode != 0:
        print(f"FAILED with exit code {completed.returncode}")
        return False
    return True


def python_environment() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def run_python_item(experiment_dir: Path, item: dict[str, Any]) -> bool:
    entry = item["entry"]
    args = [str(value) for value in item.get("args", [])]
    command = [sys.executable, entry, *args]
    return run_subprocess(command, experiment_dir, env=python_environment())


def run_cpp_item(experiment_dir: Path, item: dict[str, Any]) -> bool:
    compiler = os.environ.get("CXX", "g++")
    compiler_path = shutil.which(compiler)
    if compiler_path is None:
        print(f"ERROR: C++ compiler not found: {compiler}")
        return False

    sources = [str(source) for source in item["sources"]]
    cxxflags = [str(flag) for flag in item.get("cxxflags", [])]
    args = [str(value) for value in item.get("args", [])]

    with tempfile.TemporaryDirectory(
        prefix=".lab-build-", dir=experiment_dir
    ) as temporary:
        executable_name = "program.exe" if os.name == "nt" else "program"
        executable = Path(temporary) / executable_name
        command = [
            compiler_path,
            *cxxflags,
            "-I.",
            *sources,
            "-o",
            str(executable),
        ]
        if not run_subprocess(command, experiment_dir):
            return False
        return run_subprocess([str(executable), *args], experiment_dir)


def run_item(experiment_dir: Path, item: dict[str, Any]) -> bool:
    language = item["language"]
    if language == "python":
        return run_python_item(experiment_dir, item)
    if language == "cpp":
        return run_cpp_item(experiment_dir, item)
    print(f"ERROR: unsupported language: {language}")
    return False


def print_security_notice(manifest: dict[str, Any]) -> None:
    if manifest.get("security_class") == "educational":
        print(
            "SECURITY NOTICE: educational code; not audited and not for "
            "production use."
        )
    else:
        audit_reference = manifest.get("audit_evidence", "")
        print(f"SECURITY CLASS: production; evidence: {audit_reference}")


def run_items(
    experiment_id: str,
    manifest_key: str,
    title: str,
) -> int:
    directory, manifest = get_experiment(experiment_id)
    items = manifest.get(manifest_key, [])
    print(f"\n=== {title}: {experiment_id} ===")
    print(f"Title: {manifest['title']}")
    print(f"Status: {manifest['status']}")
    print_security_notice(manifest)

    if not items:
        print("No items configured.")
        return 0

    failures = 0
    for item in items:
        print(f"\n--- {item['name']} ({item['language']}) ---")
        if not run_item(directory, item):
            failures += 1

    print(f"\nResult: {len(items) - failures}/{len(items)} passed")
    return 1 if failures else 0


def command_list() -> int:
    experiments = discover_experiments()
    if not experiments:
        print("No experiments found.")
        return 1
    for _, manifest in experiments:
        print(
            f"{manifest['id']} | {manifest['status']} | "
            f"{manifest['security_class']} | {manifest['title']}"
        )
    return 0


def command_validate() -> int:
    errors = validate_experiments()
    if errors:
        for error in errors:
            print(f"FAIL | {error}")
        print(f"Validation errors: {len(errors)}")
        return 1
    print(f"Framework validation: PASS ({len(discover_experiments())} experiments)")
    return 0


def command_test(experiment_id: str) -> int:
    return run_items(experiment_id, "tests", "Tests")


def command_test_all() -> int:
    failures = 0
    experiments = discover_experiments()
    for _, manifest in experiments:
        failures += command_test(manifest["id"])
    print(
        f"\nAll experiment tests: "
        f"{len(experiments) - failures}/{len(experiments)} experiments passed"
    )
    return 1 if failures else 0


def command_bench(experiment_id: str) -> int:
    return run_items(experiment_id, "benchmarks", "Benchmarks")


def command_bench_all() -> int:
    failures = 0
    measured = 0
    experiments = discover_experiments()
    for _, manifest in experiments:
        if manifest.get("benchmarks"):
            measured += 1
            failures += command_bench(manifest["id"])
    if measured == 0:
        print("No benchmarks configured.")
        return 0
    print(
        f"\nAll experiment benchmarks: "
        f"{measured - failures}/{measured} experiments passed"
    )
    return 1 if failures else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run cryptography teaching experiments."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("list", help="List discovered experiments.")
    subparsers.add_parser("validate", help="Validate manifests and README files.")

    test_parser = subparsers.add_parser("test", help="Run one experiment's tests.")
    test_parser.add_argument("--id", required=True, dest="experiment_id")
    subparsers.add_parser("test-all", help="Run tests for all experiments.")

    bench_parser = subparsers.add_parser(
        "bench", help="Run one experiment's benchmarks."
    )
    bench_parser.add_argument("--id", required=True, dest="experiment_id")
    subparsers.add_parser("bench-all", help="Run benchmarks for all experiments.")
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "list":
        return command_list()
    if args.command == "validate":
        return command_validate()
    if args.command == "test":
        return command_test(args.experiment_id)
    if args.command == "test-all":
        return command_test_all()
    if args.command == "bench":
        return command_bench(args.experiment_id)
    if args.command == "bench-all":
        return command_bench_all()
    parser.error(f"unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
