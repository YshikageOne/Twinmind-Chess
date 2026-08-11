from pathlib import Path

import pygame


class AssetError(RuntimeError):
    """Explain which required image prevents the interface from starting."""

SYMBOL_TO_FILENAME = {
    "K": "white_king.png",
    "Q": "white_queen.png",
    "R": "white_rook.png",
    "B": "white_bishop.png",
    "N": "white_knight.png",
    "P": "white_pawn.png",
    "k": "black_king.png",
    "q": "black_queen.png",
    "r": "black_rook.png",
    "b": "black_bishop.png",
    "n": "black_knight.png",
    "p": "black_pawn.png",
}


def required_piece_names() -> tuple[str, ...]:

    return tuple(SYMBOL_TO_FILENAME.values())


def validate_piece_directory(path: Path) -> None:

    for filename in required_piece_names():
        image_path = path / filename
        if not image_path.is_file():
            raise AssetError(f"Required chess piece is missing: {image_path}")
        try:
            image = pygame.image.load(image_path)
        except (pygame.error, OSError) as error:
            raise AssetError(
                f"Could not read chess piece image: {image_path}"
            ) from error
        if image.get_width() < 512 or image.get_height() < 512:
            raise AssetError(
                f"Low-resolution chess piece: {image_path}; expected at least 512x512"
            )


class PieceImages:

    def __init__(self, piece_directory: Path) -> None:
        validate_piece_directory(piece_directory)
        self._sources = {
            symbol: pygame.image.load(piece_directory / filename).convert_alpha()
            for symbol, filename in SYMBOL_TO_FILENAME.items()
        }
        self._scaled: dict[tuple[str, int], pygame.Surface] = {}

    def get(self, symbol: str, square_size: int) -> pygame.Surface:
        key = (symbol, square_size)
        if key not in self._scaled:
            piece_size = max(1, round(square_size * 0.9))
            self._scaled[key] = pygame.transform.smoothscale(
                self._sources[symbol],
                (piece_size, piece_size),
            )
        return self._scaled[key]
