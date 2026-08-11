# Twinmind Chess Design

## Goal

Build a polished learning project that progresses from a reliable local chess game to two explainable AI evaluation styles. The first complete milestone is a functional human-vs-human Pygame application. Later milestones add a timed classical engine and a supervised CNN evaluator behind the same alpha-beta search interface.

Success means the program plays complete legal games, remains responsive, exposes useful engine statistics, and has reproducible tests and experiments. Maximum playing strength and AlphaZero-style reinforcement learning are not initial goals.

## Scope and Delivery Phases

1. Functional human-vs-human GUI.
2. Basic classical opponent with reliable timed search.
3. Incremental classical search and evaluation upgrades.
4. Dataset preparation and a small supervised CNN experiment.
5. CNN evaluation integrated with the same alpha-beta search.
6. Optional research projects designed separately after evaluating the results.

Self-play, policy heads, MCTS, custom Zobrist hashing, large residual networks, online play, and native-code optimization are excluded from the main scope.

## Architecture

`python-chess.Board` is the only authority for position state, legal moves, and game outcomes. The UI renders this state and submits candidate moves; it does not maintain a second chess-rules model.

Suggested package boundaries:

- `core/`: game session, move submission, promotion, undo, restart, and status.
- `ui/`: board geometry, rendering, input, highlights, controls, and orientation.
- `engines/`: common engine contracts and search result types.
- `engines/classical/`: alpha-beta search, move ordering, transposition table, and handcrafted evaluation.
- `engines/neural/`: position encoding, model, training pipeline, and neural evaluator adapter.
- `tests/`: focused unit and integration tests matching these boundaries.

Engines implement `choose_move(board, limits) -> SearchResult`. `limits` contains the move deadline and cancellation signal. The board is copied before search. `SearchResult` contains the move, score, completed depth, elapsed time, node count, nodes per second, and principal variation.

## First Playable Milestone

The Pygame application provides:

- A resizable 8×8 board with rank/file labels and configured light/dark colors.
- Attributed piece images loaded from bundled assets.
- Click-to-select and click-to-move input.
- Legal-destination and last-move highlighting.
- A promotion chooser.
- Turn, check, checkmate, stalemate, and draw-reason status text.
- Undo, restart, and immediate board-flip controls.

Input maps a mouse position to a square using the current orientation. The session checks candidate moves against `board.legal_moves`, resolves promotion, pushes accepted moves, and exposes the new state for rendering. Game status uses `board.outcome(claim_draw=True)`, so claimable fifty-move and threefold-repetition draws end the local game. Terminal positions reject further moves until undo or restart.

Invalid clicks are harmless and handled consistently. Missing or corrupt required assets produce a useful startup error. V1 excludes drag-and-drop, animation, sound, clocks, PGN browsing, autosave, online play, and AI.

## Classical Engine

The classical engine uses negamax with alpha-beta pruning and scores positions from the side-to-move perspective.

Implementation order:

1. Material evaluation and fixed-depth negamax.
2. Iterative deepening with a deadline and fallback to the last fully completed depth.
3. Move ordering using the previous principal move, transposition-table move, promotions, and captures.
4. A transposition table keyed by `chess.polyglot.zobrist_hash(board)`. Entries store depth, score, bound type, and best move.
5. Quiescence search over captures and promotions; positions in check search all legal evasions.
6. Piece-square tables, pawn structure, mobility, and king safety, added and measured individually.

The engine initially runs in one background worker thread with a bounded request queue and a cancellation event. It does not parallelize the search. The UI accepts a result only when the live position still matches the searched position. Cancellation handles undo, restart, and application shutdown. Moving search to a separate process is a later profiling-driven option.

Search must correctly normalize mate-distance scores, score terminal states before static evaluation, honor time/cancellation checks, preserve the input board, and prevent unbounded quiescence. Killer/history heuristics, aspiration windows, null-move pruning, and native-code optimization are optional profiling-driven upgrades.

## Neural Evaluator

The neural model is a small supervised CNN that predicts win/draw/loss probabilities relative to the side to move. Search converts these outputs to a scalar such as `P(win) - P(loss)`. Checkmate and draws remain exact search results and are never delegated to the model.

Position planes encode:

- Twelve piece/color combinations.
- Side to move.
- Four castling rights.
- One plane marking the en-passant target square, or all zeroes when absent.
- One constant plane containing the halfmove clock, clipped to 100 and divided by 100.
- Constant boolean planes for a repeated position and a claimable threefold repetition.

The initial labels are outcomes from valid standard Lichess games. `.pgn.zst` files are parsed as streams. Positions are sampled rather than retaining every adjacent ply. Train, validation, and test sets are split by whole game to avoid leakage. The pipeline is first proven on a tiny dataset, then produces versioned, memory-mappable shards instead of one large compressed archive.

Training records validation cross-entropy, WDL accuracy, calibration, and prediction distribution. A tiny-data overfit check verifies that the model and training loop can learn. Engine-evaluation labels are a separate future experiment.

Neural inference is cached by position hash. CPU and CUDA inference are benchmarked because single-position GPU calls inside sequential alpha-beta search can lose their training-speed advantage. The neural engine is expected to search fewer nodes than the handcrafted engine.

## Comparison Method

The handcrafted and neural evaluators use the same:

- Legal-move generator.
- Alpha-beta implementation and search features.
- Move-time limit.
- Opening set and color balance.
- Hardware and match harness.

Results report legal completion, crashes/timeouts, depth, nodes, nodes per second, outcomes, and neural prediction quality. A reproducible match set is required before making strength claims.

## Dependencies

Dependencies are introduced by phase:

- V1: `python-chess`, `pygame`, and `pytest`.
- Classical engine: standard library and `python-chess`; NumPy is added only if evaluation benchmarks justify it.
- Neural phase: `numpy`, `zstandard`, `torch`, and TensorBoard as optional dependencies.

The project uses `pyproject.toml`, deterministic test seeds, versioned model/data formats, and asset licensing/attribution. The GUI must remain installable without PyTorch.

## Verification

Core tests cover legal and illegal move submission, promotion, undo/restart, and terminal states from known FENs. UI-logic tests cover square/pixel conversion in both orientations, selection, and promotion flow.

Classical-engine tests verify that search returns legal moves, does not mutate its input, finds basic mates and tactics, respects deadlines/cancellation, scores terminal states correctly, and uses transposition-table bounds correctly.

Neural tests verify exact encoder planes for known FENs, game-level split isolation, model shapes, serialization, and tiny-dataset overfitting. Integration tests run short AI games and assert legal completion without crashes.

The project does not duplicate the full `python-chess` perft suite. It pins a compatible dependency version and tests its own integration. Every phase ends with automated tests and a short manual acceptance checklist.

## Corrections to the Original Plan

- Legal move generation remains delegated to `python-chess`; reimplementing every piece rule would create a redundant source of bugs.
- A CNN is an evaluator, not a complete move-selection algorithm. Both AI styles therefore share alpha-beta search.
- `python-chess` already provides Polyglot-compatible Zobrist hashing; custom hashing is unnecessary initially.
- NumPy does not automatically accelerate Python-object-heavy recursive search, and Numba cannot directly compile `python-chess` objects.
- Human game outcomes are stable WDL labels but noisy estimates of individual position quality.
- Left-right board mirroring is not used as automatic augmentation because king/queen files and castling rules break that symmetry.
- Self-play is not described as AlphaZero-style improvement without a separately designed policy/value, search, and reinforcement-learning loop.
