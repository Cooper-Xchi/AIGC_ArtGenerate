#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover - runtime guidance
    raise SystemExit(
        "Missing dependency: PyYAML. Install with `python3 -m pip install -r requirements.txt`."
    ) from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a manifest from an asset brief and local config."
    )
    parser.add_argument("--brief", required=True, help="Path to the asset brief YAML.")
    parser.add_argument(
        "--config",
        default="config/local.yaml",
        help="Path to the local config YAML. Defaults to config/local.yaml.",
    )
    parser.add_argument(
        "--output",
        help="Optional explicit output manifest path. Defaults to manifest_root/<asset_id>/<run_id>.json.",
    )
    parser.add_argument(
        "--run-id",
        help="Optional explicit run id. Defaults to a UTC timestamp.",
    )
    return parser.parse_args()


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected mapping in YAML file: {path}")
    return data


def utc_run_id() -> str:
    return datetime.now(UTC).strftime("run_%Y%m%dT%H%M%SZ")


def normalize_prompt(brief: dict) -> tuple[str, str]:
    goal = str(brief.get("prompt_goal", "")).strip().rstrip(".")
    style_tags = brief.get("style_tags", []) or []
    background = str(brief.get("background", "")).strip()
    usage_scene = str(brief.get("usage_scene", "")).strip()

    style_text = ", ".join(str(tag).strip() for tag in style_tags if str(tag).strip())
    positive_parts = [goal]
    if style_text:
        positive_parts.append(f"style: {style_text}")
    if usage_scene:
        positive_parts.append(f"usage scene: {usage_scene}")
    if background:
        positive_parts.append(f"background: {background}")

    negative_constraints = brief.get("negative_constraints", []) or []
    negative = ", ".join(
        str(item).strip() for item in negative_constraints if str(item).strip()
    )
    positive = ". ".join(part for part in positive_parts if part)
    return positive, negative


def parse_resolution(value: str, fallback_width: int, fallback_height: int) -> tuple[int, int]:
    text = str(value or "").lower().strip()
    text = text.replace("*", "x").replace("×", "x")
    if "x" not in text:
        return fallback_width, fallback_height
    left, right = text.split("x", 1)
    try:
        return int(left), int(right)
    except ValueError:
        return fallback_width, fallback_height


def ensure_parent(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)


def slugify(value: str) -> str:
    text = "".join(ch.lower() if ch.isalnum() else "_" for ch in value.strip())
    while "__" in text:
        text = text.replace("__", "_")
    return text.strip("_") or "misc"


def main() -> None:
    args = parse_args()
    brief_path = Path(args.brief)
    config_path = Path(args.config)

    brief = load_yaml(brief_path)
    config = load_yaml(config_path)

    defaults = config.get("defaults", {})
    paths = config.get("paths", {})

    run_id = args.run_id or utc_run_id()
    asset_id = str(brief["asset_id"]).strip()
    width, height = parse_resolution(
        brief.get("target_resolution"),
        int(defaults.get("width", 1024)),
        int(defaults.get("height", 1024)),
    )
    positive_prompt, negative_prompt = normalize_prompt(brief)

    generated_root = Path(paths.get("generated_root", "assets/generated"))
    approved_root = Path(paths.get("approved_root", "assets/approved"))
    manifest_root = Path(paths.get("manifest_root", "pipeline/manifests"))
    project_output_root = Path(paths.get("project_output_root", "asset_output"))
    output_category = slugify(str(brief.get("output_category") or brief.get("asset_type") or "misc"))

    output_path = (
        Path(args.output)
        if args.output
        else manifest_root / asset_id / f"{run_id}.json"
    )
    latest_path = manifest_root / asset_id / "latest.json"

    generated_dir = generated_root / asset_id / run_id
    approved_dir = approved_root / asset_id
    if output_category == "ui":
        project_output_dir = project_output_root / output_category
    else:
        project_output_dir = project_output_root / output_category / asset_id / run_id
    submitted_at = datetime.now(UTC).replace(microsecond=0).isoformat()

    manifest = {
        "asset_id": asset_id,
        "run_id": run_id,
        "source_brief": brief_path.as_posix(),
        "asset_type": brief.get("asset_type", "unknown"),
        "output_category": output_category,
        "status": "draft",
        "generator": {
            "provider": defaults.get("provider", "comfyui"),
            "model": defaults.get("model", "unset"),
            "workflow": defaults.get("workflow", "unset"),
            "seed": 0,
            "steps": int(defaults.get("steps", 28)),
            "cfg": float(defaults.get("cfg", 7.0)),
            "sampler": defaults.get("sampler", "euler"),
            "scheduler": defaults.get("scheduler", "normal"),
            "batch_size": int(brief.get("variation_count", 1)),
        },
        "prompt": {
            "positive": positive_prompt,
            "negative": negative_prompt,
        },
        "outputs": {
            "generated_dir": generated_dir.as_posix(),
            "approved_dir": approved_dir.as_posix(),
            "project_output_dir": project_output_dir.as_posix(),
            "delivery_format": brief.get("delivery_format", "png"),
            "filename_prefix": f"{asset_id}/{run_id}/{asset_id}",
            "collected_files": [],
        },
        "asset_spec": {
            "usage_scene": brief.get("usage_scene"),
            "style_tags": brief.get("style_tags", []),
            "background": brief.get("background"),
            "width": width,
            "height": height,
            "variation_count": int(brief.get("variation_count", 1)),
        },
        "unity_import": {
            "texture_type": "Sprite",
            "sprite_mode": "Single",
            "pixels_per_unit": 100,
            "filter_mode": "Bilinear",
            "compression": "Normal",
        },
        "review": {
            "approved_by": None,
            "approved_at": None,
            "notes": brief.get("notes", ""),
        },
        "timestamps": {
            "created_at": submitted_at,
        },
    }

    ensure_parent(output_path)
    latest_path.parent.mkdir(parents=True, exist_ok=True)

    payload = json.dumps(manifest, ensure_ascii=False, indent=2)
    output_path.write_text(payload + "\n", encoding="utf-8")
    latest_path.write_text(payload + "\n", encoding="utf-8")

    print(output_path.as_posix())


if __name__ == "__main__":
    main()
