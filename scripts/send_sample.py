import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send an incident sample to the copilot")
    parser.add_argument(
        "--url",
        default=os.getenv(
            "INCIDENT_WEBHOOK_URL",
            "http://localhost:5678/webhook/incident-copilot",
        ),
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=Path("samples/incident-http-down.json"),
    )
    parser.add_argument(
        "--token",
        default=os.getenv(
            "INCIDENT_WEBHOOK_TOKEN",
            "local-development-token-change-me",
        ),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    payload = json.loads(args.file.read_text(encoding="utf-8"))
    request = urllib.request.Request(
        args.url,
        data=json.dumps(payload).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Incident-Token": args.token,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=35) as response:
            result = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        print(exc.read().decode(), file=sys.stderr)
        return 1
    except urllib.error.URLError as exc:
        print(f"request failed: {exc.reason}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
