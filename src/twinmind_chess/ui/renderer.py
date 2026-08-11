from dataclasses import dataclass, field

import chess
import pygame

from twinmind_chess.core.session import GameSession
from twinmind_chess.ui.animation import MoveAnimation
from twinmind_chess.ui.assets import PieceImages
from twinmind_chess.ui.geometry import BoardGeometry
from twinmind_chess.ui.input import InputController
from twinmind_chess.ui.new_game import NewGameColor


LIGHT_SQUARE = (239, 216, 180)  # #efd8b4
DARK_SQUARE = (37, 150, 190)  # #2596be
BACKGROUND = (20, 29, 38)
PANEL = (31, 45, 58)
TEXT = (236, 242, 247)
MUTED_TEXT = (157, 177, 193)
ACCENT = (55, 179, 222)
BUTTON = (55, 76, 93)
DISABLED_BUTTON = (42, 56, 68)
DISABLED_TEXT = (112, 128, 141)
LAST_MOVE = (246, 204, 76, 105)
SELECTION = (91, 224, 142, 120)
LEGAL_MOVE = (20, 45, 55, 145)


@dataclass(frozen=True)
class ControlRects:

    undo: pygame.Rect
    new_game: pygame.Rect
    flip: pygame.Rect
    sound: pygame.Rect
    future_controls: tuple[pygame.Rect, ...]
    promotions: dict[chess.PieceType, pygame.Rect] = field(default_factory=dict)
    new_game_choices: dict[NewGameColor, pygame.Rect] = field(default_factory=dict)


class Renderer:

    def __init__(self, screen: pygame.Surface, images: PieceImages) -> None:
        self.screen = screen
        self.images = images
        self.title_font = pygame.font.Font(None, 34)
        self.body_font = pygame.font.Font(None, 26)
        self.small_font = pygame.font.Font(None, 20)
        self.coordinate_font = pygame.font.Font(None, 30)
        self.coordinate_font.set_bold(True)

    def set_screen(self, screen: pygame.Surface) -> None:

        self.screen = screen

    def draw(
        self,
        session: GameSession,
        controller: InputController,
        geometry: BoardGeometry,
        *,
        animation: MoveAnimation | None = None,
        now_ms: int | None = None,
        sound_muted: bool = False,
        sound_available: bool = True,
        show_new_game_choices: bool = False,
    ) -> ControlRects:

        if now_ms is None:
            now_ms = pygame.time.get_ticks()
        hidden_square: chess.Square | None = None
        if animation is not None:
            hidden_square = animation.hidden_square
        elif controller.drag_state is not None and controller.drag_state.active:
            hidden_square = controller.drag_state.source_square
        elif (
            controller.pending_promotion is not None
            and controller.pending_promotion.display_position is not None
        ):
            hidden_square = controller.pending_promotion.from_square

        self.screen.fill(BACKGROUND)
        self._draw_board(geometry)
        self._draw_last_move(session, geometry)
        self._draw_selection(session, controller, geometry)
        self._draw_pieces(session, geometry, hidden_square)
        self._draw_moving_piece(session, controller, geometry, animation, now_ms)
        self._draw_coordinates(geometry)
        controls = self._draw_panel(
            session,
            controller,
            geometry,
            sound_muted,
            sound_available,
            show_new_game_choices,
        )
        pygame.display.flip()
        return controls

    def _draw_board(self, geometry: BoardGeometry) -> None:
        for square in chess.SQUARES:
            file_index = chess.square_file(square)
            rank_index = chess.square_rank(square)
            color = DARK_SQUARE if (file_index + rank_index) % 2 == 0 else LIGHT_SQUARE
            pygame.draw.rect(self.screen, color, geometry.rect_for(square))

    def _draw_last_move(
        self,
        session: GameSession,
        geometry: BoardGeometry,
    ) -> None:
        if session.last_move is None:
            return
        for square in (session.last_move.from_square, session.last_move.to_square):
            self._draw_transparent_rect(geometry.rect_for(square), LAST_MOVE)

    def _draw_selection(
        self,
        session: GameSession,
        controller: InputController,
        geometry: BoardGeometry,
    ) -> None:
        selected = controller.selected_square
        if selected is None:
            return

        self._draw_transparent_rect(geometry.rect_for(selected), SELECTION)
        radius = max(5, geometry.square_size // 8)
        for destination in session.legal_destinations(selected):
            pygame.draw.circle(
                self.screen,
                LEGAL_MOVE[:3],
                geometry.rect_for(destination).center,
                radius,
            )

    def _draw_pieces(
        self,
        session: GameSession,
        geometry: BoardGeometry,
        hidden_square: chess.Square | None,
    ) -> None:
        for square, piece in session.board.piece_map().items():
            if square == hidden_square:
                continue
            image = self.images.get(piece.symbol(), geometry.square_size)
            destination = image.get_rect(center=geometry.rect_for(square).center)
            self.screen.blit(image, destination)

    def _draw_moving_piece(
        self,
        session: GameSession,
        controller: InputController,
        geometry: BoardGeometry,
        animation: MoveAnimation | None,
        now_ms: int,
    ) -> None:
        symbol: str | None = None
        center: tuple[float, float] | tuple[int, int] | None = None

        if animation is not None:
            symbol = animation.piece_symbol
            center = animation.position_at(now_ms)
        elif controller.drag_state is not None and controller.drag_state.active:
            symbol = controller.drag_state.piece_symbol
            center = controller.drag_state.cursor_position
        elif (
            controller.pending_promotion is not None
            and controller.pending_promotion.display_position is not None
        ):
            piece = session.board.piece_at(controller.pending_promotion.from_square)
            if piece is not None:
                symbol = piece.symbol()
                center = controller.pending_promotion.display_position

        if symbol is None or center is None:
            return
        image = self.images.get(symbol, geometry.square_size)
        self.screen.blit(image, image.get_rect(center=(round(center[0]), round(center[1]))))

    def _draw_coordinates(self, geometry: BoardGeometry) -> None:
        files = "abcdefgh" if geometry.white_at_bottom else "hgfedcba"
        ranks = "87654321" if geometry.white_at_bottom else "12345678"

        for index, file_name in enumerate(files):
            file_index = index if geometry.white_at_bottom else 7 - index
            rank_index = 0 if geometry.white_at_bottom else 7
            square = chess.square(file_index, rank_index)
            label = self.coordinate_font.render(
                file_name,
                True,
                self._coordinate_color(square),
            )
            x = geometry.board_rect.left + index * geometry.square_size + 4
            y = geometry.board_rect.bottom - label.get_height() - 2
            self._draw_coordinate_label(label, (x, y))

        for index, rank_name in enumerate(ranks):
            file_index = 0 if geometry.white_at_bottom else 7
            rank_index = 7 - index if geometry.white_at_bottom else index
            square = chess.square(file_index, rank_index)
            label = self.coordinate_font.render(
                rank_name,
                True,
                self._coordinate_color(square),
            )
            x = geometry.board_rect.left + 4
            y = geometry.board_rect.top + index * geometry.square_size + 2
            self._draw_coordinate_label(label, (x, y))

    def _coordinate_color(self, square: chess.Square) -> tuple[int, int, int]:
        if (chess.square_file(square) + chess.square_rank(square)) % 2 == 0:
            return (245, 229, 204)
        return (18, 72, 92)

    def _draw_coordinate_label(
        self,
        label: pygame.Surface,
        position: tuple[int, int],
    ) -> None:
        shadow = label.copy()
        shadow.fill((0, 0, 0, 100), special_flags=pygame.BLEND_RGBA_MULT)
        self.screen.blit(shadow, (position[0] + 1, position[1] + 1))
        self.screen.blit(label, position)

    def _draw_panel(
        self,
        session: GameSession,
        controller: InputController,
        geometry: BoardGeometry,
        sound_muted: bool,
        sound_available: bool,
        show_new_game_choices: bool,
    ) -> ControlRects:
        panel = geometry.panel_rect
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=12)

        title = self.title_font.render("Twinmind Chess", True, TEXT)
        self.screen.blit(title, (panel.left + 20, panel.top + 22))

        status_label = self.small_font.render("GAME STATUS", True, ACCENT)
        self.screen.blit(status_label, (panel.left + 20, panel.top + 80))
        status = self.body_font.render(session.status.message, True, TEXT)
        self.screen.blit(status, (panel.left + 20, panel.top + 108))

        promotions: dict[chess.PieceType, pygame.Rect] = {}
        new_game_choices: dict[NewGameColor, pygame.Rect] = {}
        if show_new_game_choices:
            future_controls: tuple[pygame.Rect, ...] = ()
            new_game_choices = self._draw_new_game_choices(panel)
        elif controller.pending_promotion is not None:
            future_controls = ()
            promotions = self._draw_promotion_choices(session, panel)
        else:
            future_controls = self._draw_future_controls(panel)

        button_height = 38
        gap = 7
        button_width = panel.width - 40
        new_game = pygame.Rect(
            panel.left + 20,
            panel.bottom - button_height,
            button_width,
            button_height,
        )
        flip = new_game.move(0, -(button_height + gap))
        undo = flip.move(0, -(button_height + gap))
        sound = undo.move(0, -(button_height + gap))

        sound_text = "Sound: Unavailable"
        if sound_available:
            sound_text = "Sound: Muted" if sound_muted else "Sound: On"
        self._draw_button(sound, sound_text)
        self._draw_button(undo, "Undo")
        self._draw_button(flip, "Flip board")
        self._draw_button(new_game, "New Game")
        return ControlRects(
            undo,
            new_game,
            flip,
            sound,
            future_controls,
            promotions,
            new_game_choices,
        )

    def _draw_new_game_choices(
        self,
        panel: pygame.Rect,
    ) -> dict[NewGameColor, pygame.Rect]:
        prompt = self.body_font.render("Choose your side", True, TEXT)
        self.screen.blit(prompt, (panel.left + 20, panel.top + 164))

        choices = (
            (NewGameColor.WHITE, "White"),
            (NewGameColor.BLACK, "Black"),
            (NewGameColor.RANDOM, "Random"),
        )
        result: dict[NewGameColor, pygame.Rect] = {}
        for index, (color, label) in enumerate(choices):
            rect = pygame.Rect(
                panel.left + 20,
                panel.top + 204 + index * 39,
                panel.width - 40,
                32,
            )
            self._draw_button(rect, label)
            result[color] = rect
        return result

    def _draw_future_controls(self, panel: pygame.Rect) -> tuple[pygame.Rect, ...]:
        engine_label = self.small_font.render("FUTURE ENGINE", True, ACCENT)
        self.screen.blit(engine_label, (panel.left + 20, panel.top + 150))
        classical = pygame.Rect(panel.left + 20, panel.top + 174, 104, 30)
        neural = pygame.Rect(panel.left + 132, panel.top + 174, 108, 30)

        mode_label = self.small_font.render("FUTURE MODE", True, ACCENT)
        self.screen.blit(mode_label, (panel.left + 20, panel.top + 216))
        human = pygame.Rect(panel.left + 20, panel.top + 240, 67, 30)
        analysis = pygame.Rect(panel.left + 93, panel.top + 240, 70, 30)
        play_ai = pygame.Rect(panel.left + 169, panel.top + 240, 71, 30)

        self._draw_disabled_segment(classical, "Classical")
        self._draw_disabled_segment(neural, "Neural")
        self._draw_disabled_segment(human, "Human", selected=True)
        self._draw_disabled_segment(analysis, "Analysis")
        self._draw_disabled_segment(play_ai, "Play AI")

        coming_later = self.small_font.render("Coming in a later phase", True, DISABLED_TEXT)
        self.screen.blit(coming_later, (panel.left + 20, panel.top + 278))
        return classical, neural, human, analysis, play_ai

    def _draw_promotion_choices(
        self,
        session: GameSession,
        panel: pygame.Rect,
    ) -> dict[chess.PieceType, pygame.Rect]:
        prompt = self.body_font.render("Choose promotion", True, TEXT)
        self.screen.blit(prompt, (panel.left + 20, panel.top + 164))

        choices = (chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT)
        size = min(48, (panel.width - 52) // 4)
        result: dict[chess.PieceType, pygame.Rect] = {}
        color = session.board.turn
        for index, piece_type in enumerate(choices):
            rect = pygame.Rect(
                panel.left + 20 + index * (size + 4),
                panel.top + 204,
                size,
                size,
            )
            pygame.draw.rect(self.screen, BUTTON, rect, border_radius=6)
            symbol = chess.Piece(piece_type, color).symbol()
            image = self.images.get(symbol, size)
            self.screen.blit(image, image.get_rect(center=rect.center))
            result[piece_type] = rect
        return result

    def _draw_button(self, rect: pygame.Rect, text: str) -> None:
        pygame.draw.rect(self.screen, BUTTON, rect, border_radius=7)
        label = self.body_font.render(text, True, TEXT)
        self.screen.blit(label, label.get_rect(center=rect.center))

    def _draw_disabled_segment(
        self,
        rect: pygame.Rect,
        text: str,
        *,
        selected: bool = False,
    ) -> None:
        color = BUTTON if selected else DISABLED_BUTTON
        pygame.draw.rect(self.screen, color, rect, border_radius=5)
        label = self.small_font.render(text, True, MUTED_TEXT if selected else DISABLED_TEXT)
        self.screen.blit(label, label.get_rect(center=rect.center))

    def _draw_transparent_rect(
        self,
        rect: pygame.Rect,
        color: tuple[int, int, int, int],
    ) -> None:
        overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
        overlay.fill(color)
        self.screen.blit(overlay, rect)
