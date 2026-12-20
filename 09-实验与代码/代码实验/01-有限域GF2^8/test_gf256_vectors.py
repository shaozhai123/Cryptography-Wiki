"""Shared TSV vector test for the educational GF(2^8) experiment."""

from __future__ import annotations

import csv
from pathlib import Path

from verify_gf256 import gf_mul, xtime


def parse_byte(value: str) -> int:
    parsed = int(value, 16)
    if not 0 <= parsed <= 0xFF:
        raise ValueError(f"not a byte: {value}")
    return parsed


def apply_operation(operation: str, left: int, right: int) -> int:
    if operation == "add":
        return left ^ right
    if operation == "xtime":
        return xtime(left)
    if operation == "mul":
        return gf_mul(left, right)
    raise ValueError(f"unsupported operation: {operation}")


def main() -> None:
    vector_path = Path(__file__).with_name("test_vectors.tsv")
    passed = 0

    with vector_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        expected_columns = {
            "operation",
            "input_a",
            "input_b",
            "expected",
            "note",
        }
        if set(reader.fieldnames or []) != expected_columns:
            raise AssertionError("unexpected TSV columns")

        for row in reader:
            operation = row["operation"]
            left = parse_byte(row["input_a"])
            right = parse_byte(row["input_b"])
            expected = parse_byte(row["expected"])
            actual = apply_operation(operation, left, right)
            if actual != expected:
                raise AssertionError(
                    f"{row['note']}: {operation}({left:#x}, {right:#x}) "
                    f"= {actual:#x}, expected {expected:#x}"
                )
            passed += 1

    if passed == 0:
        raise AssertionError("no vectors loaded")
    print(f"PASS shared vectors: {passed}/{passed}")


if __name__ == "__main__":
    main()
