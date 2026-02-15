"""
ElevenLabs client wrapper for realtime TTS streaming.

Handles API key management and provides access to the streaming TTS interface.
"""

import logging
import os
from typing import Optional

from elevenlabs import ElevenLabs

logger = logging.getLogger(__name__)


class ElevenLabsRealtimeClient:
    """Wrapper around the ElevenLabs SDK client for realtime TTS.

    Manages client initialization and provides convenient access
    to the realtime text-to-speech streaming endpoint.

    Args:
        api_key: ElevenLabs API key. Falls back to the ELEVENLABS_API_KEY
            environment variable if not provided.

    Raises:
        ValueError: If no API key is provided or found in environment.

    Example::

        client = ElevenLabsRealtimeClient(api_key="your-key")
        # or
        client = ElevenLabsRealtimeClient()  # uses ELEVENLABS_API_KEY env var
    """

    def __init__(self, api_key: Optional[str] = None) -> None:
        self._api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not self._api_key:
            raise ValueError(
                "An ElevenLabs API key is required. "
                "Pass it as api_key= or set the ELEVENLABS_API_KEY environment variable."
            )
        logger.info("Initializing ElevenLabs client")
        self._client = ElevenLabs(api_key=self._api_key)

    @property
    def sdk_client(self) -> ElevenLabs:
        """Return the underlying ElevenLabs SDK client."""
        return self._client
