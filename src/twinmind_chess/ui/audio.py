from enum import Enum, auto
from pathlib import Path
from typing import Mapping, Protocol

import pygame

from twinmind_chess.core.session import MoveFeedback


class SoundKind(Enum):
    MOVE = auto()
    CAPTURE = auto()
    CASTLE = auto()
    PROMOTION = auto()
    CHECK = auto()
    GAME_END = auto()


_FILENAMES = {
    SoundKind.MOVE: "move.wav",
    SoundKind.CAPTURE: "capture.wav",
    SoundKind.CASTLE: "castle.wav",
    SoundKind.PROMOTION: "promote.wav",
    SoundKind.CHECK: "check.wav",
    SoundKind.GAME_END: "game-end.wav",
}


def sound_for(feedback: MoveFeedback) -> SoundKind:
    #Only one sound should play. Checking in priority order keeps combinations
    #such as a promotion that gives check predictable.
    if feedback.terminal:
        return SoundKind.GAME_END
    if feedback.check:
        return SoundKind.CHECK
    if feedback.promotion:
        return SoundKind.PROMOTION
    if feedback.castle:
        return SoundKind.CASTLE
    if feedback.capture:
        return SoundKind.CAPTURE
    return SoundKind.MOVE


class PlayableSound(Protocol):
    def play(self) -> object: ...


class SoundPlayer:
    def __init__(
        self,
        sounds: Mapping[SoundKind, PlayableSound],
        *,
        muted: bool = False,
        available: bool = True,
        warning: str | None = None,
    ) -> None:
        self._sounds = dict(sounds)
        self.muted = muted
        self.available = available
        self.warning = warning

    @classmethod
    def from_directory(cls, directory: Path) -> "SoundPlayer":
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init()
            sounds = {
                kind: pygame.mixer.Sound(directory / filename)
                for kind, filename in _FILENAMES.items()
            }
            for sound in sounds.values():
                sound.set_volume(0.55)
            return cls(sounds)
        except (pygame.error, OSError) as error:
            return cls.disabled(f"Sound disabled: {error}")

    @classmethod
    def disabled(cls, warning: str) -> "SoundPlayer":
        return cls({}, muted=True, available=False, warning=warning)

    def toggle_muted(self) -> None:
        if self.available:
            self.muted = not self.muted

    def play(self, feedback: MoveFeedback) -> None:
        if self.muted or not self.available:
            return
        sound = self._sounds.get(sound_for(feedback))
        if sound is not None:
            sound.play()
