#!/usr/bin/env python3

from __future__ import annotations

import argparse
import subprocess
import time
from pathlib import Path
from urllib import error, request

try:
    import yaml
except ImportError as exc:  # pragma: no cover - runtime guidance
    raise SystemExit(
        "Missing dependency: PyYAML. Install with `python3 -m pip install -r requirements.txt`."
    ) from exc


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Start the local ComfyUI desktop app and wait until the API becomes reachable."
    )
    parser.add_argument(
        "--config",
        default="config/local.yaml",
        help="Path to the local config YAML. Defaults to config/local.yaml.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=60,
        help="Seconds to wait for the API to become reachable.",
    )
    return parser.parse_args()


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected mapping in YAML file: {path}")
    return data


def wait_for_server(base_url: str, timeout: int) -> bool:
    deadline = time.time() + timeout
    url = f"{base_url.rstrip('/')}/system_stats"
    while time.time() < deadline:
        try:
            with request.urlopen(url, timeout=5) as response:
                if response.status == 200:
                    return True
        except (error.URLError, TimeoutError):
            time.sleep(2)
    return False


def main() -> None:
    args = parse_args()
    config = load_yaml(Path(args.config))
    comfyui = config.get("comfyui", {})
    base_url = str(comfyui.get("base_url", "http://127.0.0.1:8000"))
    desktop_app_path = str(comfyui.get("desktop_app_path", "/Applications/ComfyUI.app"))

    subprocess.run(["open", "-a", desktop_app_path], check=True)

    if not wait_for_server(base_url, args.timeout):
        raise SystemExit(f"ComfyUI did not become reachable within {args.timeout}s at {base_url}")

    print(base_url)


if __name__ == "__main__":
    main()

