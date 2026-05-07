#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path
from urllib import request

try:
    import yaml
except ImportError as exc:  # pragma: no cover - runtime guidance
    raise SystemExit(
        "Missing dependency: PyYAML. Install with `python3 -m pip install -r requirements.txt`."
    ) from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Collect generated images from ComfyUI output back into the project asset_output tree."
    )
    parser.add_argument("--manifest", required=True, help="Path to the manifest JSON file.")
    parser.add_argument("--prompt-id", required=True, help="Prompt id returned by ComfyUI.")
    parser.add_argument(
        "--config",
        default="config/local.yaml",
        help="Path to the local config YAML. Defaults to config/local.yaml.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=900,
        help="Seconds to wait for prompt completion before failing.",
    )
    parser.add_argument(
        "--poll-interval",
        type=int,
        default=5,
        help="Seconds between history polling attempts.",
    )
    return parser.parse_args()


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected mapping in YAML file: {path}")
    return data


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected JSON object in {path}")
    return data


def fetch_history(base_url: str, prompt_id: str) -> dict:
    with request.urlopen(f"{base_url.rstrip('/')}/history/{prompt_id}", timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def wait_for_completion(base_url: str, prompt_id: str, timeout: int, poll_interval: int) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        history = fetch_history(base_url, prompt_id)
        entry = history.get(prompt_id)
        if entry and entry.get("status", {}).get("completed"):
            return entry
        time.sleep(poll_interval)
    raise SystemExit(f"Timed out waiting for prompt completion: {prompt_id}")


def collect_image_paths(entry: dict, comfy_output_dir: Path) -> list[Path]:
    outputs = entry.get("outputs", {})
    collected: list[Path] = []
    for node_output in outputs.values():
        for image in node_output.get("images", []):
            subfolder = image.get("subfolder", "")
            filename = image.get("filename", "")
            collected.append(comfy_output_dir / subfolder / filename)
    return collected


def main() -> None:
    args = parse_args()
    manifest_path = Path(args.manifest)
    manifest = load_json(manifest_path)
    config = load_yaml(Path(args.config))

    base_url = str(config.get("comfyui", {}).get("base_url", "http://127.0.0.1:8000"))
    comfy_output_dir = Path(str(config.get("comfyui", {}).get("output_dir", "")))
    project_output_dir = Path(str(manifest.get("outputs", {}).get("project_output_dir", "")))
    project_output_dir.mkdir(parents=True, exist_ok=True)

    entry = wait_for_completion(base_url, args.prompt_id, args.timeout, args.poll_interval)
    source_paths = collect_image_paths(entry, comfy_output_dir)

    copied_files: list[str] = []
    for source_path in source_paths:
        if not source_path.exists():
            raise SystemExit(f"Expected output file not found: {source_path}")
        destination = project_output_dir / source_path.name
        shutil.copy2(source_path, destination)
        copied_files.append(destination.as_posix())

    manifest["status"] = "generated"
    manifest["outputs"]["comfyui_files"] = [path.as_posix() for path in source_paths]
    manifest["outputs"]["collected_files"] = copied_files
    manifest.setdefault("generator", {})["prompt_id"] = args.prompt_id
    manifest.setdefault("timestamps", {})["generated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    payload = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    manifest_path.write_text(payload, encoding="utf-8")
    latest_path = manifest_path.parent / "latest.json"
    latest_path.write_text(payload, encoding="utf-8")

    print("\n".join(copied_files))


if __name__ == "__main__":
    main()

