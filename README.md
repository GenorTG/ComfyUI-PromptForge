# Samurai Forge — Model Workflow Suite for ComfyUI

Samurai Forge is a complete workflow layer around the image and video models you already run in ComfyUI:
model, LoRA and media loaders, a local prompt writer with per-family templates, encoding, sampling,
refinement, upscaling, video joining and saving. Every stage is a normal ComfyUI node, so the same
building blocks are wired into the example workflows that ship with the pack.

The pack is **free and MIT-licensed**: copy it, change it, sell what you make with it. Keep the
copyright notice if you redistribute the code.

## Install

1. Install through ComfyUI Manager (search **SamuraiForge** or **Samurai Forge**) and restart ComfyUI,
   or clone this repository into `ComfyUI/custom_nodes/` and restart.
2. Dependencies from `pyproject.toml` are installed by the manager. If you install by hand, run:
   ```
   python -m pip install -r custom_nodes/ComfyUI-SamuraiForge/requirements.txt
   ```
   using the Python that runs ComfyUI (`python_embeded\python.exe` on the portable build).
3. On startup the pack prints which of these are missing, if any:
   `[Samurai Forge] missing optional packages: …` with the exact install command.

### Dependencies, and what needs them

| Package | Needed for |
|---|---|
| `llama-cpp-python` | the **local** prompt writer (GGUF text models). Not needed if you always write through an external API endpoint. |
| `gguf` | GGUF text encoders and GGUF writer models |
| `transformers`, `accelerate`, `bitsandbytes` | safetensors writer models, vision descriptions, quantized models |
| `av` | writing video with audio |
| `flash-linear-attention` | some Anima builds (harmless to omit on other families) |

`llama-cpp-python` compiles on install. If pip tries to build it and fails, use a prebuilt wheel:

```
python -m pip install llama-cpp-python --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
```

For CUDA, replace `cpu` with your CUDA tag (`cu121`, `cu122`, `cu123`, `cu124`) and match the
torch build ComfyUI already uses. A CPU-only wheel still writes prompts, just slower.

### Optional: SesquiLSR latent upscaling

The learned latent upscaler (`SesquiLSR Wan 2.1` / `SesquiLSR Flux 2`) uses the separate
**SesquiLSR** node pack and its weights in `models/latent_upscale_models/` (`upscaler_Wan21*`,
`upscaler_Flux2*`). Keep the pack and the weights from the same release: if the weights were trained
for a newer architecture than the installed pack, the upscale prints a warning and falls back to
bicubic instead of failing the run. The pack's own node is used when present, so its architecture
knowledge applies.
3. Put your model files in the normal ComfyUI model folders (checkpoints, `text_encoders`, `vae`,
   `loras`, `diffusion_models`, `upscale_models`). The pack never downloads a model on its own;
   the small helper files it needs (for example SAM3 checkpoints) are fetched only when you start
   the action that uses them.

## Start using it

1. **Open ComfyUI** and load a workflow. The fastest path is the **Workflows** tab in the left
   sidebar: the pack's templates are listed there. You can also open a JSON file from
   `example_workflows/` through *File → Load*.
2. **Pick a template that matches your model.** Image: Krea 2, MOSS or MiniMax H3 image
   (text-to-image or edit). Video: MiniMax H3 text-to-video, image-to-video, first/last frame,
   reference-to-video, continue-existing, or the long-video **Director**.
3. **Fill the model nodes.** Each pipeline starts with a Model node: choose the checkpoint, clip and
   VAE from the dropdowns. If a file is missing, add its folder under ComfyUI's *Extra model paths*
   (`extra_model_paths.yaml`) and restart.
4. **Write the prompt.** The Idea/Prompt node takes your request; the Prompt Writer turns it into the
   final prompt using a per-family preset. Both work with a local GGUF model or an external
   OpenAI-compatible / Anthropic endpoint (see *Writer backends*).
5. **Queue and watch.** Press **Queue Prompt**. Live previews appear in the graph when the Live
   Preview node is enabled. Results land in `ComfyUI/output/SamuraiForge/` (video in
   `output/SamuraiForgeV2/`), and the Save node can also write a run-metadata JSON next to them.
6. **Save your work.** *Ctrl+S* saves the current graph into ComfyUI's workflow list. The pack's
   Presets node can capture and restore a whole workflow's settings in one click.

## The pipe

Most V2 nodes pass a `SAMURAI_V2_PIPE` between stages. It carries the loaded model, conditioning,
latent and settings, so a pipeline is a straight line: Model → Format → Prompt/Writer → Encode →
Sampling Settings → Sample → (Latent Upscale) → (Refine) → Decode → Save. The legacy 1.30 nodes use
`SAMURAI_PIPE` and separate `MODEL`/`CLIP`/`VAE` links in the same spirit. Core ComfyUI types
(`MODEL`, `CLIP`, `VAE`, `LATENT`, `IMAGE`, `MASK`, `AUDIO`) pass through unchanged, so you can mix
in core nodes at any point.

## What is in the pack

**Image pipeline (V2)** — Model, Format, Sampling Settings, Encode, Sample, Latent Upscale, Refine,
Decode, Save, Compare, Image Scale/Composite, Character Swap, Krea 2 Edit Prepare, Mask/Subject Mask.

**MiniMax H3 video (V2)** — Video Model, References, Encode, Sampling Settings, Sample First Pass,
Upscale Settings, Latent Upscale, Refine, Decode, Join, Preview/Save, First Pass Preview, plus the
long-video trio **Parts → Continuity → Sequence** and the **Director** node.

**Prompting** — Image Prompt / H3 Prompt, Image Prompt Writer / H3 Prompt Writer, Writer Settings,
Writer Reference, Prompt Inspect, Prompt Library, and a local writer engine with per-family presets
(GGUF, transformers, or an external endpoint).

**References and media** — Load Reference Image/Video/Audio, Image References (ordered pictures with
descriptions, SAM3 focus, masks), References Manager, Video Cleanup, Frame Interpolate.

**Workflow tools** — Workflow Presets (save/restore settings), Run Inspect, Show Text, Save Run
Metadata, LoRA Stack / Single LoRA, Lorebook (experimental), Save Image, and the sidebar browsers
for input/output files, templates and saved prompts.

**Legacy 1.30 nodes** — the original all-in-one set (Loader, Sampler, Text Encode, H3 Endless Video,
and so on) stays registered and labelled `Samurai Forge Legacy · …`. It is frozen: same behaviour,
same inputs. New work should use the V2 nodes.

A complete node-by-node reference with every input and output is in **[docs/NODES.md](docs/NODES.md)**.
Registry version statuses, why a release gets flagged, and the `tools/registry.py` helper are in
**[docs/REGISTRY.md](docs/REGISTRY.md)**. What the pipe carries, the order stages run in, and what a
node recomputes when an input changes are in **[docs/PIPE.md](docs/PIPE.md)**.

## Example workflows

`example_workflows/` contains graph templates plus matching API prompts:

- **Image**: `krea_t2i`, `krea_edit`, `moss_t2i`, `moss_edit`, `minimax_t2i`, `minimax_edit`, `anima_t2i`
- **Video**: `h3_t2v`, `h3_i2v`, `h3_fl2v`, `h3_l2v`, `h3_ref2v`, `h3_continue_existing`, `h3_long_video`

The templates ship empty on purpose: no LoRA enabled and no prompt filled in. The edit templates
keep only the edit LoRA they require. Each folder also has `.api.json` files (the same graph in API
format) and `.manifest.json` metadata.

## Writer backends

- **Local**: a GGUF or transformers text model on your machine. Choose it on the writer node; the
  writer downloads nothing. Vision-capable models can also read reference images.
- **External**: any OpenAI-compatible or Anthropic endpoint. Create a profile in the writer's
  *API profile* dropdown; keys are stored locally under `ComfyUI/models/SamuraiForge/` and are never
  sent anywhere else. The pack has no telemetry, analytics, update checks or usage reporting.

## Data and configuration

- `ComfyUI/models/SamuraiForge/` — user data that travels with the models: writer presets, model
  profiles, API profiles, prompt/idea libraries, lorebooks, image tags and descriptions, caches.
- `ComfyUI/user/samuraiforge/` — older per-browser stores; still read as a fallback.
- `ComfyUI/output/SamuraiForge/` and `output/SamuraiForgeV2/` — generated images and videos.
- `presets/` in the pack — shipped writer presets, action presets and model profiles. Your own edits
  go in the `*_extra.json` files, which git ignores.
- Node settings are saved in the workflow itself.

Everything lives under the Samurai Forge names; there are no PromptForge-named data folders left.

## Renamed from PromptForge

The pack was previously published as PromptForge. Node ids changed from `PROMPTFORGE_*` to
`SAMURAI_*`, and the registry entry keeps the id `ComfyUI-PromptForge` so manager updates keep
working. Everything you see — display names, node menu, categories, routes, data folders — is
Samurai Forge.

**Old workflows keep working.** The old `PROMPTFORGE_*` class keys are registered as aliases of the
same nodes, so a graph saved before the rename loads and runs unchanged; the node menu shows both
names until you rebuild a graph. Pipe type strings are `SAMURAI_*` now as well; links saved with the
old `PROMPTFORGE_*` pipe types still execute (values travel by slot), and reconnecting or rebuilding
a node refreshes them. New graphs use the `SAMURAI_*` node ids throughout.

## Troubleshooting

- **Missing node types in an old workflow** — the graph was saved with `PROMPTFORGE_*` ids; load a
  current template instead, or find-and-replace the ids in the JSON.
- **Model dropdowns are empty** — add the model folder in ComfyUI's extra model paths and restart.
- **Writer produces nothing** — check the writer model is loaded and the preset fits your family;
  *Prompt Inspect* prints exactly what the writer received and returned.
- **Runs are slow or run out of memory** — use the Performance node (attention backend, FFN chunks,
  sparse attention) and the H3 Speedup node; lower the megapixels on Format/Upscale Settings.

## License

MIT — see `LICENSE`. Do whatever you want with it.
