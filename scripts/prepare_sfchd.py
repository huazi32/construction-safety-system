import argparse
import os
import shutil
import zipfile
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_ROOT = PROJECT_ROOT / "datasets" / "sfchd"
ARCHIVE_PATH = DATASET_ROOT / "sfchd.zip"
RAW_ROOT = DATASET_ROOT / "QY_final_dataset"
FULL_PREPARED_ROOT = DATASET_ROOT / "prepared"
FOCUSED_PREPARED_ROOT = DATASET_ROOT / "prepared_helmet_person"


def ensure_exists(path: Path, message: str) -> None:
    if not path.exists():
        raise SystemExit(message)


def extract_archive(force: bool = False) -> None:
    ensure_exists(ARCHIVE_PATH, f"未找到压缩包: {ARCHIVE_PATH}")
    if RAW_ROOT.exists() and not force:
        return

    with zipfile.ZipFile(ARCHIVE_PATH) as archive:
        archive.extractall(DATASET_ROOT)


def safe_link_or_copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def read_lines(path: Path) -> list[str]:
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def resolve_class_mode(class_names: list[str], class_mode: str) -> tuple[Path, list[str], dict[int, int] | None, Path]:
    if class_mode == "full":
        return FULL_PREPARED_ROOT, class_names, None, DATASET_ROOT / "sfchd.yaml"

    focused_names = ["person", "helmet"]
    name_to_index = {name: index for index, name in enumerate(class_names)}
    missing = [name for name in focused_names if name not in name_to_index]
    if missing:
        raise SystemExit(f"聚焦模式所需的类别缺失: {missing}")

    class_mapping = {name_to_index["person"]: 0, name_to_index["helmet"]: 1}
    return (
        FOCUSED_PREPARED_ROOT,
        focused_names,
        class_mapping,
        DATASET_ROOT / "sfchd_helmet_person.yaml",
    )


def rewrite_label_file(source: Path, target: Path, class_mapping: dict[int, int] | None) -> int:
    if class_mapping is None:
        safe_link_or_copy(source, target)
        return len(read_lines(source))

    rewritten_lines: list[str] = []
    for line in read_lines(source):
        parts = line.split()
        if len(parts) != 5:
            continue

        class_id = int(float(parts[0]))
        if class_id not in class_mapping:
            continue

        parts[0] = str(class_mapping[class_id])
        rewritten_lines.append(" ".join(parts))

    if not rewritten_lines:
        return 0

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(rewritten_lines) + "\n", encoding="utf-8")
    return len(rewritten_lines)


def rewrite_split(split: str, prepared_root: Path, class_mapping: dict[int, int] | None) -> tuple[int, int, int]:
    images_dir = RAW_ROOT / "images"
    labels_dir = RAW_ROOT / "yolo" / split
    prepared_images = prepared_root / "images" / split
    prepared_labels = prepared_root / "labels" / split

    ensure_exists(images_dir, f"未找到图片目录: {images_dir}")
    ensure_exists(labels_dir, f"未找到标签目录: {labels_dir}")

    if split == "val":
        index_path = RAW_ROOT / "yolo" / "val.txt"
        image_names = [Path(line).name for line in read_lines(index_path)]
    else:
        image_names = [f"{label.stem}.jpg" for label in labels_dir.glob("*.txt")]

    copied = 0
    missing = 0
    skipped = 0
    for image_name in image_names:
        image_path = images_dir / image_name
        label_path = labels_dir / f"{Path(image_name).stem}.txt"
        if not image_path.exists() or not label_path.exists():
            missing += 1
            continue

        kept_labels = rewrite_label_file(label_path, prepared_labels / label_path.name, class_mapping)
        if kept_labels == 0:
            skipped += 1
            continue

        safe_link_or_copy(image_path, prepared_images / image_name)
        copied += 1

    return copied, missing, skipped


def write_yaml(prepared_root: Path, yaml_path: Path, class_names: list[str]) -> Path:
    content = "\n".join(
        [
            f"path: {prepared_root.as_posix()}",
            "train: images/train",
            "val: images/val",
            f"nc: {len(class_names)}",
            "names:",
            *[f"  {index}: {name}" for index, name in enumerate(class_names)],
            "",
        ]
    )
    yaml_path.write_text(content, encoding="utf-8")
    return yaml_path


def main() -> None:
    parser = argparse.ArgumentParser(description="将 SFCHD 数据集整理为 YOLO 目录结构。")
    parser.add_argument("--force-extract", action="store_true", help="重新解压原始数据集压缩包。")
    parser.add_argument("--reset-prepared", action="store_true", help="删除并重建整理后的目录。")
    parser.add_argument(
        "--class-mode",
        choices=["full", "helmet-person"],
        default="full",
        help="准备完整数据集或仅包含 person + helmet 的聚焦数据集。",
    )
    args = parser.parse_args()

    extract_archive(force=args.force_extract)
    classes_path = RAW_ROOT / "classes.txt"
    ensure_exists(classes_path, f"未找到类别文件: {classes_path}")

    class_names = read_lines(classes_path)
    prepared_root, output_names, class_mapping, yaml_path = resolve_class_mode(class_names, args.class_mode)
    prepared_root.mkdir(parents=True, exist_ok=True)

    if args.reset_prepared and prepared_root.exists():
        shutil.rmtree(prepared_root)
        prepared_root.mkdir(parents=True, exist_ok=True)

    train_count, train_missing, train_skipped = rewrite_split("train", prepared_root, class_mapping)
    val_count, val_missing, val_skipped = rewrite_split("val", prepared_root, class_mapping)
    yaml_path = write_yaml(prepared_root, yaml_path, output_names)

    print(f"类别模式: {args.class_mode}")
    print(f"训练集图片数: {train_count}")
    print(f"验证集图片数: {val_count}")
    print(f"训练集缺失配对: {train_missing}")
    print(f"验证集缺失配对: {val_missing}")
    print(f"训练集跳过标签: {train_skipped}")
    print(f"验证集跳过标签: {val_skipped}")
    print(f"数据集配置: {yaml_path}")


if __name__ == "__main__":
    main()
