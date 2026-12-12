# PromptForge — Model Workflow Suite for ComfyUI

PromptForge adds a complete workflow layer around the models you already run in ComfyUI: loaders for models, LoRAs and media, a local prompt writer with per-family templates, encoding, sampling, upscaling, video assembly and saving. Everything is a node, so it works inside normal ComfyUI graphs, and the same stages are wired into the example workflows that ship with the pack.

## Install

1. Install through ComfyUI Manager (search **PromptForge**) or clone this repository into `ComfyUI/custom_nodes/`.
2. Restart ComfyUI. Dependencies from `pyproject.toml` are installed by the manager; if you install by hand, install them with ComfyUI's Python.
3. Open one of the workflows in `example_workflows/` (or the `Workflows` browser in the left sidebar) to see the intended wiring.

## What is in the pack

**Loaders**
- Unified model loader for image and video families, with per-family presets.
- LoRA stack with per-LoRA strength, per-part targeting, a searchable list, `Enabled first` and `Sort A–Z` ordering, silence-all, and a second-pass strength switch.
- Image, video and audio reference loaders, plus a reference board that names assets and feeds them to the writer.

**Prompting**
- Local prompt writer (GGUF, transformers, or an external OpenAI-compatible / Anthropic endpoint) with per-family system templates, structured output, and optional plan-then-prompt flow for multi-clip videos.
- Idea, Action and Prompt nodes; an optional lorebook node for user-managed background knowledge; prompt inspector.
- External API profiles are saved locally and can be selected on the writer nodes.

**Sampling and output**
- Format node for every family: image sizes for image models, and for MiniMax H3 video a **first-pass → second-pass megapixel pair** chosen separately from the aspect.
- Sampling settings with first-pass and refine stages, second-pass size control, sparse-attention speedups, live preview settings, and per-step timing in the console.
- Latent upscale, refine, decode, join/continuity, frame interpolation and video save nodes.

**Workflow tools**
- **H3 Director** node: a timeline for long MiniMax H3 videos with parts, prompts, seeds, assets, joining, review and a full-screen settings view (Video, Join, Writer, Run).
- Presets node (save and restore a workflow's settings), Run Inspect, Show Text, Save Run Metadata.
- Sidebar browsers for input/output files, templates and saved prompts.

## Requirements

- A recent ComfyUI build.
- The model files you intend to use (checkpoints, encoders, VAEs, LoRAs, upscalers). The pack never downloads models on its own except the small helper files it needs, and only when you start that action.
- For the local writer: a text model in one of the supported formats. The writer runs on your machine unless you choose an external endpoint.

## Example workflows

`example_workflows/` contains graph templates and matching API prompts for:

- text-to-image, image edit and two-stage image workflows for Krea 2, MOSS and MiniMax image models
- text-to-video, image-to-video, first/last-frame, last-frame, reference-to-video and continue-existing for MiniMax H3
- the long-video Director workflow

The templates ship empty: no LoRA enabled, no prompt filled in. The edit templates keep only the edit LoRA they require.

## Configuration and data

Node settings are saved in the workflow itself. Local caches, saved prompts, plans, API profiles and library metadata live under `ComfyUI/models/PromptForge/` and `ComfyUI/user/`, never in this repository. Nothing is sent anywhere: the pack has no telemetry, analytics, update checks or usage reporting. Endpoint calls happen only when you configure and use an external writer.

## Notes

- `docs/` collects design notes and per-area documentation.
- `presets/` holds the JSON that configures writer templates, actions and model profiles. User edits go to the `*_extra.json` files, which are ignored by git.
- The registry entry is `ComfyUI-PromptForge`; releases are published from tags.

## License

See `LICENSE`.
