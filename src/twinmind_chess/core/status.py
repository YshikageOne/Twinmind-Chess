from dataclasses import dataclass

import chess


@dataclass(frozen=True)
class GameStatus:

    message: str
    terminal: bool


_DRAW_REASONS = {
    chess.Termination.STALEMATE: "Stalemate",
    chess.Termination.INSUFFICIENT_MATERIAL: "Insufficient material",
    chess.Termination.SEVENTYFIVE_MOVES: "Seventy-five-move rule",
    chess.Termination.FIVEFOLD_REPETITION: "Fivefold repetition",
    chess.Termination.FIFTY_MOVES: "Fifty-move rule",
    chess.Termination.THREEFOLD_REPETITION: "Threefold repetition",
}


def status_for(board: chess.Board) -> GameStatus:
     #describe whose turn it is or why the game has ended.

    outcome = board.outcome(claim_draw=True)
    if outcome is None:
        side = "White" if board.turn == chess.WHITE else "Black"
        check_suffix = " — Check" if board.is_check() else ""
        return GameStatus(f"{side} to move{check_suffix}", terminal=False)

    if outcome.termination == chess.Termination.CHECKMATE:
        winner = "White" if outcome.winner == chess.WHITE else "Black"
        return GameStatus(f"Checkmate — {winner} wins", terminal=True)

    reason = _DRAW_REASONS.get(outcome.termination, "Game over")
    return GameStatus(f"Draw — {reason}", terminal=True)
