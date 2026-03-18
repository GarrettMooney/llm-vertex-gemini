# llm-vertex-gemini

LLM plugin to access Google's Gemini models via [Vertex AI](https://cloud.google.com/vertex-ai).

This is a fork of [llm-gemini](https://github.com/simonw/llm-gemini) adapted to use Vertex AI endpoints with Google Cloud Application Default Credentials instead of Gemini API keys. It provides the same feature set as llm-gemini but routes through Vertex AI.

## Installation

Install this plugin in the same environment as [LLM](https://llm.datasette.io/).
```bash
llm install llm-vertex-gemini
```

## Authentication

This plugin uses Google Cloud Application Default Credentials (ADC). Set up credentials with:

```bash
gcloud auth application-default login
```

Set your project and location via environment variables:

```bash
export GOOGLE_CLOUD_PROJECT=my-project-id
export VERTEX_LOCATION=us-central1  # defaults to us-central1
```

If `GOOGLE_CLOUD_PROJECT` is not set, the plugin will attempt to read the project from your ADC configuration. You can also use `VERTEX_PROJECT` as an alternative variable name.

## Usage

All models are prefixed with `vertex/`:

```bash
llm -m vertex/gemini-2.0-flash "A short joke about a pelican and a walrus"
```

You can set the default model:

```bash
llm models default vertex/gemini-2.0-flash
llm "A joke about a pelican and a walrus"
```

## Available models

- `vertex/gemini-3.1-pro-preview`
- `vertex/gemini-3.1-pro-preview-customtools`
- `vertex/gemini-3-flash-preview`
- `vertex/gemini-3-pro-preview`
- `vertex/gemini-2.5-pro`
- `vertex/gemini-2.5-flash`
- `vertex/gemini-2.5-flash-lite`
- `vertex/gemini-2.0-flash`
- `vertex/gemini-2.0-flash-lite`
- `vertex/gemini-1.5-pro-latest`
- `vertex/gemini-1.5-flash-latest`

Plus many more dated preview and experimental variants. Run `llm models | grep vertex/` to see all available models.

### Images, audio and video

Gemini models on Vertex AI are multi-modal. You can provide images, audio, or video files as input:

```bash
llm -m vertex/gemini-2.0-flash 'extract text' -a image.jpg
```
With a URL:
```bash
llm -m vertex/gemini-2.0-flash-lite 'describe image' -a https://example.com/photo.jpg
```
Audio:
```bash
llm -m vertex/gemini-2.0-flash 'transcribe audio' -a audio.mp3
```
Video:
```bash
llm -m vertex/gemini-2.0-flash 'describe what happens' -a video.mp4
```

### YouTube videos

```bash
llm -m vertex/gemini-3-pro-preview -a 'https://www.youtube.com/watch?v=dQw4w9WgXcQ' \
  'Summarize this video'
```

Use `-o media_resolution X` (low/medium/high/unspecified) to control resolution.

### JSON output

```bash
llm -m vertex/gemini-2.0-flash -o json_object 1 \
  '3 largest cities in California, list of {"name": "..."}'
```

### Structured output (schemas)

```bash
llm -m vertex/gemini-2.0-flash --schema 'name,age int,bio' 'invent a dog'
```

### Code execution

```bash
llm -m vertex/gemini-2.0-flash -o code_execution 1 \
  'use python to calculate (factorial of 13) * 3'
```

### Google search

```bash
llm -m vertex/gemini-2.0-flash -o google_search 1 \
  'What happened in Ireland today?'
```

### URL context

```bash
llm -m vertex/gemini-2.5-flash -o url_context 1 'Latest headline on example.com'
```

### Thinking budget / level

For models that support extended thinking:

```bash
# Token budget (2.5 models)
llm -m vertex/gemini-2.5-flash -o thinking_budget 1024 'solve this problem'

# Thinking level (3.x models)
llm -m vertex/gemini-3-flash-preview -o thinking_level high 'solve this problem'
```

### Chat

```bash
llm chat -m vertex/gemini-2.0-flash
```

### Timeouts

```bash
llm -m vertex/gemini-2.5-flash 'epic saga about mice' -o timeout 1.5
```

## Embeddings

```bash
llm embed -m vertex/text-embedding-004 -c 'hello world'
```

Available embedding models:

- `vertex/text-embedding-004` - 768 dimensions
- `vertex/gemini-embedding-exp-03-07` - 3072 dimensions
- `vertex/gemini-embedding-exp-03-07-2048` through `vertex/gemini-embedding-exp-03-07-128` - truncated variants

## Listing Vertex AI models

```bash
llm vertex models
```

Filter by generation method:
```bash
llm vertex models --method generateContent
```

## Development

```bash
cd llm-vertex-gemini
python3 -m venv venv
source venv/bin/activate
pip install -e '.[test]'
pytest
```
