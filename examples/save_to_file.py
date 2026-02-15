#!/usr/bin/env python3
"""
Example: Realtime TTS with file output.

Streams text through the realtime TTS API and saves the resulting audio
to an MP3 file instead of playing it. Useful for batch processing or
environments without audio hardware.

Usage:
    python examples/save_to_file.py
"""

import sys
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.client import ElevenLabsRealtimeClient
from src.streaming import RealtimeTTSStreamer
from src.audio import save_audio


def text_source() -> Iterator[str]:
    """Sample text source yielding paragraph chunks."""
    paragraphs = [
        "Welcome to the ElevenLabs realtime text-to-speech demo. ",
        "This example shows how to capture streamed audio to a file. ",
        "You can use this approach for batch processing, ",
        "or in environments where direct audio playback is not available.",
    ]
    for paragraph in paragraphs:
        yield paragraph


def main() -> None:
    client = ElevenLabsRealtimeClient()
    streamer = RealtimeTTSStreamer(client=client.sdk_client)

    output_path = "output/demo.mp3"
    print(f"Streaming TTS to {output_path}…")

    audio_stream = streamer.stream(text_source())
    save_audio(audio_stream, output_path)

    print(f"Audio saved to {output_path}")


if __name__ == "__main__":
    main()
