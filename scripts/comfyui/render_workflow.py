#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

PLACEHOLDER_PATTERN = re.compile(r"^\{\{([a-zA-Z0-9_]+)\}\}$")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render a placeholder-based ComfyUI workflow template from a manifest."
    )
    parser.add_argument("--manifest", required=True, help="Path to a manifest JSON file.")
    parser.add_argument("--template", required=True, help="Path to a workflow template JSON file.")
    parser.add_argument("--output", required=True, help="Path to the rendered workflow JSON file.")
    parser.add_argument("--seed", type=int, help="Optional explicit seed override.")
    parser.add_argument("--width", type=int, help="Optional width override.")
    parser.add_argument("--height", type=int, help="Optional height override.")
    parser.add_argument("--steps", type=int, help="Optional steps override.")
    parser.add_argument("--cfg", type=float, help="Optional cfg override.")
    parser.add_argument("--batch-size", type=int, help="Optional batch size override.")
    return parser.parse_args()


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected top-level JSON object in {path}")
    return data


def build_context(manifest: dict, args: argparse.Namespace) -> dict:
    generator = manifest.get("generator", {})
    prompt = manifest.get("prompt", {})
    outputs = manifest.get("outputs", {})
    asset_spec = manifest.get("asset_spec", {})

    seed = args.seed if args.seed is not None else random.randint(1, 2**31 - 1)

    return {
        "asset_id": manifest.get("asset_id", ""),
        "run_id": manifest.get("run_id", ""),
        "checkpoint_name": generator.get("model", ""),
        "positive_prompt": prompt.get("positive", ""),
        "negative_prompt": prompt.get("negative", ""),
        "seed": seed,
        "steps": args.steps if args.steps is not None else generator.get("steps", 28),
        "cfg": args.cfg if args.cfg is not None else generator.get("cfg", 7.0),
        "sampler": generator.get("sampler", "euler"),
        "scheduler": generator.get("scheduler", "normal"),
        "batch_size": args.batch_size if args.batch_size is not None else generator.get("batch_size", 1),
        "width": args.width if args.width is not None else asset_spec.get("width", 1024),
        "height": args.height if args.height is not None else asset_spec.get("height", 1024),
        "filename_prefix": outputs.get("filename_prefix", ""),
    }


def replace_placeholders(value, context: dict):
    if isinstance(value, dict):
        return {key: replace_placeholders(inner, context) for key, inner in value.items()}
    if isinstance(value, list):
        return [replace_placeholders(item, context) for item in value]
    if not isinstance(value, str):
        return value

    match = PLACEHOLDER_PATTERN.match(value)
    if match:
        key = match.group(1)
        if key not in context:
            raise SystemExit(f"Missing placeholder value for {key}")
        return context[key]

    result = value
    for key, replacement in context.items():
        result = result.replace(f"{{{{{key}}}}}", str(replacement))
    return result


def main() -> None:
    args = parse_args()
    manifest = load_json(Path(args.manifest))
    template = load_json(Path(args.template))
    context = build_context(manifest, args)

    rendered = replace_placeholders(template, context)
    manifest["generator"]["seed"] = context["seed"]
    manifest["generator"]["steps"] = context["steps"]
    manifest["generator"]["cfg"] = context["cfg"]
    manifest["generator"]["batch_size"] = context["batch_size"]
    manifest["asset_spec"]["width"] = context["width"]
    manifest["asset_spec"]["height"] = context["height"]

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(rendered, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    manifest_path = Path(args.manifest)
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    latest_path = manifest_path.parent / "latest.json"
    if latest_path.exists() and latest_path != manifest_path:
        latest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    print(output_path.as_posix())


if __name__ == "__main__":
    main()
