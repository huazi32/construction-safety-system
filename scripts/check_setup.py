from app.database import init_db


def main() -> None:
    init_db()
    print("db-ok")


if __name__ == "__main__":
    main()
