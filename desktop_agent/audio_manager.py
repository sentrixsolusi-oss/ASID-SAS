from PySide6.QtCore import QObject, QUrl, Signal
from PySide6.QtMultimedia import (
    QMediaPlayer,
    QAudioOutput
)

from config import AUDIO_DIR, AUDIO_FILES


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
        if status in (
            QMediaPlayer.MediaStatus.EndOfMedia,
            QMediaPlayer.MediaStatus.InvalidMedia,
            QMediaPlayer.MediaStatus.NoMedia,
        ):
            self._busy = False

    def play(self, kind):

        if self._busy or self.is_playing():
            return False

        filename = AUDIO_FILES.get(kind)

        if not filename:
            return False

        audio_path = AUDIO_DIR / filename

        if not audio_path.exists():

            self.error_received.emit(
                f"Audio not found: {filename}"
            )

            return False

        self.player.stop()
        self._busy = True

        self.player.setSource(
            QUrl.fromLocalFile(
                str(audio_path)
            )
        )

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
        self.player.stop()

    def test_speaker(self):
        return self.play("A")
