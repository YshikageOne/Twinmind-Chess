from dataclasses import dataclass

import chess

from twinmind_chess.core.status import GameStatus, status_for


@dataclass(frozen=True)
class MoveFeedback:
    #The UI uses this metadata for animation and sound, not for chess rules.
    move: chess.Move
    capture: bool
    castle: bool
    promotion: bool
    check: bool
    terminal: bool


class GameSession:
    #UI ask this what's legal

    def __init__(self, board: chess.Board | None = None) -> None:
        self._board = board.copy(stack=True) if board is not None else chess.Board()
        self.last_move_feedback: MoveFeedback | None = None

    @property
    def board(self) -> chess.Board:
        #return the live board for read-only rendering and inspection.
        return self._board

    @property
    def last_move(self) -> chess.Move | None:

        return self._board.peek() if self._board.move_stack else None

    @property
    def status(self) -> GameStatus:

        return status_for(self._board)

    def legal_destinations(
        self,
        from_square: chess.Square,
    ) -> tuple[chess.Square, ...]:

        destinations = {
            move.to_square
            for move in self._board.legal_moves
            if move.from_square == from_square
        }
        return tuple(sorted(destinations))

    def requires_promotion(
        self,
        from_square: chess.Square,
        to_square: chess.Square,
    ) -> bool:

        return any(
            move.from_square == from_square
            and move.to_square == to_square
            and move.promotion is not None
            for move in self._board.legal_moves
        )

    def submit_move(
        self,
        from_square: chess.Square,
        to_square: chess.Square,
        promotion: chess.PieceType | None = None,
    ) -> bool:

        if self.status.terminal:
            return False

        candidate = chess.Move(from_square, to_square, promotion=promotion)
        if candidate not in self._board.legal_moves:
            return False

        #Capture and castling must be checked before push because the board
        #changes as soon as python-chess accepts the move.
        capture = self._board.is_capture(candidate)
        castle = self._board.is_castling(candidate)
        self._board.push(candidate)
        self.last_move_feedback = MoveFeedback(
            move=candidate,
            capture=capture,
            castle=castle,
            promotion=candidate.promotion is not None,
            check=self._board.is_check(),
            terminal=self.status.terminal,
        )
        return True

    def undo(self) -> bool:
        if not self._board.move_stack:
            return False
        self._board.pop()
        self.last_move_feedback = None
        return True

    def restart(self) -> None:
        self._board.reset()
        self.last_move_feedback = None
