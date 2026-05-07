#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import struct
import zlib
from datetime import UTC, datetime
from pathlib import Path


MATERIALS = {
    "wooden": ((107, 68, 35), (161, 112, 66), (77, 46, 22)),
    "metallic": ((145, 152, 163), (217, 224, 232), (96, 104, 118)),
    "jade": ((44, 122, 98), (118, 203, 169), (26, 88, 69)),
    "stone": ((110, 108, 102), (173, 168, 159), (75, 73, 68)),
    "magical crystal": ((71, 110, 190), (146, 199, 255), (44, 69, 132)),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a procedural UI frame PNG with transparent background."
    )
    parser.add_argument("--manifest", required=True, help="Path to manifest JSON.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected JSON object in {path}")
    return data


def save_png_rgba(path: Path, width: int, height: int, pixels: bytearray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        start = y * stride
        raw.extend(pixels[start:start + stride])

    png = bytearray(b"\x89PNG\r\n\x1a\n")
    png.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)))
    png.extend(chunk(b"IDAT", zlib.compress(bytes(raw), level=9)))
    png.extend(chunk(b"IEND", b""))
    path.write_bytes(bytes(png))


def mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def inside_rounded_rect(x: float, y: float, left: float, top: float, right: float, bottom: float, radius: float) -> bool:
    if left + radius <= x <= right - radius or top + radius <= y <= bottom - radius:
        return left <= x <= right and top <= y <= bottom

    corners = [
        (left + radius, top + radius),
        (right - radius, top + radius),
        (left + radius, bottom - radius),
        (right - radius, bottom - radius),
    ]
    for cx, cy in corners:
        if (x - cx) ** 2 + (y - cy) ** 2 <= radius ** 2:
            return True
    return False


def set_pixel(buf: bytearray, width: int, x: int, y: int, rgba: tuple[int, int, int, int]) -> None:
    idx = (y * width + x) * 4
    buf[idx:idx + 4] = bytes(rgba)


def draw_circle(buf: bytearray, width: int, height: int, cx: float, cy: float, radius: float, color: tuple[int, int, int, int]) -> None:
    left = max(0, int(cx - radius - 1))
    right = min(width - 1, int(cx + radius + 1))
    top = max(0, int(cy - radius - 1))
    bottom = min(height - 1, int(cy + radius + 1))
    r2 = radius * radius
    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r2:
                set_pixel(buf, width, x, y, color)


def downsample_rgba(buf: bytearray, width: int, height: int, scale: int) -> tuple[int, int, bytearray]:
    out_w = width // scale
    out_h = height // scale
    out = bytearray(out_w * out_h * 4)
    area = scale * scale
    for oy in range(out_h):
        for ox in range(out_w):
            r = g = b = a = 0
            for sy in range(scale):
                for sx in range(scale):
                    ix = ((oy * scale + sy) * width + (ox * scale + sx)) * 4
                    r += buf[ix]
                    g += buf[ix + 1]
                    b += buf[ix + 2]
                    a += buf[ix + 3]
            idx = (oy * out_w + ox) * 4
            out[idx] = r // area
            out[idx + 1] = g // area
            out[idx + 2] = b // area
            out[idx + 3] = a // area
    return out_w, out_h, out


def pick_material(style_tags: list[str]) -> tuple[int, int, int]:
    text = ", ".join(style_tags).lower()
    for key, colors in MATERIALS.items():
        if key in text:
            return colors
    return MATERIALS["wooden"]


def pick_panel_fill(base: tuple[int, int, int], highlight: tuple[int, int, int], shadow: tuple[int, int, int]) -> tuple[int, int, int]:
    mid = mix(base, shadow, 0.35)
    return mix(mid, highlight, 0.10)


def pick_panel_fill_from_notes(notes: str, base: tuple[int, int, int], highlight: tuple[int, int, int], shadow: tuple[int, int, int]) -> tuple[int, int, int]:
    text = notes.lower()
    if "light panel" in text:
        return mix(highlight, (255, 249, 236), 0.45)
    if "dark panel" in text:
        return mix(shadow, (28, 24, 22), 0.35)
    return pick_panel_fill(base, highlight, shadow)


def corner_radius_from_notes(notes: str, size: int) -> float:
    text = notes.lower()
    if "sharp" in text:
        return size * 0.06
    if "soft" in text:
        return size * 0.22
    return size * 0.16


def border_thickness_from_notes(notes: str, size: int) -> int:
    text = notes.lower()
    if "thin border" in text:
        return max(8, int(size * 0.08))
    if "thick border" in text:
        return max(16, int(size * 0.18))
    if "minimal decoration" in text:
        return max(10, int(size * 0.10))
    if "ornate decoration" in text:
        return max(16, int(size * 0.16))
    return max(12, int(size * 0.13))


def generate_frame(manifest: dict) -> list[str]:
    target_width = int(manifest["asset_spec"]["width"])
    target_height = int(manifest["asset_spec"]["height"])
    notes = str(manifest.get("review", {}).get("notes", ""))
    scale = 4
    width = target_width * scale
    height = target_height * scale
    size = min(width, height)
    style_tags = manifest["asset_spec"].get("style_tags", [])
    base, highlight, shadow = pick_material(style_tags)
    panel_fill = pick_panel_fill_from_notes(notes, base, highlight, shadow)

    border = border_thickness_from_notes(notes, size)
    outer_radius = corner_radius_from_notes(notes, size)
    inner_radius = max(8, outer_radius - border * 0.55)
    margin = max(8, int(size * 0.06))

    outer_left = margin
    outer_top = margin
    outer_right = width - margin - 1
    outer_bottom = height - margin - 1

    inner_left = outer_left + border
    inner_top = outer_top + border
    inner_right = outer_right - border
    inner_bottom = outer_bottom - border

    pixels = bytearray(width * height * 4)
    panel_outline = mix(panel_fill, shadow, 0.22)

    for y in range(height):
        for x in range(width):
            inside_outer = inside_rounded_rect(
                x + 0.5, y + 0.5, outer_left, outer_top, outer_right, outer_bottom, outer_radius
            )
            if not inside_outer:
                continue

            inside_inner = inside_rounded_rect(
                x + 0.5, y + 0.5, inner_left, inner_top, inner_right, inner_bottom, inner_radius
            )
            if inside_inner:
                ny = y / max(1, height - 1)
                panel_color = mix(panel_fill, mix(panel_fill, shadow, 0.18), ny * 0.35)
                # Subtle brighter band near the top of the inner panel.
                if inner_top <= y <= inner_top + max(2, border // 5):
                    panel_color = mix(panel_color, highlight, 0.18)
                set_pixel(pixels, width, x, y, (*panel_color, 255))
                continue

            ny = y / max(1, height - 1)
            nx = x / max(1, width - 1)
            vertical = mix(highlight, base, ny)
            color = mix(vertical, shadow, abs(nx - 0.5) * 0.35)

            # subtle inner highlight
            inner_distance = min(
                abs(x - inner_left),
                abs(x - inner_right),
                abs(y - inner_top),
                abs(y - inner_bottom),
            )
            if inner_distance < 3:
                color = mix(color, highlight, 0.35)

            set_pixel(pixels, width, x, y, (*color, 255))

    # Panel outline adds separation between the frame and fill.
    outline_pad = max(2, border // 9)
    outline_left = inner_left + outline_pad
    outline_top = inner_top + outline_pad
    outline_right = inner_right - outline_pad
    outline_bottom = inner_bottom - outline_pad
    outline_radius = max(6, inner_radius - outline_pad)
    for y in range(height):
        for x in range(width):
            inside_outline_outer = inside_rounded_rect(
                x + 0.5, y + 0.5, outline_left, outline_top, outline_right, outline_bottom, outline_radius
            )
            if not inside_outline_outer:
                continue
            inside_outline_inner = inside_rounded_rect(
                x + 0.5,
                y + 0.5,
                outline_left + outline_pad,
                outline_top + outline_pad,
                outline_right - outline_pad,
                outline_bottom - outline_pad,
                max(4, outline_radius - outline_pad),
            )
            if not inside_outline_inner:
                set_pixel(pixels, width, x, y, (*panel_outline, 255))

    text = ", ".join(style_tags).lower()
    if "moderate decoration" in text or "ornate decoration" in text or "minimal decoration" in text:
        accent = mix(highlight, (255, 255, 255), 0.18)
        corner_points = [
            (outer_left + outer_radius * 0.95, outer_top + outer_radius * 0.95),
            (outer_right - outer_radius * 0.95, outer_top + outer_radius * 0.95),
            (outer_left + outer_radius * 0.95, outer_bottom - outer_radius * 0.95),
            (outer_right - outer_radius * 0.95, outer_bottom - outer_radius * 0.95),
        ]
        accent_radius = max(3, border * 0.14)
        for cx, cy in corner_points:
            draw_circle(pixels, width, height, cx, cy, accent_radius, (*accent, 255))

    # A second, smaller accent adds more visual depth at tiny resolutions.
    if "moderate decoration" in text or "ornate decoration" in text:
        inner_accent = mix(shadow, highlight, 0.25)
        corner_points = [
            (inner_left + border * 0.25, inner_top + border * 0.25),
            (inner_right - border * 0.25, inner_top + border * 0.25),
            (inner_left + border * 0.25, inner_bottom - border * 0.25),
            (inner_right - border * 0.25, inner_bottom - border * 0.25),
        ]
        accent_radius = max(2, border * 0.08)
        for cx, cy in corner_points:
            draw_circle(pixels, width, height, cx, cy, accent_radius, (*inner_accent, 255))

    out_w, out_h, pixels = downsample_rgba(pixels, width, height, scale)
    manifest["asset_spec"]["width"] = out_w
    manifest["asset_spec"]["height"] = out_h

    project_output_dir = Path(manifest["outputs"]["project_output_dir"])
    filename_prefix = Path(manifest["outputs"]["filename_prefix"]).name
    file_path = project_output_dir / f"{filename_prefix}_00001_.png"
    save_png_rgba(file_path, out_w, out_h, pixels)
    return [file_path.as_posix()]


def main() -> None:
    args = parse_args()
    manifest_path = Path(args.manifest)
    manifest = load_json(manifest_path)

    files = generate_frame(manifest)
    manifest["status"] = "generated"
    manifest["generator"]["provider"] = "procedural_ui"
    manifest["generator"]["model"] = "procedural_frame_v1"
    manifest["generator"]["workflow"] = "ui_frame_procedural"
    manifest["generator"]["prompt_id"] = None
    manifest["outputs"]["collected_files"] = files
    manifest["outputs"]["comfyui_files"] = []
    manifest.setdefault("timestamps", {})["generated_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    payload = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    manifest_path.write_text(payload, encoding="utf-8")
    latest_path = manifest_path.parent / "latest.json"
    latest_path.write_text(payload, encoding="utf-8")

    print("\n".join(files))


if __name__ == "__main__":
    main()
