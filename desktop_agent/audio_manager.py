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

        self.player.setAudioOutput(
            self.audio_output
        )

        self.player.errorOccurred.connect(
            self.on_error
        )

    def on_error(self, error, message):
        self.error_received.emit(message)

    def play(self, kind):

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

    def stop(self):
        self.player.stop()

    def test_speaker(self):
        return self.play("A")