#!/usr/bin/env python3
"""
Low-freedom deterministic PNG pixel-asset validator (Python 3.12 stdlib only).
Checks:
  1. --repo-root security boundary (exit 3 [DENIED])
  2. Valid PNG signature & IHDR chunk
  3. Exact grid divisibility by --cell-size (16 / 24 / 32)
  4. Retro simplicity frame count check (cols <= --max-cols, default 6)
  5. Transparency capability (RGBA / Grayscale+Alpha / indexed tRNS chunk)
"""

from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def inspect_png(png_path: Path) -> dict:
    raw = png_path.read_bytes()
    if len(raw) < 33 or raw[:8] != PNG_SIG:
        raise ValueError("File is not a valid PNG (missing PNG signature).")
    ihdr_len, ihdr_type = struct.unpack(">I4s", raw[8:16])
    if ihdr_type != b"IHDR" or ihdr_len < 13:
        raise ValueError("Invalid PNG: missing IHDR header chunk.")
    width, height, bit_depth, color_type = struct.unpack(">IIBB", raw[16:26])
    has_trns_chunk = b"tRNS" in raw
    has_alpha = color_type in (4, 6) or (color_type == 3 and has_trns_chunk)
    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "has_alpha": has_alpha,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated pixel-art PNG against A Dark World specs.")
    parser.add_argument("--png", type=Path, required=True, help="Path to generated .png file")
    parser.add_argument("--cell-size", type=int, choices=[16, 24, 32], required=True, help="Pixel cell size")
    parser.add_argument("--max-cols", type=int, default=6, help="Max horizontal frames per animation row (default: 6)")
    parser.add_argument("--repo-root", type=Path, default=None, help="Repository root security boundary")
    args = parser.parse_args()

    resolved_png = args.png.resolve()
    if args.repo_root is not None:
        resolved_root = args.repo_root.resolve()
        if not resolved_png.is_relative_to(resolved_root):
            print(f"[DENIED] PNG path '{resolved_png}' escapes repo root '{resolved_root}'.", file=sys.stderr)
            return 3

    if not args.png.exists():
        print(f"[ERROR] PNG file not found: {args.png}", file=sys.stderr)
        return 2

    try:
        info = inspect_png(args.png)
    except (OSError, ValueError, struct.error) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        return 1

    w, h = info["width"], info["height"]
    errors: list[str] = []
    if w == 0 or h == 0 or (w % args.cell_size != 0) or (h % args.cell_size != 0):
        errors.append(f"Dimensions {w}x{h} are not an exact multiple of cell_size={args.cell_size}.")
    cols = w // args.cell_size if args.cell_size else 0
    rows = h // args.cell_size if args.cell_size else 0
    if cols > args.max_cols:
        errors.append(f"Too many horizontal frames ({cols} > max {args.max_cols}); keep Soul Knight anims simple.")
    if not info["has_alpha"]:
        errors.append(f"Missing transparency channel (color_type={info['color_type']}, no tRNS chunk).")

    if errors:
        print(f"[FAIL] {args.png.name} ({w}x{h}): " + " | ".join(errors), file=sys.stderr)
        return 1

    print(
        f"[PASS] {args.png.name}: {w}x{h} ({cols}x{rows} cells of {args.cell_size}px), "
        f"alpha={info['has_alpha']}, bit_depth={info['bit_depth']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
