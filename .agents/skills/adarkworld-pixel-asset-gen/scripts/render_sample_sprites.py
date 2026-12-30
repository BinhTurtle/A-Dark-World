#!/usr/bin/env python3
"""
Deterministic early-era Soul Knight pixel-art sprite sheet renderer (stdlib only).
Generates exact 1:1 Unity-ready RGBA PNGs (16x16 cells) plus 8x nearest-neighbor
human-review preview PNGs so both validate_pixel_asset.py and human reviewers
can inspect crisp retro pixel assets cleanly.
"""

from __future__ import annotations

import argparse
import struct
import zlib
from pathlib import Path

PALETTE: dict[str, tuple[int, int, int, int]] = {
    ".": (0, 0, 0, 0),          # transparent
    "K": (20, 16, 19, 255),     # #141013 crisp 1px outline
    "A": (56, 52, 58, 255),     # dark ash / charcoal
    "G": (108, 102, 110, 255),  # mid stone / ash grey
    "L": (162, 155, 162, 255),  # light ash highlight
    "W": (102, 61, 38, 255),    # dark wood log
    "w": (148, 92, 54, 255),    # warm wood highlight
    "O": (214, 96, 28, 255),    # outer ember orange
    "Y": (245, 194, 66, 255),   # inner flame yellow
    "H": (255, 240, 178, 255),  # hot flame core
    "C": (46, 48, 62, 255),     # survivor hood / cloak dark
    "c": (78, 82, 102, 255),    # survivor cloak mid
    "S": (222, 184, 152, 255),  # face / hand tone
    "E": (240, 240, 245, 255),  # Soul Knight simple visor/eyes
    "B": (68, 42, 30, 255),     # boots / belt
}


def write_rgba_png(path: Path, pixels: list[list[tuple[int, int, int, int]]]) -> None:
    height = len(pixels)
    width = len(pixels[0]) if height else 0
    rows = []
    for row in pixels:
        raw_row = bytearray([0])
        for r, g, b, a in row:
            raw_row.extend((r, g, b, a))
        rows.append(bytes(raw_row))
    raw_data = b"".join(rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw_data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


def grid_to_pixels(grid: list[str]) -> list[list[tuple[int, int, int, int]]]:
    assert len(grid) == 16 and all(len(r) == 16 for r in grid), "Each cell must be 16x16."
    return [[PALETTE[ch] for ch in row] for row in grid]


def combine_strip(frames: list[list[str]]) -> list[list[tuple[int, int, int, int]]]:
    parsed = [grid_to_pixels(f) for f in frames]
    strip: list[list[tuple[int, int, int, int]]] = []
    for y in range(16):
        row: list[tuple[int, int, int, int]] = []
        for f in parsed:
            row.extend(f[y])
        strip.append(row)
    return strip


def upscale_nn(pixels: list[list[tuple[int, int, int, int]]], scale: int = 8) -> list[list[tuple[int, int, int, int]]]:
    out: list[list[tuple[int, int, int, int]]] = []
    for row in pixels:
        scaled_row = [px for px in row for _ in range(scale)]
        for _ in range(scale):
            out.append(list(scaled_row))
    return out


# Early Soul Knight style: bold 1px outline, simple chunky 16x16 silhouette
CAMPFIRE_FRAMES = [
    # 1: Dead (cold ash + charred logs)
    [
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
        ".....KKKKKK.....",
        "....KAGGGAAK....",
        "...KWwKKKKwWK...",
        "..KWWKAAGAKWWK..",
        "..KKKKGGGGKKKK..",
        "...KKKKKKKKKK...",
        "................",
    ],
    # 2: Flickering (tiny low ember)
    [
        "................",
        "................",
        "................",
        "................",
        "................",
        ".......KK.......",
        "......KOYK......",
        "......KOYK......",
        ".....KOOYYK.....",
        ".....KOOOOOK....",
        "....KAGOOAGK....",
        "...KWwKKKKwWK...",
        "..KWWKAAAGKWWK..",
        "..KKKKGGGGKKKK..",
        "...KKKKKKKKKK...",
        "................",
    ],
    # 3: Burning (steady warm flame)
    [
        "................",
        "................",
        ".......KK.......",
        "......KOYK......",
        ".....KOOYOK.....",
        ".....KOYHYK.....",
        "....KOOYHYOK....",
        "....KOYHHYOK....",
        "....KOOYYYOK....",
        ".....KOYYOK.....",
        "....KAGOOAGK....",
        "...KWwKKKKwWK...",
        "..KWWKAAAGKWWK..",
        "..KKKKGGGGKKKK..",
        "...KKKKKKKKKK...",
        "................",
    ],
    # 4: Roaring (tall bright flame)
    [
        ".......KK.......",
        "......KOYK......",
        ".....KOOYOK.....",
        "....KOYHYOK.....",
        "....KOYHHYOK....",
        "...KOOYHHHYOK...",
        "...KOYHHHHYOK...",
        "...KOYHHHHYOK...",
        "...KOOYYYYOOK...",
        "....KOOOOOOK....",
        "....KAGOOAGK....",
        "...KWwKKKKwWK...",
        "..KWWKAAAGKWWK..",
        "..KKKKGGGGKKKK..",
        "...KKKKKKKKKK...",
        "................",
    ],
]

SURVIVOR_FRAMES = [
    # 1: Idle 1 (chibi hood + Soul Knight 2-dot visor eyes + small torch)
    [
        "................",
        "....KKKKKKK.....",
        "...KCCCCCCCK....",
        "..KCccCCCccCK...",
        "..KCKCECECKCK...",
        "...KCKSSSKCK....",
        "...KKKKKKKKK....",
        "..KCCBBBBBBCCK..",
        "..KCKCCCCCCKCK..",
        "..K.KCCwwCCK.K..",
        "....KCCCCCCKOY..",
        "....KCCCCCCKwK..",
        ".....KK..KK..K..",
        ".....KB..BK.....",
        ".....KK..KK.....",
        "................",
    ],
    # 2: Idle 2 (1px subtle bounce down - stepped 24fps keyframe)
    [
        "................",
        "................",
        "....KKKKKKK.....",
        "...KCCCCCCCK....",
        "..KCccCCCccCK...",
        "..KCKCECECKCK...",
        "...KCKSSSKCK....",
        "...KKKKKKKKK....",
        "..KCCBBBBBBCCK..",
        "..KCKCCCCCCKCK..",
        "..K.KCCwwCCKOY..",
        "....KCCCCCCKwK..",
        "....KKK..KKK.K..",
        ".....KB..BK.....",
        ".....KK..KK.....",
        "................",
    ],
    # 3: Walk 1 (left foot forward)
    [
        "................",
        "....KKKKKKK.....",
        "...KCCCCCCCK....",
        "..KCccCCCccCK...",
        "..KCKCECECKCK...",
        "...KCKSSSKCK....",
        "...KKKKKKKKK....",
        "..KCCBBBBBBCCK..",
        "..KCKCCCCCCKCK..",
        "..K.KCCwwCCKOY..",
        "....KCCCCCCKwK..",
        "....KCCCCCCK.K..",
        "....KBK..KK.....",
        "...KBBK...KBK...",
        "...KKK....KK....",
        "................",
    ],
    # 4: Walk 2 (right foot forward)
    [
        "................",
        "....KKKKKKK.....",
        "...KCCCCCCCK....",
        "..KCccCCCccCK...",
        "..KCKCECECKCK...",
        "...KCKSSSKCK....",
        "...KKKKKKKKK....",
        "..KCCBBBBBBCCK..",
        "..KCKCCCCCCKCK..",
        "..K.KCCwwCCKOY..",
        "....KCCCCCCKwK..",
        "....KCCCCCCK.K..",
        ".....KK..KBK....",
        "....KBK..KBBK...",
        ".....KK...KKK...",
        "................",
    ],
]

WOOD_ITEM_FRAME = [
    "................",
    "................",
    "................",
    "................",
    "........KKKK....",
    ".......KwwwwK...",
    "......KWWwwWK...",
    ".....KWWwWWK....",
    "....KWWwWWK.....",
    "...KWWwWWK......",
    "..KWWwwWK.......",
    "..KWKKWK........",
    "..KKKKK.........",
    "................",
    "................",
    "................",
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Render Soul Knight style sample pixel sheets (1:1 + 8x preview).")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for generated PNGs")
    args = parser.parse_args()

    out = args.out_dir
    bundles = [
        ("campfire_4states_64x16.png", "campfire_4states_preview_8x.png", combine_strip(CAMPFIRE_FRAMES)),
        ("survivor_4keyframes_64x16.png", "survivor_4keyframes_preview_8x.png", combine_strip(SURVIVOR_FRAMES)),
        ("wood_item_16x16.png", "wood_item_preview_8x.png", grid_to_pixels(WOOD_ITEM_FRAME)),
    ]
    for raw_name, prev_name, px in bundles:
        write_rgba_png(out / raw_name, px)
        write_rgba_png(out / prev_name, upscale_nn(px, 8))
        print(f"[GENERATED] {raw_name} ({len(px[0])}x{len(px)}) + {prev_name} ({len(px[0])*8}x{len(px)*8})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
