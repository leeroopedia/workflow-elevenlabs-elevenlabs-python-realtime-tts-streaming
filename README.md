# Realtime TTS Streaming with ElevenLabs

> Stream text to the ElevenLabs WebSocket API and receive synthesized speech audio in real time — ideal for LLM-powered voice applications.

## Overview

### What is this?

This project implements real-time text-to-speech using ElevenLabs' WebSocket-based streaming input API. Instead of waiting for an entire text to be ready before generating speech, it sends text fragments as they become available and begins playing audio immediately. The result is minimal-latency voice output from progressively generated text.

### Why use this?

Standard TTS APIs require the full text upfront, which adds latency when text is being generated on the fly (e.g., from an LLM). This workflow eliminates that wait by streaming text over a persistent WebSocket connection and receiving audio chunks as soon as they're synthesized. It also includes intelligent text chunking that buffers at natural sentence boundaries for better synthesis quality.

### When to use this?

Use this workflow when text is produced incrementally and you want speech output to begin before the full text is available.

**Example use cases:**

- Voice output for AI chatbots — speak responses as the LLM generates them
- Live narration of AI-generated content (stories, summaries, translations)
- Real-time translation output — translate and speak simultaneously
- Interactive voice prompts that react to streaming data

---

## Quick Start

### Prerequisites

- Python 3.10+
- An [ElevenLabs API key](https://elevenlabs.io/) (free tier available)
- For audio playback: `ffplay` (from ffmpeg) or `mpv`

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-elevenlabs-elevenlabs-python-realtime-tts-streaming.git
cd workflow-elevenlabs-elevenlabs-python-realtime-tts-streaming
pip install -r requirements.txt
```

### Set your API key

```bash
export ELEVENLABS_API_KEY="your-api-key-here"
```

### Basic Usage

```bash
# Stream a text string and play audio through speakers
python scripts/stream_tts.py --text "Hello, how are you doing today?"

# Save to file instead of playing
python scripts/stream_tts.py --text "Hello world" --output output.mp3

# Stream from stdin (e.g., pipe from another process)
echo "Hello world" | python scripts/stream_tts.py --stdin

# Use real-time streaming playback via mpv
python scripts/stream_tts.py --text "Hello world" --stream-playback
```

---

## Project Structure

```
workflow-elevenlabs-elevenlabs-python-realtime-tts-streaming/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── config/
│   └── default.yaml            # Default voice/model/format settings
├── src/
│   ├── __init__.py
│   ├── client/
│   │   ├── __init__.py
│   │   └── elevenlabs_client.py  # API key management and client init
│   ├── streaming/
│   │   ├── __init__.py
│   │   ├── text_chunker.py       # Sentence-boundary text buffering
│   │   └── realtime_streamer.py  # WebSocket TTS streaming orchestrator
│   └── audio/
│       ├── __init__.py
│       └── output.py             # Play, save, and stream audio output
├── scripts/
│   └── stream_tts.py            # Main CLI entry point
└── examples/
    ├── llm_streaming.py         # Simulated LLM → TTS pipeline
    └── save_to_file.py          # Save streamed audio to disk
```

**Why this structure?** The workflow has three distinct concerns — client initialization, WebSocket streaming logic, and audio output — which map cleanly to the `client/`, `streaming/`, and `audio/` packages. The `scripts/` directory provides the CLI entry point, while `examples/` shows integration patterns for common use cases like LLM streaming.

---

## Configuration

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `voice_id` | ElevenLabs voice to use for synthesis | `21m00Tcm4TlvDq8ikWAM` (Rachel) |
| `model_id` | TTS model identifier | `eleven_monolingual_v1` |
| `output_format` | Audio encoding format | `mp3_44100_128` |

Default values are defined in `config/default.yaml` and can be overridden via CLI flags.

### Available Output Formats

| Format | Description |
|--------|-------------|
| `mp3_44100_128` | MP3, 44.1 kHz, 128 kbps (default) |
| `mp3_44100_192` | MP3, 44.1 kHz, 192 kbps |
| `pcm_16000` | Raw PCM, 16 kHz |
| `pcm_24000` | Raw PCM, 24 kHz |
| `ulaw_8000` | μ-law, 8 kHz (telephony) |

### Environment Variables

| Variable | Description |
|----------|-------------|
| `ELEVENLABS_API_KEY` | Your ElevenLabs API key |

---

## Detailed Usage

### Step-by-Step Guide

The realtime TTS streaming workflow follows five steps:

1. **Client Initialization** — Create an ElevenLabs client with your API key. The client automatically sets up a WebSocket-capable TTS sub-client.

2. **Text Source Preparation** — Prepare a Python iterator (generator) that yields text fragments as they become available. This can be an LLM stream, file reader, or any text source.

3. **WebSocket Connection** — The streamer opens a WebSocket to the ElevenLabs streaming-input endpoint, sending voice settings and generation config in the initial handshake.

4. **Streamed Text Input** — Text fragments pass through the `text_chunker`, which buffers at natural punctuation boundaries (`.` `,` `?` `!` `;` `:` etc.) for better synthesis. Each chunk is sent over the WebSocket, and audio is collected via non-blocking receives.

5. **Flush and Collect** — After all text is sent, an empty string signals end-of-input. The client then drains remaining audio chunks until the connection closes.

### CLI Options

```
python scripts/stream_tts.py --help

  --text, -t          Text string to synthesize
  --stdin             Read text from standard input
  --voice-id, -v      ElevenLabs voice ID
  --model-id, -m      ElevenLabs model ID
  --output-format     Audio format (mp3_44100_128, pcm_16000, etc.)
  --output, -o        Save to file instead of playing
  --api-key           API key (or use ELEVENLABS_API_KEY env var)
  --stream-playback   Use mpv for real-time streaming playback
  --debug             Enable debug logging
```

### Using as a Library

```python
from src.client import ElevenLabsRealtimeClient
from src.streaming import RealtimeTTSStreamer
from src.audio import stream_audio

# Initialize
client = ElevenLabsRealtimeClient()
streamer = RealtimeTTSStreamer(
    client=client.sdk_client,
    voice_id="21m00Tcm4TlvDq8ikWAM",
    model_id="eleven_monolingual_v1",
)

# Define your text source (any iterator of strings)
def my_text_source():
    yield "Hello, "
    yield "this is streamed "
    yield "in real time."

# Stream and play
audio = stream_audio(streamer.stream(my_text_source()))
```

### Integration with LLMs

See `examples/llm_streaming.py` for a complete example of piping LLM output through realtime TTS. The key pattern is to yield tokens from your LLM as an iterator and pass it to the streamer:

```python
def openai_stream():
    response = openai.chat.completions.create(
        model="gpt-4", messages=[...], stream=True,
    )
    for chunk in response:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content

audio_stream = streamer.stream(openai_stream())
stream_audio(audio_stream)
```

---

## Development

### Running Syntax Checks

```bash
python -m py_compile scripts/stream_tts.py
python -m py_compile src/client/elevenlabs_client.py
python -m py_compile src/streaming/text_chunker.py
python -m py_compile src/streaming/realtime_streamer.py
python -m py_compile src/audio/output.py
```

### Code Style

This project follows standard Python conventions:

- Type hints on all function signatures
- Docstrings with Args/Returns/Raises sections
- `logging` module for structured output (no print statements in library code)

---

## References

- [ElevenLabs Python SDK](https://github.com/elevenlabs/elevenlabs-python)
- [ElevenLabs API Reference](https://elevenlabs.io/docs/api-reference)
- [ElevenLabs Streaming Input API](https://elevenlabs.io/docs/api-reference/text-to-speech/streaming-input)
- [WebSocket Protocol (RFC 6455)](https://datatracker.ietf.org/doc/html/rfc6455)

---

## License

MIT
