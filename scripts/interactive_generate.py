#!/usr/bin/env python3

from __future__ import annotations

import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover - runtime guidance
    raise SystemExit(
        "Missing dependency: PyYAML. Install with `python3 -m pip install -r requirements.txt`."
    ) from exc


CATEGORY_MAP = {
    "1": ("icons", "prop", "prop_icon_basic"),
    "2": ("ui", "ui", "prop_icon_basic"),
    "3": ("concept_art", "concept_art", "prop_icon_basic"),
    "4": ("props", "prop", "prop_icon_basic"),
    "5": ("characters", "character", "prop_icon_basic"),
    "6": ("scenes", "scene", "prop_icon_basic"),
    "7": ("misc", "misc", "prop_icon_basic"),
}

UI_FRAME_TYPE_MAP = {
    "1": ("login panel frame", "large panel border for menus"),
    "2": ("button frame", "compact clickable button border"),
    "3": ("dialog frame", "mid-size dialog or popup border"),
    "4": ("inventory slot frame", "small item slot border"),
}

UI_MATERIAL_MAP = {
    "1": "wooden",
    "2": "metallic",
    "3": "jade",
    "4": "stone",
    "5": "magical crystal",
}

UI_CORNER_MAP = {
    "1": "soft rounded corners",
    "2": "medium rounded corners",
    "3": "sharp corners",
}

UI_DECORATION_MAP = {
    "1": "minimal decoration",
    "2": "moderate decoration",
    "3": "ornate decoration",
}

UI_PANEL_FILL_MAP = {
    "1": "dark panel",
    "2": "light panel",
    "3": "material matched panel",
}

UI_BORDER_THICKNESS_MAP = {
    "1": "thin border",
    "2": "medium border",
    "3": "thick border",
}

def prompt_text(label: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{label}{suffix}: ").strip()
    return value or (default or "")


def prompt_yes_no(label: str, default: bool = True) -> bool:
    default_hint = "Y/n" if default else "y/N"
    value = input(f"{label} [{default_hint}]: ").strip().lower()
    if not value:
        return default
    return value in {"y", "yes", "1"}


def choose_from_map(title: str, options: dict[str, tuple[str, str]] | dict[str, str], default: str) -> str:
    print(title)
    for key, value in options.items():
        if isinstance(value, tuple):
            label = value[0]
        else:
            label = value
        print(f"{key}. {label}")
    choice = input(f"输入编号 [{default}]: ").strip() or default
    value = options.get(choice, options[default])
    return value[0] if isinstance(value, tuple) else value


def choose_category() -> tuple[str, str, str]:
    print("选择输出分类:")
    print("1. icon")
    print("2. ui")
    print("3. 概念图")
    print("4. 道具")
    print("5. 角色")
    print("6. 场景")
    print("7. 其他")
    choice = input("输入编号 [1]: ").strip() or "1"
    return CATEGORY_MAP.get(choice, CATEGORY_MAP["1"])


def slugify(value: str) -> str:
    text = value.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text or datetime.now(UTC).strftime("asset_%Y%m%d_%H%M%S")


def build_asset_id(category: str, subject: str) -> str:
    return f"{category.rstrip('s')}_{slugify(subject)}_{datetime.now(UTC).strftime('%H%M%S')}"


def build_prompt_goal(
    category: str,
    subject: str,
    style_tags: list[str],
    usage_scene: str,
    background: str,
    notes: str,
) -> str:
    style_text = ", ".join(style_tags) if style_tags else "clean game art"
    if category == "ui":
        return (
            f"Create a clean game UI frame for {usage_scene}, featuring {subject}, "
            f"{style_text} material and finish, fully transparent background outside the frame, "
            f"solid clean center panel, isolated single object, "
            f"clear readable silhouette, usable as a polished Unity login panel element. "
            f"Additional notes: {notes}"
        )
    if category == "icons":
        return (
            f"Create a game icon of {subject}, with {style_text} style, transparent background, "
            f"clear silhouette, readable at small size, suitable for Unity UI. "
            f"Additional notes: {notes}"
        )
    return (
        f"Create {subject} for a Unity game asset pipeline, with {style_text} style, "
        f"intended for {usage_scene}, background {background}. Additional notes: {notes}"
    )


def main() -> None:
    print("AIGC Unity Asset Generator")
    category, asset_type, workflow = choose_category()
    if category == "ui":
        frame_type = choose_from_map("选择 UI 框类型:", UI_FRAME_TYPE_MAP, "1")
        material = choose_from_map("选择材质:", UI_MATERIAL_MAP, "1")
        corner_style = choose_from_map("选择边角风格:", UI_CORNER_MAP, "2")
        decoration_density = choose_from_map("选择装饰密度:", UI_DECORATION_MAP, "2")
        panel_fill = choose_from_map("选择面板内色:", UI_PANEL_FILL_MAP, "3")
        border_thickness = choose_from_map("选择边框厚度:", UI_BORDER_THICKNESS_MAP, "2")
        usage_scene = prompt_text("用途/场景", "login panel")
        resolution = prompt_text("分辨率", "1024x1024")
        variation_count = prompt_text("生成几张", "1")
        extra_notes = prompt_text("补充说明", "clean readable panel")
        smoke = prompt_yes_no("是否快速测试模式", True)

        subject = frame_type
        style_tags = [material, "game ui", decoration_density]
        background = "transparent"
        notes = (
            f"{corner_style}, {decoration_density}, {panel_fill}, {border_thickness}, fully transparent outside the border, "
            f"solid center panel fill, frame with readable inner area, no background scene, "
            f"no extra objects, {extra_notes}"
        )
    else:
        subject = prompt_text("你要生成什么", "magic lantern")
        style = prompt_text("风格标签，逗号分隔", "stylized, hand_painted")
        usage_scene = prompt_text("用途/场景", "unity_game")
        resolution = prompt_text("分辨率", "1024x1024")
        background = prompt_text("背景", "transparent")
        variation_count = prompt_text("生成几张", "4")
        notes = prompt_text("补充说明", "clear silhouette, game-ready")
        smoke = prompt_yes_no("是否快速测试模式", True)
        style_tags = [item.strip() for item in style.split(",") if item.strip()]

    asset_id = build_asset_id(category, subject)
    brief_path = Path("pipeline/briefs") / f"{asset_id}.yaml"
    brief_path.parent.mkdir(parents=True, exist_ok=True)

    prompt_goal = build_prompt_goal(category, subject, style_tags, usage_scene, background, notes)
    brief = {
        "asset_id": asset_id,
        "asset_type": asset_type,
        "output_category": category,
        "usage_scene": usage_scene,
        "style_tags": style_tags,
        "target_resolution": resolution,
        "background": background,
        "variation_count": int(variation_count),
        "unity_import_type": "sprite_single",
        "delivery_format": "png",
        "prompt_goal": prompt_goal,
        "negative_constraints": [
            "blurry",
            "photorealistic",
            "text",
            "watermark",
            "background scene",
            "extra objects",
        ],
        "notes": notes,
    }

    brief_path.write_text(
        yaml.safe_dump(brief, allow_unicode=False, sort_keys=False),
        encoding="utf-8",
    )

    config_path = "config/local.yaml"
    build_command = [
        sys.executable,
        "scripts/pipeline/build_manifest.py",
        "--brief",
        brief_path.as_posix(),
        "--config",
        config_path,
    ]
    build_result = subprocess.run(build_command, check=True, capture_output=True, text=True)
    manifest_path = build_result.stdout.strip()

    if category == "ui":
        subprocess.run(
            [
                sys.executable,
                "scripts/ui/generate_ui_frame.py",
                "--manifest",
                manifest_path,
            ],
            check=True,
        )
    else:
        template_path = Path("workflows/comfyui") / f"{workflow}.template.json"
        run_command = [
            sys.executable,
            "scripts/comfyui/run_from_manifest.py",
            "--manifest",
            manifest_path,
            "--template",
            template_path.as_posix(),
            "--config",
            config_path,
        ]
        if smoke:
            run_command.extend(
                [
                    "--width",
                    "512",
                    "--height",
                    "512",
                    "--steps",
                    "12",
                    "--batch-size",
                    "1",
                ]
            )
        subprocess.run(run_command, check=True)

    print(f"brief: {brief_path.as_posix()}")
    print(f"manifest: {manifest_path}")


if __name__ == "__main__":
    main()
