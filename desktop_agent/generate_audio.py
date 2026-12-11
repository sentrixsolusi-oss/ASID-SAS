import asyncio
from pathlib import Path

import edge_tts


AUDIO_DIR = Path(__file__).resolve().parent / "audio"

VOICE = "id-ID-GadisNeural"

RATE = "-5%"
VOLUME = "+0%"
PITCH = "+0Hz"

AUDIO_MESSAGES = {
    "metal_detector_exit.mp3": (
        "Maaf Pak, izin kami mau keluar. "
        "Mohon bantu buka pintu di area metal detector."
    ),

    "warehouse_incoming.mp3": (
        "Maaf Pak, izin ada barang masuk "
        "di area warehouse."
    ),

    "warehouse_outgoing.mp3": (
        "Maaf Pak, izin ada barang keluar "
        "di area warehouse."
    ),

    "security_assistance.mp3": (
        "Mohon bantuan Security. "
        "Terima kasih."
    ),
}


async def generate_audio():

    AUDIO_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for filename, message in AUDIO_MESSAGES.items():

        output = AUDIO_DIR / filename

        print(f"Generating: {filename}")

        communicate = edge_tts.Communicate(
            text=message,
            voice=VOICE,
            rate=RATE,
            volume=VOLUME,
            pitch=PITCH
        )

        await communicate.save(str(output))

        print(f"SUCCESS: {output.name}")

    print("\nAll SAS voice alarms generated successfully.")


if __name__ == "__main__":
    asyncio.run(generate_audio())