"""QR code generator supporting ASCII terminal output, SVG, and optional PNG."""

from __future__ import annotations

from io import StringIO
from pathlib import Path

import qrcode
import qrcode.constants
import qrcode.image.svg

ERROR_CORRECTION_LEVELS = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}


def build_qr(
    data: str,
    *,
    error_correction: str = "M",
    box_size: int = 10,
    border: int = 4,
) -> qrcode.QRCode:
    """Create and populate a QRCode object."""
    if not data:
        raise ValueError("QR code data must not be empty.")
    level_key = error_correction.upper()
    if level_key not in ERROR_CORRECTION_LEVELS:
        valid = ", ".join(ERROR_CORRECTION_LEVELS)
        raise ValueError(f"Invalid error correction level '{error_correction}'. Choose from: {valid}.")
    if box_size < 1 or border < 0:
        raise ValueError("box_size must be >= 1 and border must be >= 0.")

    qr = qrcode.QRCode(
        error_correction=ERROR_CORRECTION_LEVELS[level_key],
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr


def render_ascii(data: str, *, error_correction: str = "M", border: int = 2) -> str:
    """Render a QR code as ASCII text suitable for terminal display."""
    qr = build_qr(data, error_correction=error_correction, border=border)
    buffer = StringIO()
    qr.print_ascii(out=buffer, invert=True)
    return buffer.getvalue()


def save_qr(
    data: str,
    output_path: str | Path,
    *,
    error_correction: str = "M",
    box_size: int = 10,
    border: int = 4,
) -> Path:
    """Save a QR code as SVG (pure Python) or PNG (requires Pillow)."""
    path = Path(output_path)
    suffix = path.suffix.lower()
    if suffix not in {".svg", ".png"}:
        raise ValueError("Output file must end with .svg or .png.")

    qr = build_qr(data, error_correction=error_correction, box_size=box_size, border=border)
    path.parent.mkdir(parents=True, exist_ok=True)

    if suffix == ".svg":
        img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
        img.save(str(path))
        return path

    try:
        import PIL  # noqa: F401
    except ImportError as exc:
        raise RuntimeError(
            "PNG export requires Pillow. Install it with: pip install 'python-developer-toolkit[png]'"
        ) from exc

    img = qr.make_image(fill_color="black", back_color="white")
    img.save(str(path))
    return path
