from dataclasses import dataclass

import chess
import pygame


@dataclass(frozen=True)
class BoardGeometry:

    board_rect: pygame.Rect
    panel_rect: pygame.Rect
    square_size: int
    white_at_bottom: bool = True

    @classmethod
    def for_window(
        cls,
        window_size: tuple[int, int],
        *,
        white_at_bottom: bool = True,
        side_panel_width: int = 260,
        margin: int = 24,
    ) -> "BoardGeometry":

        width, height = window_size
        board_area_width = width - side_panel_width - margin * 3
        available_height = height - margin * 2
        board_size = max(8, min(board_area_width, available_height) // 8 * 8)
        square_size = board_size // 8

        board_x = margin + (board_area_width - board_size) // 2
        board_y = (height - board_size) // 2
        panel_x = width - side_panel_width - margin

        return cls(
            board_rect=pygame.Rect(board_x, board_y, board_size, board_size),
            panel_rect=pygame.Rect(
                panel_x,
                margin,
                side_panel_width,
                max(1, height - margin * 2),
            ),
            square_size=square_size,
            white_at_bottom=white_at_bottom,
        )

    def square_at(self, position: tuple[int, int]) -> chess.Square | None:
        """Convert a pixel position to a square, or return ``None`` outside."""

        if not self.board_rect.collidepoint(position):
            return None

        column = (position[0] - self.board_rect.left) // self.square_size
        row = (position[1] - self.board_rect.top) // self.square_size

        if self.white_at_bottom:
            file_index = column
            rank_index = 7 - row
        else:
            file_index = 7 - column
            rank_index = row

        return chess.square(file_index, rank_index)

    def rect_for(self, square: chess.Square) -> pygame.Rect:

        file_index = chess.square_file(square)
        rank_index = chess.square_rank(square)

        if self.white_at_bottom:
            column = file_index
            row = 7 - rank_index
        else:
            column = 7 - file_index
            row = rank_index

        return pygame.Rect(
            self.board_rect.left + column * self.square_size,
            self.board_rect.top + row * self.square_size,
            self.square_size,
            self.square_size,
        )
