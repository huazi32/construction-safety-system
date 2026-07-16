import argparse
import shutil
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Copy the best trained weight into the app model path."
    )
    parser.add_argument(
        "--run-dir", required=True, help="Training run directory, e.g. runs/gpu_balanced"
    )
    parser.add_argument("--target", default="models/ppe_yolo.pt", help="Target model path")
    args = parser.parse_args()

    run_dir = Path(args.run_dir)
    best_weight = run_dir / "weights" / "best.pt"
    if not best_weight.exists():
        raise SystemExit(f"best.pt was not found: {best_weight}")

    target_path = Path(args.target)
    target_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copy2(best_weight, target_path)
        print(f"Copied best weight to: {target_path}")
    except PermissionError:
        print(f"Permission denied while copying to {target_path}. Keeping weight at: {best_weight}")


if __name__ == "__main__":
    main()
