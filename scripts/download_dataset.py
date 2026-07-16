import argparse
import io
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from urllib.request import urlopen


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_ROOT = PROJECT_ROOT / "datasets"
SFCHD_DRIVE_URL = "https://drive.google.com/uc?id=1-2z7r3J4sZdLvVt5mllvSEwAFO49Y-zj"


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def run_kaggle_download() -> None:
    target_dir = DATASET_ROOT / "sh17"
    ensure_dir(target_dir)
    command = [
        "kaggle",
        "datasets",
        "download",
        "-d",
        "ahmadmughees/sh17dataset",
        "-p",
        str(target_dir),
        "--unzip",
    ]
    try:
        subprocess.run(command, check=True)
    except FileNotFoundError as exc:
        raise SystemExit(
            "未找到 Kaggle CLI。请先安装 kaggle，并配置 API 凭据后再执行。"
        ) from exc
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            "Kaggle 数据集下载失败。请确认已配置 Kaggle API 凭据，并检查网络访问。"
        ) from exc


def download_zip(url: str, target_dir: Path, strip_root: bool = True) -> None:
    ensure_dir(target_dir)
    with urlopen(url) as response:
        payload = response.read()

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        for member in archive.infolist():
            raw_name = Path(member.filename)
            if member.is_dir():
                continue
            parts = raw_name.parts[1:] if strip_root and len(raw_name.parts) > 1 else raw_name.parts
            destination = target_dir.joinpath(*parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, destination.open("wb") as sink:
                shutil.copyfileobj(source, sink)


def download_pictor_repo() -> None:
    target_dir = DATASET_ROOT / "pictor-ppe"
    url = "https://codeload.github.com/ciber-lab/pictor-ppe/zip/refs/heads/master"
    download_zip(url, target_dir)


def download_sfchd() -> None:
    target_dir = DATASET_ROOT / "sfchd"
    ensure_dir(target_dir)
    archive_path = target_dir / "sfchd.zip"
    command = [
        sys.executable,
        "-m",
        "gdown",
        SFCHD_DRIVE_URL,
        "-O",
        str(archive_path),
    ]
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            "SFCHD 下载失败。请检查网络，或直接访问仓库 README 中的 Google Drive / 百度网盘链接。"
        ) from exc


def print_sources() -> None:
    print("可用数据源：")
    print("1. sh17")
    print("   来源: https://www.kaggle.com/datasets/ahmadmughees/sh17dataset")
    print("   说明: 17 类 PPE 标注数据集，适合做完整目标检测训练。")
    print("2. pictor-ppe")
    print("   来源: https://github.com/ciber-lab/pictor-ppe")
    print("   说明: 当前下载的是仓库内容和示例图片，适合演示联调，不是完整训练集。")
    print("3. sfchd")
    print("   来源: https://github.com/lijfrank/SFCHD-SCALE")
    print("   说明: 7 类安全帽/工装检测数据集，脚本会尝试通过 Google Drive 下载压缩包。")


def main() -> None:
    parser = argparse.ArgumentParser(description="Download public datasets for the construction safety system.")
    parser.add_argument(
        "--source",
        choices=["sh17", "pictor-ppe", "sfchd", "list"],
        default="list",
        help="Dataset source to download.",
    )
    args = parser.parse_args()

    ensure_dir(DATASET_ROOT)

    if args.source == "list":
        print_sources()
    elif args.source == "sh17":
        run_kaggle_download()
        print(f"SH17 已下载到: {DATASET_ROOT / 'sh17'}")
    elif args.source == "pictor-ppe":
        download_pictor_repo()
        print(f"Pictor-PPE 仓库内容已下载到: {DATASET_ROOT / 'pictor-ppe'}")
    elif args.source == "sfchd":
        download_sfchd()
        print(f"SFCHD 压缩包已下载到: {DATASET_ROOT / 'sfchd'}")
    else:
        raise SystemExit("不支持的数据源。")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
