"""
Audio output utilities for playing, saving, and streaming TTS audio.

Provides three output modes:
- play_audio: Play through speakers using ffplay or sounddevice
- save_audio: Write raw audio bytes to a file
- stream_audio: Pipe audio to mpv for real-time playback during streaming
"""

import logging
import shutil
import subprocess
from pathlib import Path
from typing import Iterator, Union

logger = logging.getLogger(__name__)


def _is_installed(binary: str) -> bool:
    """Check whether a command-line binary is available on PATH."""
    return shutil.which(binary) is not None


def play_audio(
    audio: Union[bytes, Iterator[bytes]],
    use_ffmpeg: bool = True,
) -> None:
    """Play audio through the system speakers.

    Args:
        audio: Raw audio bytes or an iterator of audio byte chunks.
        use_ffmpeg: If True (default), use ``ffplay`` for playback.
            If False, use ``sounddevice`` + ``soundfile`` instead.

    Raises:
        ValueError: If the required playback tool is not installed.
    """
    if isinstance(audio, Iterator):
        audio = b"".join(audio)

    if use_ffmpeg:
        if not _is_installed("ffplay"):
            raise ValueError(
                "ffplay (from ffmpeg) is required for audio playback. "
                "Install: brew install ffmpeg (macOS) or https://ffmpeg.org/ (other)."
            )
        logger.info("Playing audio via ffplay (%d bytes)", len(audio))
        proc = subprocess.Popen(
            ["ffplay", "-autoexit", "-", "-nodisp"],
            stdout=subprocess.PIPE,
            stdin=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        proc.communicate(input=audio)
        proc.poll()
    else:
        try:
            import io

            import sounddevice as sd  # type: ignore[import-untyped]
            import soundfile as sf  # type: ignore[import-untyped]
        except ModuleNotFoundError as exc:
            raise ValueError(
                "sounddevice and soundfile are required when use_ffmpeg=False. "
                "Install: pip install sounddevice soundfile"
            ) from exc
        logger.info("Playing audio via sounddevice (%d bytes)", len(audio))
        sd.play(*sf.read(io.BytesIO(audio)))
        sd.wait()


def save_audio(audio: Union[bytes, Iterator[bytes]], filepath: str) -> None:
    """Save audio bytes to a file.

    Args:
        audio: Raw audio bytes or an iterator of audio byte chunks.
        filepath: Destination file path (e.g. ``output.mp3``).
    """
    if isinstance(audio, Iterator):
        audio = b"".join(audio)

    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "wb") as f:
        f.write(audio)
    logger.info("Saved audio to %s (%d bytes)", filepath, len(audio))


def stream_audio(audio_stream: Iterator[bytes]) -> bytes:
    """Pipe an audio stream to mpv for real-time playback.

    Audio chunks are written to mpv's stdin as they arrive, enabling
    playback to begin before the full audio is available. This is the
    recommended output mode for realtime TTS streaming.

    Args:
        audio_stream: An iterator yielding audio byte chunks.

    Returns:
        The concatenated audio bytes (all chunks joined).

    Raises:
        ValueError: If ``mpv`` is not installed.
    """
    if not _is_installed("mpv"):
        raise ValueError(
            "mpv is required for streaming audio playback. "
            "Install: brew install mpv (macOS) or https://mpv.io/ (other)."
        )

    logger.info("Starting streaming playback via mpv")
    mpv_process = subprocess.Popen(
        ["mpv", "--no-cache", "--no-terminal", "--", "fd://0"],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    audio = b""
    for chunk in audio_stream:
        if chunk is not None:
            mpv_process.stdin.write(chunk)  # type: ignore[union-attr]
            mpv_process.stdin.flush()  # type: ignore[union-attr]
            audio += chunk

    if mpv_process.stdin:
        mpv_process.stdin.close()
    mpv_process.wait()

    logger.info("Streaming playback finished (%d bytes total)", len(audio))
    return audio
