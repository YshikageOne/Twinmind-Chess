from dataclasses import dataclass

import chess


@dataclass(frozen=True)
class MoveAnimation:
    piece_symbol: str
    start_position: tuple[float, float]
    end_position: tuple[float, float]
    start_time: int
    duration_ms: int
    hidden_square: chess.Square
    plays_sound: bool

    @classmethod
    def accepted(
        cls,
        piece_symbol: str,
        from_square: chess.Square,
        to_square: chess.Square,
        start_position: tuple[float, float],
        end_position: tuple[float, float],
        start_time: int,
    ) -> "MoveAnimation":
        del from_square  #The pushed board only needs its destination hidden.
        return cls(
            piece_symbol,
            start_position,
            end_position,
            start_time,
            150,
            to_square,
            True,
        )

    @classmethod
    def returning(
        cls,
        piece_symbol: str,
        source_square: chess.Square,
        start_position: tuple[float, float],
        end_position: tuple[float, float],
        start_time: int,
    ) -> "MoveAnimation":
        return cls(
            piece_symbol,
            start_position,
            end_position,
            start_time,
            120,
            source_square,
            False,
        )

    def position_at(self, now: int) -> tuple[float, float]:
        progress = (now - self.start_time) / self.duration_ms
        progress = max(0.0, min(1.0, progress))
        start_x, start_y = self.start_position
        end_x, end_y = self.end_position
        return (
            start_x + (end_x - start_x) * progress,
            start_y + (end_y - start_y) * progress,
        )

    def is_complete(self, now: int) -> bool:
        return now >= self.start_time + self.duration_ms


class AnimationController:
    def __init__(self) -> None:
        self.active: MoveAnimation | None = None

    def start(self, animation: MoveAnimation) -> None:
        self.active = animation

    def update(self, now: int) -> MoveAnimation | None:
        if self.active is None or not self.active.is_complete(now):
            return None
        completed = self.active
        self.active = None
        return completed

    def cancel(self) -> None:
        self.active = None
