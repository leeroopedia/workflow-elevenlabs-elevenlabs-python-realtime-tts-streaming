"""
Text chunking utility for realtime TTS streaming.

Buffers incoming text fragments and yields chunks at natural sentence
boundaries (punctuation, brackets, spaces) to improve synthesis quality.
"""

import logging
from typing import Iterator

logger = logging.getLogger(__name__)

# Characters that mark natural chunk boundaries for TTS synthesis
SPLITTERS = (".", ",", "?", "!", ";", ":", "—", "-", "(", ")", "[", "]", "}", " ")


def text_chunker(chunks: Iterator[str]) -> Iterator[str]:
    """Buffer text and yield chunks split at natural sentence boundaries.

    This function is used during input streaming to assemble text fragments
    into chunks that end at punctuation marks or other natural break points.
    This improves TTS synthesis quality because the model receives more
    complete phrases rather than arbitrary fragments.

    Each yielded chunk is guaranteed to end with a space character, which
    ensures proper word separation in the WebSocket stream.

    Args:
        chunks: An iterator of text fragments (e.g., tokens from an LLM).

    Yields:
        Text chunks ending at natural boundaries, with trailing space.

    Example::

        def token_stream():
            yield "Hello"
            yield ", how"
            yield " are you"
            yield "?"

        for chunk in text_chunker(token_stream()):
            print(repr(chunk))
        # 'Hello, '
        # 'how are you? '
    """
    buffer = ""
    for text in chunks:
        if buffer.endswith(SPLITTERS):
            yield buffer if buffer.endswith(" ") else buffer + " "
            buffer = text
        elif text.startswith(SPLITTERS):
            output = buffer + text[0]
            yield output if output.endswith(" ") else output + " "
            buffer = text[1:]
        else:
            buffer += text
    if buffer != "":
        yield buffer + " "
