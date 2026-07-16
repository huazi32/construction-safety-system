import argparse
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"
BASE_URL = "https://github.com/ultralytics/assets/releases/download/v8.3.0"


def download_with_curl(url: str, target: Path) -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    command = [
        "curl.exe",
        "-L",
        "--ssl-no-revoke",
        "-o",
        str(target),
        url,
    ]
    try:
        subprocess.run(command, check=True)
    except FileNotFoundError as exc:
        raise SystemExit("未找到 curl.exe，无法自动下载基础权重。") from exc
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"下载失败: {url}") from exc


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Ultralytics pretrained YOLO weights on Windows.")
    parser.add_argument("--name", default="yolov8n.pt", help="Weight filename, e.g. yolov8n.pt")
    args = parser.parse_args()

    target = MODELS_DIR / args.name
    if target.exists():
        print(f"权重已存在: {target}")
        return

    url = f"{BASE_URL}/{args.name}"
    download_with_curl(url, target)
    print(f"已下载到: {target}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
