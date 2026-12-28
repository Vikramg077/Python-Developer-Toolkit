"""CSV data analyzer providing per-column summary statistics."""

from __future__ import annotations

import csv
import json
import math
import statistics
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Sequence


@dataclass
class ColumnSummary:
    name: str
    non_empty: int
    missing: int
    unique: int
    top_value: str | None
    top_count: int
    is_numeric: bool
    minimum: float | None = None
    maximum: float | None = None
    mean: float | None = None
    median: float | None = None
    stdev: float | None = None


@dataclass
class CsvReport:
    path: Path
    row_count: int
    columns: list[ColumnSummary]


def _try_parse_floats(values: list[str]) -> list[float] | None:
    if not values:
        return None
    parsed: list[float] = []
    for raw in values:
        try:
            num = float(raw)
        except ValueError:
            return None
        if not math.isfinite(num):
            return None
        parsed.append(num)
    return parsed


def parse_filter(expr: str) -> tuple[str, str, str]:
    """Parse a row filter expression of the form ``col=val``, ``col!=val``, or ``col~=sub``."""
    for op in ("~=", "!=", "="):
        if op in expr:
            col, val = expr.split(op, 1)
            col = col.strip()
            if not col:
                raise ValueError(f"Invalid filter expression '{expr}': missing column name.")
            return (col, op, val.strip())
    raise ValueError(
        f"Invalid filter expression '{expr}'. Use 'col=value', 'col!=value', or 'col~=substring'."
    )


def _row_matches(row: dict[str, str | None], col: str, op: str, expected: str) -> bool:
    actual = (row.get(col) or "").strip()
    if op == "=":
        return actual == expected
    if op == "!=":
        return actual != expected
    return expected.lower() in actual.lower()


def analyze_csv(
    path: str | Path,
    *,
    delimiter: str = ",",
    where: Sequence[str] | None = None,
) -> CsvReport:
    """Compute column-level summary statistics for a CSV file."""
    file_path = Path(path).expanduser()
    if not file_path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")

    with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=delimiter)
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing a header row.")
        fieldnames = list(reader.fieldnames)
        rows = list(reader)

    if where:
        parsed_filters = [parse_filter(expr) for expr in where]
        for col, _, _ in parsed_filters:
            if col not in fieldnames:
                raise ValueError(
                    f"Filter column '{col}' not found. Available columns: {', '.join(fieldnames)}."
                )
        rows = [
            row for row in rows
            if all(_row_matches(row, col, op, expected) for col, op, expected in parsed_filters)
        ]

    summaries: list[ColumnSummary] = []
    for col in fieldnames:
        raw_values = [(row.get(col) or "").strip() for row in rows]
        non_empty_values = [v for v in raw_values if v != ""]
        missing = len(raw_values) - len(non_empty_values)
        counts = Counter(non_empty_values)
        top_value, top_count = counts.most_common(1)[0] if counts else (None, 0)

        nums = _try_parse_floats(non_empty_values)
        if nums is not None:
            summaries.append(
                ColumnSummary(
                    name=col,
                    non_empty=len(non_empty_values),
                    missing=missing,
                    unique=len(counts),
                    top_value=top_value,
                    top_count=top_count,
                    is_numeric=True,
                    minimum=min(nums),
                    maximum=max(nums),
                    mean=statistics.fmean(nums),
                    median=statistics.median(nums),
                    stdev=statistics.stdev(nums) if len(nums) >= 2 else 0.0,
                )
            )
        else:
            summaries.append(
                ColumnSummary(
                    name=col,
                    non_empty=len(non_empty_values),
                    missing=missing,
                    unique=len(counts),
                    top_value=top_value,
                    top_count=top_count,
                    is_numeric=False,
                )
            )

    return CsvReport(path=file_path, row_count=len(rows), columns=summaries)


def format_report(report: CsvReport) -> str:
    """Format a ``CsvReport`` into a readable plain-text summary."""
    lines = [
        f"File: {report.path}",
        f"Rows: {report.row_count} | Columns: {len(report.columns)}",
        "-" * 60,
    ]
    for col in report.columns:
        base = (
            f"{col.name} | non-empty: {col.non_empty} | missing: {col.missing} "
            f"| unique: {col.unique}"
        )
        if col.is_numeric:
            lines.append(base + " | type: numeric")
            lines.append(
                f"  min={col.minimum:.2f}  max={col.maximum:.2f}  "
                f"mean={col.mean:.2f}  median={col.median:.2f}  stdev={col.stdev:.2f}"
            )
        else:
            top = f"{col.top_value} ({col.top_count})" if col.top_value is not None else "n/a"
            lines.append(base + f" | type: text | top: {top}")
    return "\n".join(lines)


def format_report_json(report: CsvReport) -> str:
    """Serialize a ``CsvReport`` as pretty-printed JSON."""
    return json.dumps(asdict(report), indent=2, default=str)


def format_report_markdown(report: CsvReport) -> str:
    """Format a ``CsvReport`` as a GitHub-Flavored Markdown table."""
    lines = [
        f"**File:** `{report.path}`  ",
        f"**Rows:** {report.row_count} | **Columns:** {len(report.columns)}",
        "",
        "| Column | Type | Non-empty | Missing | Unique | Summary |",
        "|:---|:---|:---:|:---:|:---:|:---|",
    ]
    for col in report.columns:
        if col.is_numeric:
            summary = (
                f"min={col.minimum:.2f}, max={col.maximum:.2f}, "
                f"mean={col.mean:.2f}, median={col.median:.2f}, stdev={col.stdev:.2f}"
            )
            col_type = "numeric"
        else:
            summary = f"top: {col.top_value} ({col.top_count})" if col.top_value is not None else "n/a"
            col_type = "text"
        lines.append(
            f"| {col.name} | {col_type} | {col.non_empty} | {col.missing} | {col.unique} | {summary} |"
        )
    return "\n".join(lines)
