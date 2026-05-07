#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render a ComfyUI workflow from a manifest and submit it to the local server."
    )
    parser.add_argument("--manifest", required=True, help="Path to the manifest JSON file.")
    parser.add_argument("--template", required=True, help="Path to the workflow template JSON file.")
    parser.add_argument(
        "--config",
        default="config/local.yaml",
        help="Path to the local config YAML. Defaults to config/local.yaml.",
    )
    parser.add_argument("--seed", type=int, help="Optional seed override.")
    parser.add_argument(
        "--start-server",
        action="store_true",
        help="Start the ComfyUI desktop app before submitting.",
    )
    parser.add_argument("--width", type=int, help="Optional width override.")
    parser.add_argument("--height", type=int, help="Optional height override.")
    parser.add_argument("--steps", type=int, help="Optional steps override.")
    parser.add_argument("--cfg", type=float, help="Optional cfg override.")
    parser.add_argument("--batch-size", type=int, help="Optional batch size override.")
    parser.add_argument(
        "--wait-timeout",
        type=int,
        default=900,
        help="Seconds to wait for ComfyUI completion and file collection.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    manifest_path = Path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    asset_id = manifest.get("asset_id", "unknown_asset")
    run_id = manifest.get("run_id", "run")

    output_path = Path("output") / asset_id / f"{run_id}.workflow.json"

    if args.start_server:
        subprocess.run(
            [
                sys.executable,
                "scripts/comfyui/start_server.py",
                "--config",
                args.config,
            ],
            check=True,
        )

    render_command = [
        sys.executable,
        "scripts/comfyui/render_workflow.py",
        "--manifest",
        args.manifest,
        "--template",
        args.template,
        "--output",
        output_path.as_posix(),
    ]
    if args.seed is not None:
        render_command.extend(["--seed", str(args.seed)])
    if args.width is not None:
        render_command.extend(["--width", str(args.width)])
    if args.height is not None:
        render_command.extend(["--height", str(args.height)])
    if args.steps is not None:
        render_command.extend(["--steps", str(args.steps)])
    if args.cfg is not None:
        render_command.extend(["--cfg", str(args.cfg)])
    if args.batch_size is not None:
        render_command.extend(["--batch-size", str(args.batch_size)])
    subprocess.run(render_command, check=True)

    submit_command = [
        sys.executable,
        "scripts/comfyui/submit_prompt.py",
        "--config",
        args.config,
        "--prompt-file",
        output_path.as_posix(),
    ]
    submit_result = subprocess.run(submit_command, check=True, capture_output=True, text=True)
    if submit_result.stdout:
        print(submit_result.stdout.strip())

    response = json.loads(submit_result.stdout)
    prompt_id = response["prompt_id"]

    collect_command = [
        sys.executable,
        "scripts/comfyui/collect_outputs.py",
        "--manifest",
        args.manifest,
        "--prompt-id",
        prompt_id,
        "--config",
        args.config,
        "--timeout",
        str(args.wait_timeout),
    ]
    subprocess.run(collect_command, check=True)

    print(output_path.as_posix())


if __name__ == "__main__":
    main()
