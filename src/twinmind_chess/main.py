from twinmind_chess.ui.app import run
from twinmind_chess.ui.assets import AssetError


def main() -> None:

    try:
        run()
    except AssetError as error:
        print(f"Twinmind Chess could not start: {error}")


if __name__ == "__main__":
    main()
