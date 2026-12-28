"""Command-line interface for Python Developer Toolkit."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .csv_analyzer import (
    analyze_csv,
    format_report,
    format_report_json,
    format_report_markdown,
)
from .json_tool import format_json, parse_json
from .organizer import DEFAULT_MANIFEST_NAME, organize_directory, undo_organization
from .password import (
    generate_passphrase,
    generate_password,
    passphrase_entropy_bits,
    password_strength,
    strength_label,
)
from .qr import render_ascii, save_qr
from .units import convert_unit, list_units


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pytoolkit",
        description="A practical CLI toolkit for Python developers.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    # password
    p_pw = sub.add_parser("password", help="Generate secure passwords or passphrases.")
    p_pw.add_argument("-l", "--length", type=int, default=16, help="Password length (default: 16).")
    p_pw.add_argument("-n", "--count", type=int, default=1, help="Number of values to generate.")
    p_pw.add_argument("--no-upper", action="store_true", help="Exclude uppercase letters.")
    p_pw.add_argument("--no-lower", action="store_true", help="Exclude lowercase letters.")
    p_pw.add_argument("--no-digits", action="store_true", help="Exclude digits.")
    p_pw.add_argument("--no-symbols", action="store_true", help="Exclude symbol characters.")
    p_pw.add_argument("--exclude-ambiguous", action="store_true", help="Exclude I, l, 1, O, 0.")
    p_pw.add_argument("--passphrase", action="store_true", help="Generate a word-based passphrase.")
    p_pw.add_argument("--words", type=int, default=4, help="Word count for --passphrase (default: 4).")
    p_pw.add_argument("--separator", default="-", help="Word separator for --passphrase (default: '-').")
    p_pw.add_argument("--capitalize", action="store_true", help="Capitalize words in --passphrase.")
    p_pw.add_argument("--no-number", action="store_true", help="Omit trailing digits in --passphrase.")
    p_pw.add_argument("--show-strength", action="store_true", help="Show estimated entropy and strength label.")
    p_pw.add_argument("--check-stdin", action="store_true", help="Rate password read from stdin.")

    # qr
    p_qr = sub.add_parser("qr", help="Generate QR codes as ASCII, SVG, or PNG.")
    p_qr.add_argument("data", help="Text or URL to encode.")
    p_qr.add_argument("-o", "--output", help="Output file path (.svg or .png). Prints ASCII if omitted.")
    p_qr.add_argument("-e", "--error-correction", choices=["L", "M", "Q", "H"], default="M")
    p_qr.add_argument("--box-size", type=int, default=10)
    p_qr.add_argument("--border", type=int, default=4)

    # json
    p_json = sub.add_parser("json", help="Validate, format, or minify JSON.")
    p_json.add_argument("input", nargs="?", default="-", help="Input JSON file path, or '-' for stdin.")
    p_json.add_argument("-o", "--output", help="Write formatted output to a file.")
    p_json.add_argument("--indent", type=int, default=2, help="Indentation spaces (default: 2).")
    p_json.add_argument("--sort-keys", action="store_true", help="Sort object keys alphabetically.")
    p_json.add_argument("--compact", action="store_true", help="Minify output onto one line.")
    p_json.add_argument("--check", action="store_true", help="Validate only without printing output.")

    # convert
    p_conv = sub.add_parser("convert", help="Convert length, weight, temperature, data, speed, or time units.")
    p_conv.add_argument("value", type=float, nargs="?", help="Numeric value to convert.")
    p_conv.add_argument("from_unit", nargs="?", help="Source unit (e.g. km, lb, c).")
    p_conv.add_argument("to_unit", nargs="?", help="Target unit (e.g. mi, kg, f).")
    p_conv.add_argument("--list", action="store_true", help="List all supported units.")

    # organize
    p_org = sub.add_parser("organize", help="Organize files into category folders (dry-run by default).")
    p_org.add_argument("directory", nargs="?", help="Target directory to organize.")
    p_org.add_argument("--apply", action="store_true", help="Actually move files (default is dry-run).")
    p_org.add_argument("--manifest", help=f"Custom path for the undo manifest (default: <dir>/{DEFAULT_MANIFEST_NAME}).")
    p_org.add_argument("--undo", metavar="MANIFEST", help="Undo a previous --apply run using its JSON manifest.")

    # csv
    p_csv = sub.add_parser("csv", help="Analyze a CSV file and print summary statistics.")
    p_csv.add_argument("file", help="Path to CSV file.")
    p_csv.add_argument("-d", "--delimiter", default=",", help="CSV delimiter (default: ',').")
    p_csv.add_argument(
        "--where",
        action="append",
        help="Filter rows before analysis (repeatable): 'col=val', 'col!=val', or 'col~=substr'.",
    )
    p_csv.add_argument(
        "--format",
        choices=["text", "json", "markdown"],
        default="text",
        help="Report output format (default: text).",
    )

    return parser


def _handle_password(args: argparse.Namespace) -> int:
    if args.check_stdin:
        candidate = sys.stdin.readline().rstrip("\r\n")
        if not candidate:
            raise ValueError("No password provided on stdin.")
        label, bits = password_strength(candidate)
        print(f"Strength: {label} ({bits:.1f} bits)")
        return 0
    if args.count < 1:
        raise ValueError("Count must be at least 1.")
    for _ in range(args.count):
        if args.passphrase:
            value = generate_passphrase(
                args.words,
                separator=args.separator,
                capitalize=args.capitalize,
                include_number=not args.no_number,
            )
        else:
            value = generate_password(
                args.length,
                use_upper=not args.no_upper,
                use_lower=not args.no_lower,
                use_digits=not args.no_digits,
                use_symbols=not args.no_symbols,
                exclude_ambiguous=args.exclude_ambiguous,
            )
        if args.show_strength:
            if args.passphrase:
                bits = passphrase_entropy_bits(args.words, include_number=not args.no_number)
                label = strength_label(bits)
            else:
                label, bits = password_strength(value)
            print(f"{value}  [{label}, {bits:.1f} bits]")
        else:
            print(value)
    return 0


def _handle_qr(args: argparse.Namespace) -> int:
    if args.output:
        path = save_qr(
            args.data,
            args.output,
            error_correction=args.error_correction,
            box_size=args.box_size,
            border=args.border,
        )
        print(f"Saved QR code to {path}")
    else:
        print(render_ascii(args.data, error_correction=args.error_correction, border=min(args.border, 2)))
    return 0


def _handle_json(args: argparse.Namespace) -> int:
    raw = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
    if args.check:
        parse_json(raw)
        print("Valid JSON.")
        return 0
    formatted = format_json(raw, indent=args.indent, sort_keys=args.sort_keys, compact=args.compact)
    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(formatted + "\n", encoding="utf-8")
        print(f"Wrote formatted JSON to {out_path}")
    else:
        print(formatted)
    return 0


def _handle_convert(args: argparse.Namespace) -> int:
    if args.list:
        for category, units in list_units().items():
            print(f"{category}: {', '.join(units)}")
        return 0
    if args.value is None or args.from_unit is None or args.to_unit is None:
        raise ValueError("Provide value, from_unit, and to_unit (or use --list).")
    result = convert_unit(args.value, args.from_unit, args.to_unit)
    print(f"{args.value:g} {args.from_unit} = {result:.6g} {args.to_unit}")
    return 0


def _handle_organize(args: argparse.Namespace) -> int:
    if args.undo:
        restored = undo_organization(args.undo)
        if not restored:
            print("No files to restore from manifest.")
            return 0
        for dst, src in restored:
            print(f"[RESTORED] {dst.parent.name}/{dst.name} -> {src.name}")
        return 0
    if not args.directory:
        raise ValueError("Provide a target directory (or use --undo MANIFEST).")
    moves = organize_directory(args.directory, apply=args.apply, manifest_path=args.manifest)
    if not moves:
        print("No top-level files to organize.")
        return 0
    prefix = "MOVED" if args.apply else "DRY-RUN"
    for src, dst in moves:
        rel_dst = dst.parent.name + "/" + dst.name
        print(f"[{prefix}] {src.name} -> {rel_dst}")
    if args.apply:
        manifest_loc = args.manifest or (Path(args.directory).expanduser().resolve() / DEFAULT_MANIFEST_NAME)
        print(f"Undo manifest saved to {manifest_loc}")
    else:
        print("Dry-run complete. Re-run with --apply to move files.")
    return 0


def _handle_csv(args: argparse.Namespace) -> int:
    report = analyze_csv(args.file, delimiter=args.delimiter, where=args.where)
    formatters = {
        "text": format_report,
        "json": format_report_json,
        "markdown": format_report_markdown,
    }
    print(formatters[args.format](report))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "password": _handle_password,
        "qr": _handle_qr,
        "json": _handle_json,
        "convert": _handle_convert,
        "organize": _handle_organize,
        "csv": _handle_csv,
    }
    try:
        return handlers[args.command](args)
    except (ValueError, FileNotFoundError, NotADirectoryError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
