from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import (
    QMediaPlayer,
    QAudioOutput
)

from config import AUDIO_DIR, AUDIO_FILES, AUDIO_INTROS


class AudioManager(QObject):

    error_received = Signal(str)

    def __init__(self):
        super().__init__()

        self.audio_output = QAudioOutput()

        self.audio_output.setVolume(1.0)

        self.player = QMediaPlayer()

        # QMediaPlayer starts asynchronously. Keep an explicit busy state so
        # the alarm timer and WebSocket events cannot start the same audio
        # twice before Qt reports PlayingState.
        self._busy = False
        self._kind = None
        self._phase = None

        self.player.setAudioOutput(
            self.audio_output
        )

        self.player.errorOccurred.connect(
            self.on_error
        )

        self.player.mediaStatusChanged.connect(
            self.on_media_status_changed
        )

    def on_error(self, error, message):
        self._busy = False
        self.error_received.emit(message)

    def on_media_status_changed(self, status):
        if status == QMediaPlayer.MediaStatus.EndOfMedia:
            if self._phase == "intro":
                self._play_voice_after_intro()
            else:
                self._busy = False
                self._phase = None
                self._kind = None
        elif status in (
            QMediaPlayer.MediaStatus.InvalidMedia,
            QMediaPlayer.MediaStatus.NoMedia,
        ):
            self._busy = False
            self._phase = None

    def _play_voice_after_intro(self):
        filename = AUDIO_FILES.get(self._kind)
        audio_path = AUDIO_DIR / filename if filename else None

        if audio_path is None or not audio_path.exists():
            self._busy = False
            self._phase = None
            self.error_received.emit(f"Audio not found: {filename}")
            return

        self._phase = "voice"
        self.player.setSource(QUrl.fromLocalFile(str(audio_path)))
        self.player.play()

    def play(self, kind):

        if self._busy or self.is_playing():
            return False

        filename = AUDIO_FILES.get(kind)
        intro_filename = AUDIO_INTROS.get(kind)

        if not filename or not intro_filename:
            return False

        audio_path = AUDIO_DIR / filename
        intro_path = AUDIO_DIR / intro_filename

        if not audio_path.exists() or not intro_path.exists():

            self.error_received.emit(
                f"Audio not found: {filename}"
            )

            return False

        self.player.stop()
        self._busy = True
        self._kind = kind
        self._phase = "intro"

        self.player.setSource(QUrl.fromLocalFile(str(intro_path)))

        self.player.play()

        return True

    def is_playing(self):

        return (
            self.player.playbackState()
            == QMediaPlayer.PlaybackState.PlayingState
        )

    def is_busy(self):
        return self._busy or self.is_playing()

    def stop(self):
        self._busy = False
        self._kind = None
        self._phase = None
        self.player.stop()

    def test_speaker(self):
        return self.play("A")
