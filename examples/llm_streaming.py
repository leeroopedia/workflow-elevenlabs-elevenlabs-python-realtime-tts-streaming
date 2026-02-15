#!/usr/bin/env python3
"""
Example: Stream LLM output to realtime TTS.

Demonstrates how to pipe progressively generated text (simulated LLM output)
into the ElevenLabs realtime TTS streamer for immediate audio playback.

Usage:
    python examples/llm_streaming.py
"""

import sys
import time
from pathlib import Path
from typing import Iterator

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.client import ElevenLabsRealtimeClient
from src.streaming import RealtimeTTSStreamer
from src.audio import stream_audio


def simulated_llm_output() -> Iterator[str]:
    """Simulate an LLM generating text token-by-token with small delays.

    In a real application, replace this with your actual LLM streaming
    output (e.g., OpenAI ChatCompletion with stream=True).

    Yields:
        Text tokens with small delays to simulate generation latency.
    """
    tokens = [
        "The ", "quick ", "brown ", "fox ", "jumps ", "over ",
        "the ", "lazy ", "dog. ",
        "This ", "sentence ", "demonstrates ", "real-time ",
        "text-to-speech ", "streaming ", "from ", "an ", "LLM. ",
        "Each ", "token ", "is ", "sent ", "as ", "soon ", "as ",
        "it ", "is ", "generated, ",
        "and ", "audio ", "playback ", "begins ", "immediately.",
    ]
    for token in tokens:
        time.sleep(0.05)  # simulate LLM generation delay
        yield token


def main() -> None:
    client = ElevenLabsRealtimeClient()
    streamer = RealtimeTTSStreamer(client=client.sdk_client)

    print("Streaming simulated LLM output to TTS…")
    audio_stream = streamer.stream(simulated_llm_output())

    # Use mpv for real-time streaming playback
    try:
        stream_audio(audio_stream)
    except ValueError as e:
        # mpv not available — fall back to collecting all audio and playing
        print(f"Note: {e}")
        print("Falling back to buffered playback…")
        from src.audio import play_audio
        audio_stream_2 = streamer.stream(simulated_llm_output())
        play_audio(audio_stream_2)

    print("Done.")


if __name__ == "__main__":
    main()
