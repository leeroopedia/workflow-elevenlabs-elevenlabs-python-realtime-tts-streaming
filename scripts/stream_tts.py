#!/usr/bin/env python3
"""
Realtime TTS streaming — main entry point.

Stream text to ElevenLabs over WebSocket and play or save the synthesized
audio in real time.

Usage:
    # Stream a text string and play through speakers
    python scripts/stream_tts.py --text "Hello, how are you doing today?"

    # Stream from stdin (e.g., pipe from another process)
    echo "Hello world" | python scripts/stream_tts.py --stdin

    # Save to file instead of playing
    python scripts/stream_tts.py --text "Hello world" --output output.mp3

    # Use a specific voice and model
    python scripts/stream_tts.py --text "Hello world" --voice-id 21m00Tcm4TlvDq8ikWAM --model-id eleven_monolingual_v1

    # Show all options
    python scripts/stream_tts.py --help
"""

import argparse
import logging
import sys
from pathlib import Path
from typing import Iterator

# Add project root to path so src is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.client import ElevenLabsRealtimeClient
from src.streaming import RealtimeTTSStreamer
from src.audio import save_audio, stream_audio, play_audio

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def text_from_string(text: str) -> Iterator[str]:
    """Yield a text string word-by-word to simulate streaming input.

    Args:
        text: The full text to split into word-level chunks.

    Yields:
        Individual words (with trailing space).
    """
    for word in text.split():
        yield word + " "


def text_from_stdin() -> Iterator[str]:
    """Read text from stdin line-by-line.

    Yields:
        Lines read from standard input.
    """
    for line in sys.stdin:
        stripped = line.strip()
        if stripped:
            yield stripped + " "


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stream text to ElevenLabs for realtime TTS and play/save audio.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--text", "-t",
        type=str,
        help="Text string to synthesize.",
    )
    input_group.add_argument(
        "--stdin",
        action="store_true",
        help="Read text from standard input (one line at a time).",
    )

    parser.add_argument(
        "--voice-id", "-v",
        type=str,
        default="21m00Tcm4TlvDq8ikWAM",
        help="ElevenLabs voice ID (default: Rachel — 21m00Tcm4TlvDq8ikWAM).",
    )
    parser.add_argument(
        "--model-id", "-m",
        type=str,
        default="eleven_monolingual_v1",
        help="ElevenLabs model ID (default: eleven_monolingual_v1).",
    )
    parser.add_argument(
        "--output-format",
        type=str,
        default="mp3_44100_128",
        help="Audio output format (default: mp3_44100_128).",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Save audio to file instead of playing. E.g. --output output.mp3",
    )
    parser.add_argument(
        "--api-key",
        type=str,
        default=None,
        help="ElevenLabs API key (or set ELEVENLABS_API_KEY env var).",
    )
    parser.add_argument(
        "--stream-playback",
        action="store_true",
        default=False,
        help="Use mpv for real-time streaming playback (requires mpv).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging.",
    )

    args = parser.parse_args()

    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)

    # Initialize client
    el_client = ElevenLabsRealtimeClient(api_key=args.api_key)

    # Build streamer
    streamer = RealtimeTTSStreamer(
        client=el_client.sdk_client,
        voice_id=args.voice_id,
        model_id=args.model_id,
        output_format=args.output_format,
    )

    # Prepare text source
    if args.stdin:
        logger.info("Reading text from stdin…")
        text_source = text_from_stdin()
    else:
        logger.info("Streaming text: %s", args.text[:80] + ("…" if len(args.text) > 80 else ""))
        text_source = text_from_string(args.text)

    # Stream and output
    audio_stream = streamer.stream(text_source)

    if args.output:
        logger.info("Saving audio to %s", args.output)
        save_audio(audio_stream, args.output)
    elif args.stream_playback:
        logger.info("Starting streaming playback via mpv")
        stream_audio(audio_stream)
    else:
        logger.info("Playing audio via ffplay")
        play_audio(audio_stream, use_ffmpeg=True)

    logger.info("Done.")


if __name__ == "__main__":
    main()
