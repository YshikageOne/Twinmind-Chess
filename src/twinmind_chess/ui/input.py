from dataclasses import dataclass
from enum import Enum, auto

import chess

from twinmind_chess.core.session import GameSession


class InputResult(Enum):

    IGNORED = auto()
    SELECTION_CHANGED = auto()
    MOVE_MADE = auto()
    PROMOTION_REQUIRED = auto()


@dataclass(frozen=True)
class PendingPromotion:

    from_square: chess.Square
    to_square: chess.Square
    display_position: tuple[int, int] | None = None


@dataclass
class DragState:
    source_square: chess.Square
    piece_symbol: str
    start_position: tuple[int, int]
    cursor_position: tuple[int, int]
    active: bool = False


@dataclass(frozen=True)
class PointerOutcome:
    result: InputResult
    source_square: chess.Square | None = None
    target_square: chess.Square | None = None
    release_position: tuple[int, int] | None = None
    dragged: bool = False
    return_to_source: bool = False


class InputController:

    _PROMOTION_PIECES = {
        chess.QUEEN,
        chess.ROOK,
        chess.BISHOP,
        chess.KNIGHT,
    }

    def __init__(self) -> None:
        self.selected_square: chess.Square | None = None
        self.pending_promotion: PendingPromotion | None = None
        self.drag_state: DragState | None = None
        self._press_square: chess.Square | None = None
        self._press_position: tuple[int, int] | None = None

    def click_square(
        self,
        square: chess.Square | None,
        session: GameSession,
    ) -> InputResult:

        if square is None or self.pending_promotion is not None:
            return InputResult.IGNORED
        if session.status.terminal:
            return InputResult.IGNORED

        piece = session.board.piece_at(square)
        is_current_players_piece = (
            piece is not None and piece.color == session.board.turn
        )

        if self.selected_square is None:
            if not is_current_players_piece:
                return InputResult.IGNORED
            self.selected_square = square
            return InputResult.SELECTION_CHANGED

        if is_current_players_piece:
            self.selected_square = square
            return InputResult.SELECTION_CHANGED

        if square not in session.legal_destinations(self.selected_square):
            return InputResult.IGNORED

        if session.requires_promotion(self.selected_square, square):
            self.pending_promotion = PendingPromotion(self.selected_square, square)
            return InputResult.PROMOTION_REQUIRED

        if session.submit_move(self.selected_square, square):
            self.selected_square = None
            return InputResult.MOVE_MADE
        return InputResult.IGNORED

    def pointer_down(
        self,
        square: chess.Square | None,
        position: tuple[int, int],
        session: GameSession,
    ) -> InputResult:
        if self.pending_promotion is not None or session.status.terminal:
            return InputResult.IGNORED

        self._press_square = square
        self._press_position = position
        piece = session.board.piece_at(square) if square is not None else None
        if piece is None or piece.color != session.board.turn:
            self.drag_state = None
            return InputResult.IGNORED

        #Selecting on mouse-down lets legal destinations appear immediately
        #while the player starts dragging.
        self.selected_square = square
        self.drag_state = DragState(
            source_square=square,
            piece_symbol=piece.symbol(),
            start_position=position,
            cursor_position=position,
        )
        return InputResult.SELECTION_CHANGED

    def pointer_motion(self, position: tuple[int, int]) -> bool:
        drag = self.drag_state
        if drag is None:
            return False

        drag.cursor_position = position
        delta_x = position[0] - drag.start_position[0]
        delta_y = position[1] - drag.start_position[1]
        if delta_x * delta_x + delta_y * delta_y >= 25:
            drag.active = True
        return drag.active

    def pointer_up(
        self,
        square: chess.Square | None,
        position: tuple[int, int],
        session: GameSession,
    ) -> PointerOutcome:
        drag = self.drag_state
        self._press_square = None
        self._press_position = None

        if drag is None or not drag.active:
            self.drag_state = None
            result = self.click_square(square, session)
            if result is InputResult.MOVE_MADE and session.last_move_feedback is not None:
                move = session.last_move_feedback.move
                return PointerOutcome(
                    result=result,
                    source_square=move.from_square,
                    target_square=move.to_square,
                    release_position=position,
                )
            if (
                result is InputResult.PROMOTION_REQUIRED
                and self.pending_promotion is not None
            ):
                return PointerOutcome(
                    result=result,
                    source_square=self.pending_promotion.from_square,
                    target_square=self.pending_promotion.to_square,
                    release_position=position,
                )
            return PointerOutcome(result=result)

        self.drag_state = None
        source = drag.source_square
        if square not in session.legal_destinations(source):
            return PointerOutcome(
                result=InputResult.IGNORED,
                source_square=source,
                release_position=position,
                dragged=True,
                return_to_source=True,
            )

        if session.requires_promotion(source, square):
            self.pending_promotion = PendingPromotion(source, square, position)
            return PointerOutcome(
                result=InputResult.PROMOTION_REQUIRED,
                source_square=source,
                target_square=square,
                release_position=position,
                dragged=True,
            )

        if session.submit_move(source, square):
            self.selected_square = None
            return PointerOutcome(
                result=InputResult.MOVE_MADE,
                source_square=source,
                target_square=square,
                release_position=position,
                dragged=True,
            )

        return PointerOutcome(result=InputResult.IGNORED)

    def cancel_pointer(self) -> None:
        self.drag_state = None
        self._press_square = None
        self._press_position = None

    def choose_promotion(
        self,
        piece_type: chess.PieceType,
        session: GameSession,
    ) -> InputResult:
        """Finish a pending promotion using one of the four legal choices."""

        pending = self.pending_promotion
        if pending is None or piece_type not in self._PROMOTION_PIECES:
            return InputResult.IGNORED

        if not session.submit_move(
            pending.from_square,
            pending.to_square,
            promotion=piece_type,
        ):
            return InputResult.IGNORED

        self.clear()
        return InputResult.MOVE_MADE

    def clear(self) -> None:
        """Discard temporary UI state after undo, restart, or a completed move."""

        self.selected_square = None
        self.pending_promotion = None
        self.cancel_pointer()
