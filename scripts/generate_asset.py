#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate one asset from its brief with a short command."
    )
    parser.add_argument("asset_id", help="Asset id, matching pipeline/briefs/<asset_id>.yaml")
    parser.add_argument(
        "--config",
        default="config/local.yaml",
        help="Path to local config YAML. Defaults to config/local.yaml.",
    )
    parser.add_argument(
        "--smoke",
        action="store_true",
        help="Run a faster validation job using 512x512, 12 steps, batch size 1.",
    )
    parser.add_argument("--seed", type=int, help="Optional seed override.")
    parser.add_argument(
        "--start-server",
        action="store_true",
        help="Start ComfyUI before submitting the job.",
    )
    return parser.parse_args()


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected JSON object in {path}")
    return data


def main() -> None:
    args = parse_args()
    asset_id = args.asset_id
    brief_path = Path("pipeline/briefs") / f"{asset_id}.yaml"
    if not brief_path.exists():
        raise SystemExit(f"Brief not found: {brief_path}")

    build_command = [
        sys.executable,
        "scripts/pipeline/build_manifest.py",
        "--brief",
        brief_path.as_posix(),
        "--config",
        args.config,
    ]
    build_result = subprocess.run(build_command, check=True, capture_output=True, text=True)
    manifest_path = Path(build_result.stdout.strip())
    manifest = load_json(manifest_path)

    workflow_name = manifest.get("generator", {}).get("workflow", "prop_icon_basic")
    template_path = Path("workflows/comfyui") / f"{workflow_name}.template.json"
    if not template_path.exists():
        raise SystemExit(f"Workflow template not found: {template_path}")

    run_command = [
        sys.executable,
        "scripts/comfyui/run_from_manifest.py",
        "--manifest",
        manifest_path.as_posix(),
        "--template",
        template_path.as_posix(),
        "--config",
        args.config,
    ]
    if args.seed is not None:
        run_command.extend(["--seed", str(args.seed)])
    if args.start_server:
        run_command.append("--start-server")
    if args.smoke:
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

    print(manifest_path.as_posix())


if __name__ == "__main__":
    main()

