import argparse
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODELS_DIR = PROJECT_ROOT / "models"


def resolve_model_path(model_arg: str) -> str:
    explicit_path = Path(model_arg)
    if explicit_path.exists():
        return str(explicit_path)

    local_model = MODELS_DIR / model_arg
    if local_model.exists():
        return str(local_model)

    if explicit_path.suffix == ".pt":
        raise SystemExit(
            f"未找到基础权重: {model_arg}\n"
            f"请先下载到 {MODELS_DIR}，例如运行：\n"
            f"python .\\scripts\\download_ultralytics_weight.py --name {model_arg}"
        )

    return model_arg


def str_to_bool(value: str) -> bool:
    return value.lower() == "true"


def normalize_cache(value: str):
    lowered = value.lower()
    if lowered == "false":
        return False
    if lowered == "true":
        return True
    return lowered


def detect_cuda_available() -> bool:
    try:
        import torch  # type: ignore
    except Exception:
        return False
    return bool(torch.cuda.is_available())


def apply_preset(args: argparse.Namespace) -> argparse.Namespace:
    preset = args.preset
    has_cuda = detect_cuda_available()

    if preset == "smoke":
        args.epochs = 1 if args.epochs is None else args.epochs
        args.imgsz = 320 if args.imgsz is None else args.imgsz
        args.batch = 8 if args.batch is None else args.batch
        args.workers = 0 if args.workers is None else args.workers
        args.fraction = 0.01 if args.fraction is None else args.fraction
        args.val = "false" if args.val is None else args.val
        args.amp = "false" if args.amp is None else args.amp
        args.cache = "disk" if args.cache is None else args.cache
        args.plots = "false" if args.plots is None else args.plots
    elif preset == "fast":
        args.epochs = 30 if args.epochs is None else args.epochs
        args.imgsz = 512 if args.imgsz is None else args.imgsz
        args.batch = 16 if args.batch is None else args.batch
        args.workers = 4 if args.workers is None else args.workers
        args.fraction = 1.0 if args.fraction is None else args.fraction
        args.val = "false" if args.val is None else args.val
        args.amp = "true" if args.amp is None else args.amp
        args.cache = "disk" if args.cache is None else args.cache
        args.plots = "false" if args.plots is None else args.plots
    elif preset == "balanced":
        args.epochs = 50 if args.epochs is None else args.epochs
        args.imgsz = 640 if args.imgsz is None else args.imgsz
        args.batch = 12 if args.batch is None else args.batch
        args.workers = 4 if args.workers is None else args.workers
        args.fraction = 1.0 if args.fraction is None else args.fraction
        args.val = "true" if args.val is None else args.val
        args.amp = "true" if args.amp is None else args.amp
        args.cache = "ram" if args.cache is None else args.cache
        args.plots = "false" if args.plots is None else args.plots
    else:
        args.epochs = 50 if args.epochs is None else args.epochs
        args.imgsz = 960 if args.imgsz is None else args.imgsz
        args.batch = 8 if args.batch is None else args.batch
        args.workers = (4 if has_cuda else 0) if args.workers is None else args.workers
        args.fraction = 1.0 if args.fraction is None else args.fraction
        args.val = "true" if args.val is None else args.val
        args.amp = ("true" if has_cuda else "false") if args.amp is None else args.amp
        args.cache = "disk" if args.cache is None else args.cache
        args.plots = "true" if args.plots is None else args.plots

    if args.device is None:
        args.device = "0" if has_cuda else "cpu"

    return args


def main() -> None:
    parser = argparse.ArgumentParser(description="训练 YOLO 安全帽识别模型。")
    parser.add_argument("--data", required=True, help="YOLO 数据集 yaml 路径")
    parser.add_argument("--model", default="yolov8n.pt", help="基础模型权重")
    parser.add_argument("--preset", choices=["smoke", "fast", "balanced", "full"], default="fast")
    parser.add_argument("--epochs", type=int)
    parser.add_argument("--imgsz", type=int)
    parser.add_argument("--batch", type=int, help="批大小")
    parser.add_argument("--workers", type=int, help="数据加载线程数")
    parser.add_argument("--device", help="训练设备，例如 cpu、0、0,1")
    parser.add_argument("--fraction", type=float, help="训练数据使用比例")
    parser.add_argument("--project", default="runs", help="训练输出根目录")
    parser.add_argument("--name", default="train", help="训练任务名称")
    parser.add_argument("--val", choices=["true", "false"], help="是否进行验证")
    parser.add_argument("--amp", choices=["true", "false"], help="是否启用 AMP")
    parser.add_argument("--cache", choices=["false", "true", "disk", "ram"], help="数据缓存模式")
    parser.add_argument("--plots", choices=["true", "false"], help="是否生成曲线图")
    parser.add_argument("--exist-ok", choices=["true", "false"], default="true", help="是否复用同名输出目录")
    args = parser.parse_args()
    args = apply_preset(args)

    try:
        from ultralytics import YOLO  # type: ignore
    except Exception as exc:
        raise SystemExit("未安装 ultralytics，请先安装 requirements-ml.txt 中的依赖。") from exc

    data_path = Path(args.data)
    if not data_path.exists():
        raise SystemExit(f"未找到数据配置文件: {data_path}")

    model_path = resolve_model_path(args.model)
    model = YOLO(model_path)
    model.train(
        data=str(data_path),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        device=args.device,
        fraction=args.fraction,
        project=args.project,
        name=args.name,
        val=str_to_bool(args.val),
        amp=str_to_bool(args.amp),
        cache=normalize_cache(args.cache),
        plots=str_to_bool(args.plots),
        exist_ok=str_to_bool(args.exist_ok),
    )


if __name__ == "__main__":
    main()
