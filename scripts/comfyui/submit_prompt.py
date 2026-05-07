#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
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
        description="Submit a rendered ComfyUI prompt JSON to the local /prompt endpoint."
    )
    parser.add_argument(
        "--config",
        default="config/local.yaml",
        help="Path to the local config YAML. Defaults to config/local.yaml.",
    )
    parser.add_argument(
        "--prompt-file",
        required=True,
        help="Path to the rendered workflow JSON file.",
    )
    parser.add_argument(
        "--client-id",
        default="aigc-art-generate",
        help="Optional client_id sent to ComfyUI.",
    )
    return parser.parse_args()


def load_yaml(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    if not isinstance(data, dict):
        raise SystemExit(f"Expected mapping in YAML file: {path}")
    return data


def main() -> None:
    args = parse_args()
    config = load_yaml(Path(args.config))
    prompt_graph = json.loads(Path(args.prompt_file).read_text(encoding="utf-8"))
    base_url = str(config.get("comfyui", {}).get("base_url", "http://127.0.0.1:8188")).rstrip("/")

    payload = json.dumps(
        {
            "prompt": prompt_graph,
            "client_id": args.client_id,
        }
    ).encode("utf-8")

    req = request.Request(
        url=f"{base_url}/prompt",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=30) as response:
            body = response.read().decode("utf-8")
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"HTTP {exc.code}: {details}") from exc

    print(body)


if __name__ == "__main__":
    main()
