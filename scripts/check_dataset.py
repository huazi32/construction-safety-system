import argparse

from ultralytics.data.utils import check_det_dataset


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate a YOLO detection dataset config.")
    parser.add_argument("--data", required=True, help="Path to the dataset yaml file.")
    args = parser.parse_args()

    data = check_det_dataset(args.data)
    print(f"nc: {data['nc']}")
    print(f"train: {data['train']}")
    print(f"val: {data['val']}")


if __name__ == "__main__":
    main()
