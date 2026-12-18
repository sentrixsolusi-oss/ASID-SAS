from pathlib import Path
import math
import struct
import wave


AUDIO_DIR = Path(__file__).resolve().parent / "audio"
SAMPLE_RATE = 44100

CHIMES = {
    "intro_metal_detector.wav": (523.25, 659.25),
    "intro_warehouse_incoming.wav": (392.00, 523.25),
    "intro_warehouse_outgoing.wav": (659.25, 392.00),
    "intro_security_assistance.wav": (784.00, 523.25),
}


def write_chime(path, notes):
    frames = []
    for frequency in notes:
        for index in range(int(SAMPLE_RATE * 0.28)):
            elapsed = index / SAMPLE_RATE
            envelope = min(1.0, elapsed / 0.02) * min(1.0, (0.28 - elapsed) / 0.05)
            sample = int(15000 * envelope * math.sin(2 * math.pi * frequency * elapsed))
            frames.append(struct.pack('<h', sample))
        for _ in range(int(SAMPLE_RATE * 0.08)):
            frames.append(struct.pack('<h', 0))

    with wave.open(str(path), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes(b''.join(frames))


if __name__ == '__main__':
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    for filename, notes in CHIMES.items():
        write_chime(AUDIO_DIR / filename, notes)
