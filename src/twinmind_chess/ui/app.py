from enum import Enum, auto
from importlib import resources

import pygame

from twinmind_chess.core.session import GameSession
from twinmind_chess.ui.animation import AnimationController, MoveAnimation
from twinmind_chess.ui.assets import PieceImages
from twinmind_chess.ui.audio import SoundPlayer
from twinmind_chess.ui.geometry import BoardGeometry
from twinmind_chess.ui.input import InputController, InputResult, PointerOutcome
from twinmind_chess.ui.new_game import NewGameColor, orientation_for
from twinmind_chess.ui.renderer import ControlRects, Renderer


STARTING_SIZE = (1040, 720)
MINIMUM_SIZE = (820, 560)


class AppAction(Enum):

    NONE = auto()
    FLIP_BOARD = auto()
    PROMOTION_MADE = auto()
    OPEN_NEW_GAME = auto()
    NEW_GAME_WHITE = auto()
    NEW_GAME_BLACK = auto()
    NEW_GAME_RANDOM = auto()


def start_new_game(
    session: GameSession,
    controller: InputController,
    animations: AnimationController,
    color: NewGameColor,
) -> bool:
    session.restart()
    controller.clear()
    animations.cancel()
    return orientation_for(color)


def handle_pointer_down(
    position: tuple[int, int],
    session: GameSession,
    controller: InputController,
    geometry: BoardGeometry,
    controls: ControlRects,
    sound_player: SoundPlayer,
    *,
    animation_active: bool,
    new_game_open: bool,
) -> AppAction:

    if controls.sound.collidepoint(position):
        sound_player.toggle_muted()
        return AppAction.NONE

    if animation_active:
        return AppAction.NONE

    if new_game_open:
        color_actions = {
            NewGameColor.WHITE: AppAction.NEW_GAME_WHITE,
            NewGameColor.BLACK: AppAction.NEW_GAME_BLACK,
            NewGameColor.RANDOM: AppAction.NEW_GAME_RANDOM,
        }
        for color, rect in controls.new_game_choices.items():
            if rect.collidepoint(position):
                return color_actions[color]
        return AppAction.NONE

    if any(rect.collidepoint(position) for rect in controls.future_controls):
        return AppAction.NONE

    for piece_type, rect in controls.promotions.items():
        if rect.collidepoint(position):
            result = controller.choose_promotion(piece_type, session)
            if result is InputResult.MOVE_MADE:
                return AppAction.PROMOTION_MADE
            return AppAction.NONE

    if controls.undo.collidepoint(position):
        session.undo()
        controller.clear()
        return AppAction.NONE
    if controls.flip.collidepoint(position):
        controller.cancel_pointer()
        return AppAction.FLIP_BOARD
    if controls.new_game.collidepoint(position):
        controller.cancel_pointer()
        return AppAction.OPEN_NEW_GAME

    controller.pointer_down(geometry.square_at(position), position, session)
    return AppAction.NONE


def _start_accepted_animation(
    outcome: PointerOutcome | None,
    session: GameSession,
    geometry: BoardGeometry,
    animations: AnimationController,
    now_ms: int,
    *,
    start_position: tuple[int, int] | None = None,
) -> None:
    feedback = session.last_move_feedback
    if feedback is None:
        return

    move = feedback.move
    piece = session.board.piece_at(move.to_square)
    if piece is None:
        return

    if start_position is None:
        if outcome is not None and outcome.dragged and outcome.release_position is not None:
            start_position = outcome.release_position
        else:
            start_position = geometry.rect_for(move.from_square).center

    animations.start(
        MoveAnimation.accepted(
            piece.symbol(),
            move.from_square,
            move.to_square,
            start_position,
            geometry.rect_for(move.to_square).center,
            now_ms,
        )
    )


def handle_pointer_up(
    position: tuple[int, int],
    session: GameSession,
    controller: InputController,
    geometry: BoardGeometry,
    animations: AnimationController,
    now_ms: int,
) -> InputResult:
    if animations.active is not None:
        return InputResult.IGNORED

    outcome = controller.pointer_up(
        geometry.square_at(position),
        position,
        session,
    )
    if outcome.result is InputResult.MOVE_MADE:
        _start_accepted_animation(
            outcome,
            session,
            geometry,
            animations,
            now_ms,
        )
    elif outcome.return_to_source and outcome.source_square is not None:
        piece = session.board.piece_at(outcome.source_square)
        if piece is not None and outcome.release_position is not None:
            animations.start(
                MoveAnimation.returning(
                    piece.symbol(),
                    outcome.source_square,
                    outcome.release_position,
                    geometry.rect_for(outcome.source_square).center,
                    now_ms,
                )
            )
    return outcome.result


def finish_animation(
    animations: AnimationController,
    now_ms: int,
    session: GameSession,
    sound_player: SoundPlayer,
) -> bool:
    completed = animations.update(now_ms)
    if completed is None:
        return False
    if completed.plays_sound and session.last_move_feedback is not None:
        sound_player.play(session.last_move_feedback)
    return True


def run() -> None:

    pygame.init()
    pygame.display.set_caption("Twinmind Chess by Clyde")

    try:
        screen = pygame.display.set_mode(STARTING_SIZE, pygame.RESIZABLE)
        piece_resource = resources.files("twinmind_chess.assets").joinpath(
            "pieces",
            "png",
        )
        audio_resource = resources.files("twinmind_chess.assets").joinpath("audio")

        with (
            resources.as_file(piece_resource) as piece_directory,
            resources.as_file(audio_resource) as audio_directory,
        ):
            images = PieceImages(piece_directory)
            sound_player = SoundPlayer.from_directory(audio_directory)
            if sound_player.warning is not None:
                print(sound_player.warning)
            renderer = Renderer(screen, images)
            session = GameSession()
            controller = InputController()
            animations = AnimationController()
            white_at_bottom = orientation_for(NewGameColor.RANDOM)
            new_game_open = False
            geometry = BoardGeometry.for_window(
                screen.get_size(),
                white_at_bottom=white_at_bottom,
            )
            controls = renderer.draw(
                session,
                controller,
                geometry,
                sound_muted=sound_player.muted,
                sound_available=sound_player.available,
                show_new_game_choices=new_game_open,
            )
            clock = pygame.time.Clock()
            running = True

            while running:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.VIDEORESIZE:
                        new_size = (
                            max(MINIMUM_SIZE[0], event.w),
                            max(MINIMUM_SIZE[1], event.h),
                        )
                        screen = pygame.display.set_mode(new_size, pygame.RESIZABLE)
                        renderer.set_screen(screen)
                        controller.cancel_pointer()
                        animations.cancel()
                        geometry = BoardGeometry.for_window(
                            new_size,
                            white_at_bottom=white_at_bottom,
                        )
                    elif event.type == pygame.WINDOWFOCUSLOST:
                        controller.cancel_pointer()
                    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        promotion_start = (
                            controller.pending_promotion.display_position
                            if controller.pending_promotion is not None
                            else None
                        )
                        action = handle_pointer_down(
                            event.pos,
                            session,
                            controller,
                            geometry,
                            controls,
                            sound_player,
                            animation_active=animations.active is not None,
                            new_game_open=new_game_open,
                        )
                        if action is AppAction.FLIP_BOARD:
                            white_at_bottom = not white_at_bottom
                            geometry = BoardGeometry.for_window(
                                screen.get_size(),
                                white_at_bottom=white_at_bottom,
                            )
                        elif action is AppAction.OPEN_NEW_GAME:
                            new_game_open = True
                        elif action in {
                            AppAction.NEW_GAME_WHITE,
                            AppAction.NEW_GAME_BLACK,
                            AppAction.NEW_GAME_RANDOM,
                        }:
                            colors = {
                                AppAction.NEW_GAME_WHITE: NewGameColor.WHITE,
                                AppAction.NEW_GAME_BLACK: NewGameColor.BLACK,
                                AppAction.NEW_GAME_RANDOM: NewGameColor.RANDOM,
                            }
                            white_at_bottom = start_new_game(
                                session,
                                controller,
                                animations,
                                colors[action],
                            )
                            new_game_open = False
                            geometry = BoardGeometry.for_window(
                                screen.get_size(),
                                white_at_bottom=white_at_bottom,
                            )
                        elif action is AppAction.PROMOTION_MADE:
                            _start_accepted_animation(
                                None,
                                session,
                                geometry,
                                animations,
                                pygame.time.get_ticks(),
                                start_position=promotion_start,
                            )
                    elif event.type == pygame.MOUSEMOTION:
                        if animations.active is None:
                            controller.pointer_motion(event.pos)
                    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                        handle_pointer_up(
                            event.pos,
                            session,
                            controller,
                            geometry,
                            animations,
                            pygame.time.get_ticks(),
                        )

                now_ms = pygame.time.get_ticks()
                finish_animation(animations, now_ms, session, sound_player)
                controls = renderer.draw(
                    session,
                    controller,
                    geometry,
                    animation=animations.active,
                    now_ms=now_ms,
                    sound_muted=sound_player.muted,
                    sound_available=sound_player.available,
                    show_new_game_choices=new_game_open,
                )
                clock.tick(60)
    finally:
        pygame.quit()
