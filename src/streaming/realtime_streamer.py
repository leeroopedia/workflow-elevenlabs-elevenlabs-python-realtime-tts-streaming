"""
Realtime TTS streamer using the ElevenLabs WebSocket API.

Manages the full lifecycle: WebSocket connection, text streaming with
chunking, and audio chunk collection.
"""

import logging
from typing import Iterator, Optional

from elevenlabs import ElevenLabs, VoiceSettings

from .text_chunker import text_chunker

logger = logging.getLogger(__name__)

# Default voice and model settings
DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # "Rachel" — a built-in ElevenLabs voice
DEFAULT_MODEL_ID = "eleven_monolingual_v1"
DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"


class RealtimeTTSStreamer:
    """Stream text to ElevenLabs and receive audio in real time.

    Uses the ``convert_realtime`` method from the ElevenLabs SDK which
    opens a WebSocket connection to the streaming-input TTS endpoint.
    Text is fed through the ``text_chunker`` utility so that chunks
    are sent at natural sentence boundaries.

    Args:
        client: An initialized ElevenLabs SDK client.
        voice_id: ElevenLabs voice ID to use for synthesis.
        model_id: Model identifier (e.g. ``eleven_monolingual_v1``).
        output_format: Audio output format (e.g. ``mp3_44100_128``).
        voice_settings: Optional voice settings overrides (stability,
            similarity_boost, style, use_speaker_boost).

    Example::

        from elevenlabs import ElevenLabs
        from src.streaming import RealtimeTTSStreamer

        client = ElevenLabs(api_key="your-key")
        streamer = RealtimeTTSStreamer(client, voice_id="21m00Tcm4TlvDq8ikWAM")

        def text_source():
            yield "Hello, "
            yield "world!"

        for audio_chunk in streamer.stream(text_source()):
            # process audio bytes
            pass
    """

    def __init__(
        self,
        client: ElevenLabs,
        voice_id: str = DEFAULT_VOICE_ID,
        model_id: str = DEFAULT_MODEL_ID,
        output_format: str = DEFAULT_OUTPUT_FORMAT,
        voice_settings: Optional[VoiceSettings] = None,
    ) -> None:
        self._client = client
        self._voice_id = voice_id
        self._model_id = model_id
        self._output_format = output_format
        self._voice_settings = voice_settings

    @property
    def voice_id(self) -> str:
        """The voice ID currently configured for streaming."""
        return self._voice_id

    @property
    def model_id(self) -> str:
        """The model ID currently configured for streaming."""
        return self._model_id

    def stream(self, text_iterator: Iterator[str]) -> Iterator[bytes]:
        """Stream text to ElevenLabs and yield audio chunks in real time.

        Opens a WebSocket connection, sends text chunks through the
        ``text_chunker`` for boundary-aware buffering, and yields
        decoded audio bytes as they arrive from the server.

        The full lifecycle is:
        1. Open WebSocket with voice/model/format parameters
        2. Send initial config (voice settings, chunk length schedule)
        3. Stream text chunks, collecting audio via non-blocking receives
        4. Send flush signal (empty string) after all text is sent
        5. Drain remaining audio until the connection closes

        Args:
            text_iterator: An iterator yielding text fragments to synthesize.

        Yields:
            Audio bytes (in the configured output format) as they arrive.

        Raises:
            elevenlabs.core.ApiError: On WebSocket connection or API errors.
        """
        logger.info(
            "Starting realtime TTS stream (voice=%s, model=%s, format=%s)",
            self._voice_id,
            self._model_id,
            self._output_format,
        )

        kwargs = {
            "voice_id": self._voice_id,
            "text": text_iterator,
            "model_id": self._model_id,
            "output_format": self._output_format,
        }
        if self._voice_settings is not None:
            kwargs["voice_settings"] = self._voice_settings

        audio_stream = self._client.text_to_speech.convert_realtime(**kwargs)

        chunk_count = 0
        for audio_chunk in audio_stream:
            chunk_count += 1
            logger.debug("Received audio chunk %d (%d bytes)", chunk_count, len(audio_chunk))
            yield audio_chunk

        logger.info("Realtime TTS stream completed — received %d audio chunks", chunk_count)
