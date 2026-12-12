# Samurai Forge node reference

Every node registered by the pack, grouped by pipeline. Inputs marked **required** are the ones ComfyUI always shows;
optional inputs appear when you add them with the node's `+` button. Outputs list what the node passes on.

`SAMURAI_V2_PIPE` (image/video) and `SAMURAI_PIPE` (legacy) are the pack's own wire types: they carry the
model, conditioning and settings from one stage to the next. Core ComfyUI types (`MODEL`, `CLIP`, `VAE`,
`LATENT`, `IMAGE`, `MASK`, `AUDIO`) pass through unchanged.

## Image pipeline (V2)

### `SAMURAI_V2_IMAGE_CHARACTER_SWAP` — Samurai Forge V2 · Image · Character Swap (MiniMax)

Replace up to three people with characters from reference pictures. Follow it wi

**Inputs:** `pipe` (SAMURAI_V2_PIPE), `image` (IMAGE), `find_1` (STRING = person), `which_1` (COMBO = leftmost), `find_2` (STRING = person), `which_2` (COMBO = second from left), `find_3` (STRING = person), `which_3` (COMBO = third from left), `method` (COMBO = colour marks (swap LoRA)), `notes` (STRING), `sam3_checkpoint` (COMBO), `threshold` (FLOAT = 0.4)

**Optional:** `character_1`, `character_2`, `character_3`, `mask_1`, `mask_2`, `mask_3`

**Outputs:** `SAMURAI_V2_PIPE`, `prompt`, `marked`

### `SAMURAI_V2_IMAGE_COMPARE` — Samurai Forge V2 · Image · Compare

Shows reference and result images side by side in the graph.


**Optional:** `pipe`

**Outputs:** `pipe`

### `SAMURAI_V2_IMAGE_COMPOSITE` — Samurai Forge V2 · Image · Image Composite

Composites a source image onto a destination through a mask.

**Inputs:** `destination` (IMAGE), `source` (IMAGE), `mask` (MASK)

**Outputs:** `IMAGE`

### `SAMURAI_V2_IMAGE_DECODE` — Samurai Forge V2 · Image · Decode

Decodes the latent to images with the workflow VAE.


**Optional:** `pipe`, `vae`, `latent`, `output_scale`

**Outputs:** `pipe`, `images`

### `SAMURAI_V2_IMAGE_ENCODE` — Samurai Forge V2 · Image · Encode

Encodes prompt text and reference images into positive/negative conditioning and the latent.

**Inputs:** `task` (COMBO), `clip_skip` (INT = -1), `pipe_format` (BOOLEAN = True), `width` (INT = 1024), `height` (INT = 1024), `batch_size` (INT = 1)

**Optional:** `pipe`, `model`, `text`, `clip`, `vae`, `latent`, `moss_edit_format`

**Outputs:** `pipe`, `positive`, `negative`, `latent`

### `SAMURAI_V2_IMAGE_FORMAT` — Samurai Forge V2 · Image · Format

Chooses the latent size from a preset, aspect and megapixels and makes the empty latent.

**Inputs:** `sizing` (COMBO = megapixels), `preset` (COMBO = krea square 1024x1024), `aspect` (COMBO = 1:1), `megapixels` (FLOAT = 1.0), `orientation` (COMBO), `width` (INT = 1024), `height` (INT = 1024), `batch_size` (INT = 1)

**Optional:** `pipe`, `model`, `seconds`, `image`, `mask`, `seed`, `divisible_by`

**Outputs:** `pipe`, `latent`

### `SAMURAI_V2_IMAGE_LATENT_UPSCALE` — Samurai Forge V2 · Image · Latent Upscale

Upscales an image latent before decoding, by scale, percent or target megapixels.

**Inputs:** `method` (COMBO = auto), `scale` (FLOAT = 1.41)

**Optional:** `pipe`, `latent`, `mode`, `percent`, `megapixels`

**Outputs:** `pipe`, `latent`

### `SAMURAI_V2_IMAGE_MODEL` — Samurai Forge V2 · Image · Model

Loads the image model family (Krea 2, MOSS, MiniMax image) and its clip/VAE, with dtype and optimization controls.

**Inputs:** `family` (COMBO), `model` (COMBO), `clip` (COMBO), `vae` (COMBO), `weight_dtype` (COMBO = auto), `optimize_for` (COMBO), `clip_device` (COMBO)

**Optional:** `second_model`, `edit_model`, `edit_frame`, `edit_lora`, `edit_mode`

**Outputs:** `pipe`, `model`, `clip`, `vae`, `info`

### `SAMURAI_V2_IMAGE_PROMPT` — Samurai Forge V2 · Image · Image Prompt

Builds the prompt for image workflows from idea, subjects, camera, style and optional references.

**Inputs:** `source` (COMBO = raw), `text` (STRING), `negative` (STRING), `subject_1` (STRING), `subject_2` (STRING), `subject_3` (STRING), `camera` (COMBO = auto), `shot` (COMBO = auto), `angle` (COMBO = auto), `notes` (STRING), `soundscape` (STRING), `music` (STRING = N/A), `generation` (COMBO = image), `negative_goes_to` (COMBO = writer and encoder)

**Optional:** `pipe`, `text_in`, `idea_advanced`, `style`, `edit_mode`, `edit_lora`, `edit_frame`

**Outputs:** `pipe`, `text`

### `SAMURAI_V2_IMAGE_PROMPT_WRITER` — Samurai Forge V2 · Image · Image Prompt Writer

Writes or rewrites the image prompt locally or through an external API, with preset, sampling and retry controls.

**Inputs:** `writer_preset` (COMBO = auto), `seed` (INT = 1), `max_tokens` (INT = 4096), `style_prefix` (STRING), `temperature` (FLOAT = 0.7), `top_p` (FLOAT = 0.9), `top_k` (INT = 30), `repetition_penalty` (FLOAT = 1.05), `presence_penalty` (FLOAT = 0.5), `thinking` (COMBO = on), `checks` (COMBO = strict), `retries` (COMBO = 1)

**Optional:** `pipe`, `writer_model`, `text`, `min_p`, `length_words`, `thinking_tokens`, `agentic`, `revisions`, `writer_llm`, `llm_quantization`, `llm_context_size`, `llm_local_path`, `llm_mmproj_path`, `clip`, `llm_backend`, `api_url`, `api_key`, `api_type`, `api_model`, `api_model_custom`, `api_sampling`, `api_profile`, `api_fallback`, `auto_loras`

**Outputs:** `pipe`, `text`

### `SAMURAI_V2_IMAGE_REFERENCES` — Samurai Forge V2 · Image · Image References

Pictures for an image edit, in order, each with a name and a description: one fo

**Inputs:** `items` (STRING = []), `mask_mode` (COMBO = no mask), `crop_padding` (FLOAT = 0.15), `mask_grow` (INT = 0), `mask_feather` (INT = 0), `fill_holes` (BOOLEAN = False), `clear_disconnected` (BOOLEAN = False), `min_island` (FLOAT = 0.5)

**Optional:** `pipe`, `extra_images`, `sam3_checkpoint`

**Outputs:** `SAMURAI_V2_PIPE`, `image`, `image_b`, `image_c`, `image_d`, `mask`, `mask_b`, `mask_c`, `mask_d`

### `SAMURAI_V2_IMAGE_REFINE` — Samurai Forge V2 · Image · Refine

Runs a second-pass refine on the latent with a refine model for more detail.


**Optional:** `pipe`, `model`, `refine_model`, `latent`

**Outputs:** `pipe`, `latent`

### `SAMURAI_V2_IMAGE_RESULT` — Samurai Forge V2 · Image · Image Result

Set the final image after compositing or other standard IMAGE processing.

**Inputs:** `images` (IMAGE)

**Optional:** `pipe`

**Outputs:** `SAMURAI_V2_PIPE`, `images`

### `SAMURAI_V2_IMAGE_SAMPLE` — Samurai Forge V2 · Image · Sample

Runs the sampler on the conditioning and latent to produce the image latent.


**Optional:** `pipe`, `positive`, `negative`, `latent`, `model`

**Outputs:** `pipe`, `latent`

### `SAMURAI_V2_IMAGE_SAMPLING_SETTINGS` — Samurai Forge V2 · Image · Sampling Settings

Collects the sampling settings for the image pipeline: seed, steps, cfg, sampler, refine stage and caches.

**Inputs:** `seed` (INT = 0), `steps` (INT = 10), `cfg` (FLOAT = 1.0), `sampler_name` (COMBO = euler), `scheduler` (COMBO = simple), `denoise` (FLOAT = 1.0), `refine_denoise` (FLOAT = 0.25), `refine_steps` (INT = 4), `use_nag` (BOOLEAN = False), `nag_phi` (FLOAT = 4.0), `nag_tau` (FLOAT = 2.5), `nag_alpha` (FLOAT = 0.25)

**Optional:** `pipe`, `model`, `easycache`, `easycache_threshold`, `second_stage`, `refine_sampler`, `refine_scheduler`, `refine_cfg`, `refine_seed_mode`, `refine_seed`, `refine_mode`, `stage2_start`, `refine_noise_correct`

**Outputs:** `SAMURAI_V2_PIPE`

### `SAMURAI_V2_IMAGE_SAVE` — Samurai Forge V2 · Image · Save

Saves images with a filename prefix and optional metadata.

**Inputs:** `filename_prefix` (STRING = SamuraiForgeV2)

**Optional:** `pipe`, `images`, `save`

**Outputs:** `pipe`, `images`

### `SAMURAI_V2_IMAGE_SCALE` — Samurai Forge V2 · Image · Image Scale

Resizes an image by width/height or megapixels, with optional crop.

**Inputs:** `image` (IMAGE), `use_format` (BOOLEAN = False), `width` (INT = 1024), `height` (INT = 1024), `crop` (COMBO)

**Optional:** `pipe`

**Outputs:** `IMAGE`

## Krea 2 edit (V2)

### `SAMURAI_V2_KREA_EDIT_PREPARE` — Samurai Forge V2 · Krea 2 · Edit Prepare

Prepares Krea 2 edit inputs: grounding crop, fit mode, reference boost and masks.

**Inputs:** `grounding_px` (INT = 768), `crop_to_mask` (BOOLEAN = False), `fit_mode` (COMBO = fit), `position` (COMBO = aligned), `position_a` (COMBO = aligned), `ref_boost` (FLOAT = 1.0), `ref_boost_a` (FLOAT = 1.0)

**Optional:** `pipe`, `image`, `image_b`, `mask`, `mask_b`, `mask_boost`

**Outputs:** `pipe`

## MiniMax H3 video (V2)

### `SAMURAI_V2_H3_CONTINUITY` — Samurai Forge V2 · MiniMax H3 · Continuity

Controls how parts carry over: frames, transition, overlap, levels and memory frames.

**Inputs:** `mode` (COMBO = continue), `carried_frames` (INT = 22), `transition` (COMBO = cut), `overlap_frames` (INT = 0), `match_levels` (BOOLEAN = True)

**Optional:** `pipe`, `anchor_color`, `memory_frames`

**Outputs:** `SAMURAI_V2_PIPE`

### `SAMURAI_V2_H3_DECODE` — Samurai Forge V2 · MiniMax H3 · Decode

Decodes H3 latents to frames and audio, with tiling and device controls.

**Inputs:** `tile_size` (INT = 256), `frames_per_pass` (INT = 0), `output_device` (COMBO = auto), `audio_normalize` (BOOLEAN = False), `audio_gain_db` (FLOAT = 0.0)

**Optional:** `pipe`, `vae`, `latent`, `audio_from`, `decode_with`

**Outputs:** `pipe`, `images`, `audio`

### `SAMURAI_V2_H3_DIRECTOR` — Samurai Forge V2 · MiniMax H3 · Director

A long MiniMax H3 video on a timeline: parts with their prompts, reference asset

**Inputs:** `seed` (INT = 0), `parts_json` (STRING = [{"text":"", "seconds":5}]), `story` (STRING), `settings` (STRING = {}), `notes` (STRING = {}), `items` (STRING = []), `sam3_checkpoint` (COMBO = auto)

**Optional:** `pipe`, `writer_model`, `first_frame`, `last_frame`, `source_video`, `source_audio`, `resume`

**Outputs:** `pipe`, `images`, `audio`, `report`

### `SAMURAI_V2_H3_ENCODE` — Samurai Forge V2 · MiniMax H3 · Encode

Encodes the H3 prompt and reference conditioning into the video latent.

**Inputs:** `clip_skip` (INT = -1)

**Optional:** `pipe`, `model`, `text`, `clip`, `vae`, `latent`, `seconds`

**Outputs:** `pipe`, `positive`, `negative`, `latent`

### `SAMURAI_V2_H3_FIRST_PASS_PREVIEW` — Samurai Forge V2 · MiniMax H3 · First Pass Preview

Optionally decodes and saves the first pass before the refine pass.

**Inputs:** `enabled` (BOOLEAN = True), `save` (BOOLEAN = True), `filename_prefix` (STRING = video/SamuraiForge_H3_first_pass)

**Optional:** `pipe`, `decode_with`, `show_preview`, `loop_preview`, `autoplay_preview`

**Outputs:** `SAMURAI_V2_PIPE`

### `SAMURAI_V2_H3_JOIN` — Samurai Forge V2 · MiniMax H3 · Join

Joins the previous clip with the new one using overlap and transition settings.

**Inputs:** `use_source` (BOOLEAN = False), `overlap_frames` (INT = 0), `transition` (COMBO = crossfade), `match_levels` (BOOLEAN = True)

**Optional:** `pipe`, `previous`, `images`, `audio`

**Outputs:** `pipe`, `images`, `audio`

### `SAMURAI_V2_H3_LATENT_UPSCALE` — Samurai Forge V2 · MiniMax H3 · Latent Upscale

Applies the chosen H3 latent upscale to the first-pass latent.

**Inputs:** `enabled` (BOOLEAN = True)

**Optional:** `pipe`, `latent`

**Outputs:** `pipe`, `latent`

### `SAMURAI_V2_H3_MODEL` — Samurai Forge V2 · MiniMax H3 · Video Model

Loads the MiniMax H3 video model with its clip, video VAE, audio VAE and decode VAE.

**Inputs:** `model_name` (COMBO), `clip_name` (COMBO), `vae_name` (COMBO), `audio_vae_name` (COMBO), `decode_vae_name` (COMBO = same), `weight_dtype` (COMBO = default), `optimize_for` (COMBO = balanced)

**Optional:** `pipe`, `family`

**Outputs:** `pipe`, `model`, `clip`, `vae`, `audio_vae`, `decode_vae`

### `SAMURAI_V2_H3_PARTS` — Samurai Forge V2 · MiniMax H3 · Parts

Turns a story into a plan of parts, each with its own prompt and seed policy.

**Inputs:** `parts_json` (STRING = [{"text":"", "seconds":5}]), `seed_policy` (COMBO = increment)

**Optional:** `pipe`, `story`

**Outputs:** `pipe`, `plan`

### `SAMURAI_V2_H3_PREVIEW_SAVE` — Samurai Forge V2 · MiniMax H3 · Preview / Save

Encodes and saves the video, with codec, quality, grain, ping-pong and preview controls.

**Inputs:** `save` (BOOLEAN = False), `filename_prefix` (STRING = video/SamuraiForge_H3), `encoder_preset` (COMBO = auto by size), `codec` (COMBO = h265 (cpu x265)), `speed` (COMBO = slow), `rate_control` (COMBO = quality), `quality` (INT = 17), `bitrate_mbit` (INT = 40), `bit_depth` (COMBO = 10), `audio_bitrate_kbps` (INT = 320), `film_grain` (FLOAT = 0.0), `pingpong` (BOOLEAN = False), `save_metadata` (BOOLEAN = True), `show_preview` (BOOLEAN = True), `loop_preview` (BOOLEAN = True), `autoplay_preview` (BOOLEAN = True)

**Optional:** `pipe`, `images`, `audio`, `playback`, `audio_preset`

**Outputs:** `pipe`, `video`

### `SAMURAI_V2_H3_PROMPT` — Samurai Forge V2 · MiniMax H3 · H3 Prompt

Builds the prompt for MiniMax H3 video from idea, subjects, camera, sound and style.

**Inputs:** `source` (COMBO = raw), `text` (STRING), `negative` (STRING), `subject_1` (STRING), `subject_2` (STRING), `subject_3` (STRING), `camera` (COMBO = auto), `shot` (COMBO = auto), `angle` (COMBO = auto), `notes` (STRING), `soundscape` (STRING), `music` (STRING = N/A), `generation` (COMBO = minimax), `negative_goes_to` (COMBO = writer and encoder)

**Optional:** `pipe`, `text_in`, `idea_advanced`, `style`, `edit_mode`, `edit_lora`, `edit_frame`

**Outputs:** `pipe`, `text`

### `SAMURAI_V2_H3_PROMPT_WRITER` — Samurai Forge V2 · MiniMax H3 · H3 Prompt Writer

Writes or rewrites the H3 video prompt locally or through an external API.

**Inputs:** `writer_preset` (COMBO = auto), `seed` (INT = 1), `max_tokens` (INT = 4096), `style_prefix` (STRING), `temperature` (FLOAT = 0.7), `top_p` (FLOAT = 0.9), `top_k` (INT = 30), `repetition_penalty` (FLOAT = 1.05), `presence_penalty` (FLOAT = 0.5), `thinking` (COMBO = on), `checks` (COMBO = strict), `retries` (COMBO = 1)

**Optional:** `pipe`, `writer_model`, `text`, `min_p`, `length_words`, `thinking_tokens`, `agentic`, `revisions`, `writer_llm`, `llm_quantization`, `llm_context_size`, `llm_local_path`, `llm_mmproj_path`, `clip`, `llm_backend`, `api_url`, `api_key`, `api_type`, `api_model`, `api_model_custom`, `api_sampling`, `api_profile`, `api_fallback`, `auto_loras`

**Outputs:** `pipe`, `text`

### `SAMURAI_V2_H3_REFERENCES` — Samurai Forge V2 · MiniMax H3 · References

Selects the H3 input mode and reference images/video/audio for the generation.

**Inputs:** `mode` (COMBO = t2v), `ref_image_size` (COMBO = match), `frame_fit` (COMBO = match first frame)

**Optional:** `pipe`, `first_frame`, `last_frame`, `reference_video`, `reference_audio`, `reference_images`

**Outputs:** `SAMURAI_V2_PIPE`

### `SAMURAI_V2_H3_REFINE` — Samurai Forge V2 · MiniMax H3 · Refine

Runs the H3 refine pass that sharpens the upscaled latent.

**Inputs:** `enabled` (BOOLEAN = True)

**Optional:** `pipe`, `model`, `latent`

**Outputs:** `pipe`, `latent`

### `SAMURAI_V2_H3_SAMPLE` — Samurai Forge V2 · MiniMax H3 · Sample First Pass

Runs the first denoising pass for a MiniMax H3 clip.

**Inputs:** `pipe_settings` (BOOLEAN = True), `steps` (INT = 8), `cfg` (FLOAT = 1.0), `sampler_name` (COMBO = euler), `scheduler` (COMBO = beta57), `shift_video` (FLOAT = 0.0), `shift_audio` (FLOAT = 0.0)

**Optional:** `pipe`, `model`, `positive`, `negative`, `latent`, `seed`

**Outputs:** `pipe`, `latent`

### `SAMURAI_V2_H3_SAMPLING_SETTINGS` — Samurai Forge V2 · MiniMax H3 · Sampling Settings

Collects the H3 sampling settings, including the first-pass/refine split and sigma start.

**Inputs:** `seed` (INT = 0), `steps` (INT = 8), `cfg` (FLOAT = 1.0), `sampler_name` (COMBO = euler), `scheduler` (COMBO = beta57), `shift_video` (FLOAT = 0.0), `shift_audio` (FLOAT = 0.0), `refine_steps` (INT = 3), `refine_cfg` (FLOAT = 1.0), `refine_sampler` (COMBO = er_sde), `refine_scheduler` (COMBO = linear from start), `start_sigma` (FLOAT = 0.9035)

**Optional:** `pipe`

**Outputs:** `SAMURAI_V2_PIPE`

### `SAMURAI_V2_H3_SEQUENCE` — Samurai Forge V2 · MiniMax H3 · Sequence

Runs the planned parts in order and joins them into one video with a run report.

**Inputs:** `max_parts` (INT = 0), `save_first_pass` (BOOLEAN = True)

**Optional:** `pipe`, `prompts_only`, `resume`, `writer_model`, `run_name`, `review`

**Outputs:** `pipe`, `images`, `audio`, `report`

### `SAMURAI_V2_H3_SOURCE_CLIP` — Samurai Forge V2 · MiniMax H3 · Source Clip

Passes the source clip (frames and audio) through for continue/reference jobs.


**Optional:** `pipe`

**Outputs:** `pipe`, `images`, `audio`

### `SAMURAI_V2_H3_SPEEDUP` — Samurai Forge V2 · MiniMax H3 · Experimental Speedup

Optional MiniMax H3 speedups, all off by default. Place it after Performance and

**Inputs:** `sol_attention` (BOOLEAN = False), `sol_when` (COMBO = both passes), `sol_tau` (FLOAT = 1.3), `sol_start_percent` (FLOAT = 0.2), `sol_end_percent` (FLOAT = 1.0), `sol_extra_tokens` (INT = 256), `attention_backend` (COMBO = as loaded), `keep_models_for_first_pass` (BOOLEAN = False), `log_to_console` (BOOLEAN = True)

**Optional:** `pipe`, `model`

**Outputs:** `SAMURAI_V2_PIPE`, `model`

### `SAMURAI_V2_H3_UPSCALE_SETTINGS` — Samurai Forge V2 · MiniMax H3 · Upscale Settings

Chooses the H3 second-pass upscale model and size (percent or megapixels).

**Inputs:** `upscale_model` (COMBO = minimax_h3_latent_upscaler_3d_conv_v1_fp32.pth), `enabled` (BOOLEAN = False), `mode` (COMBO = megapixels), `percent` (FLOAT = 200.0), `megapixels` (FLOAT = 1.0)

**Optional:** `pipe`

**Outputs:** `SAMURAI_V2_PIPE`

### `SAMURAI_V2_H3_WRITER_SETTINGS` — Samurai Forge V2 · MiniMax H3 · Writer Settings

How the Director's writer writes: template, model, sampling, retries and review.

**Inputs:** `writer_preset` (COMBO = auto), `style_prefix` (STRING), `max_tokens` (INT = 4096), `temperature` (FLOAT = 0.55), `top_p` (FLOAT = 0.9), `top_k` (INT = 30), `repetition_penalty` (FLOAT = 1.05), `presence_penalty` (FLOAT = 0.5), `thinking` (COMBO = on), `checks` (COMBO = strict), `retries` (COMBO = 1)

**Optional:** `pipe`, `min_p`, `length_words`, `thinking_tokens`, `agentic`, `revisions`, `writer_llm`, `llm_quantization`, `llm_context_size`, `llm_local_path`, `llm_mmproj_path`, `clip`, `llm_backend`, `api_url`, `api_key`, `api_type`, `api_model`, `api_model_custom`, `api_sampling`, `api_profile`, `api_fallback`

**Outputs:** `pipe`

## Shared and prompting (V2)

### `SAMURAI_V2_MASK_PREPARE` — Samurai Forge V2 · Mask · Mask Prepare

Prepares a mask: invert, grow, feather.

**Inputs:** `mask` (MASK), `invert` (BOOLEAN = False), `grow` (INT = 0), `feather` (INT = 0)

**Outputs:** `MASK`

### `SAMURAI_V2_PERFORMANCE` — Samurai Forge V2 · Performance · Performance

Applies the performance patch stack to a model: attention backend, FFN chunking, sparse attention and SLG layers.

**Inputs:** `attention` (COMBO), `ffn_chunks` (INT = 2), `sparse_attention` (BOOLEAN = False), `keep_percent` (FLOAT = 10.0), `use_slg` (BOOLEAN = False), `slg_layers` (STRING = 22), `slg_start` (FLOAT = 0.0), `slg_end` (FLOAT = 0.5)

**Optional:** `pipe`, `model`

**Outputs:** `SAMURAI_V2_PIPE`, `model`

### `SAMURAI_V2_SUBJECT_MASK` — Samurai Forge V2 · Shared · Subject Mask

Native SAM3 text segmentation. Select a SAM3 checkpoint containing its text enco

**Inputs:** `image` (IMAGE), `checkpoint` (COMBO), `subject` (STRING = face, hair, neck), `threshold` (FLOAT = 0.5), `refine_iterations` (INT = 2)

**Optional:** `pipe`

**Outputs:** `SAMURAI_V2_PIPE`, `mask`

### `SAMURAI_V2_WRITER_MODEL` — Samurai Forge V2 · Shared · Writer Model (now in the Prompt Writer)

Loads the local text model used by the prompt writers; the writer nodes now embed this choice.

**Inputs:** `model` (COMBO = [gguf] [LOCAL Q4] [VISION] Qwen3.8-9B Distill Heretic GGUF [9B, vision]), `quantization` (COMBO = auto), `context_size` (INT = 0), `local_model_path` (STRING), `mmproj_path` (STRING)

**Optional:** `clip`

**Outputs:** `writer_model`, `report`

## Legacy 1.30 nodes

### `SAMURAI_ConfigFinder` — Samurai Forge Legacy · Config Finder

Legacy node, replaced by the per-family settings report. Scan local models and c

**Inputs:** `scope` (['all local', 'selected'] = all local), `model` (['connected clip', '────── local models (on disk, ready) ──────', '[gguf] [LOCAL Q4] [VISION] Qwen3.8-9B Distill Heretic GGUF [9B, vision]', '[safetensors] [LOCAL] text_encoders/Qwen3.5-9B-heretic-ara-v1-nvfp4-convrot-int8/qwen3.5-9b-heretic-ara-v1_nvfp4_convrot_int8.safetensors', '[safetensors] [LOCAL] text_encoders/minimax_h3_image_pe_heretic_nvfp4.safetensors', '[safetensors] [LOCAL] text_encoders/qwen3-0.6b-abliterated.safetensors', '[safetensors] [LOCAL] text_encoders/qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors', '[safetensors] [LOCAL] text_encoders/qwen_0.6b_ace15.safetensors', '[safetensors] [LOCAL] text_encoders/qwen_4b_ace15.safetensors', '────── not downloaded (fetched on first use) ──────', '[gguf] [DOWNLOAD] [TEXT] Qwen3-8B abliterated GGUF [8B]', '[gguf] [DOWNLOAD] [TEXT] Qwen3-14B abliterated GGUF [14B]', '[gguf] [DOWNLOAD] [VISION] Qwen3-VL-4B abliterated GGUF [4B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3-VL-8B abliterated GGUF [8B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen2.5-VL-7B abliterated GGUF [7B, vision]', '[gguf] [DOWNLOAD] [TEXT] Qwen2.5-14B abliterated GGUF [14B]', '[gguf] [DOWNLOAD] [TEXT] Phi-4-14B abliterated GGUF [14B]', '[gguf] [DOWNLOAD] [TEXT] Llama-3.3-8B Thinking Heretic GGUF [8B]', '[gguf] [DOWNLOAD] [TEXT] Ministral-8B abliterated GGUF [8B]', '[gguf] [DOWNLOAD] [VISION dl] Gemma-4-12B Heretic GGUF [12B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Gemma-4-E4B Heretic GGUF [4B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Gemma-4-12B QAT Uncensored GGUF [12B, vision]', '[gguf] [DOWNLOAD] [VISION] Qwen3.8-9B Heretic GGUF [9B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-4B Uncensored GGUF [4B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-9B Defiant Fable GGUF [9B]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-9B Uncensored HauhauCS Aggressive GGUF [9B]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.6-27B Fable Fusion GGUF [27B]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-4B Claude OS Heretic GGUF [4B]', '[safetensors] [DOWNLOAD] Qwen3-8B abliterated (HF) [8B]', '[safetensors] [DOWNLOAD] Qwen3-14B abliterated (HF) [14B]', '[safetensors] [DOWNLOAD] Qwen3-VL-4B abliterated (HF) [4B, vision]', '[safetensors] [DOWNLOAD] Qwen2.5-VL-7B abliterated (HF) [7B, vision]', '[safetensors] [DOWNLOAD] Gemma-3-12B abliterated (HF) [12B, vision]', '[safetensors] [DOWNLOAD] Llama-3-8B abliterated (HF) [8B]', '[safetensors] [DOWNLOAD] Qwen3.5-9B Defiant Fable Heretic (HF) [9B]', '[safetensors] [DOWNLOAD] Qwen3.5-4B Deckard Heretic Thinking (HF) [4B, text-only]', '[safetensors] [DOWNLOAD] Qwen3.6-27B Fable Fusion Heretic (HF) [27B]'] = [gguf] [LOCAL Q4] [VISION] Qwen3.8-9B Distill Heretic GGUF [9B, vision]), `quantization` (['auto', 'fp16', 'q8', 'q6', 'q5', 'q4'] = auto)

**Outputs:** `REPORT`

### `SAMURAI_EditLora` — Samurai Forge Legacy · Edit LoRA

Legacy node, replaced by the per-family edit LoRA node.

**Inputs:** `model` (MODEL), `family` (['Krea 2', 'Krea 2 (general edit)', 'MOSS Image'] = Krea 2), `strength` (FLOAT = 1.0), `enabled` (BOOLEAN = True)

**Outputs:** `MODEL`

### `SAMURAI_EmptyLatent` — Samurai Forge Legacy · Empty Latent

Legacy node, replaced by the per-family latent node. Empty latent for any model 

**Inputs:** `family` (['auto', 'SD 1.5', 'SDXL / Illustrious / Pony', 'SD 3 / 3.5', 'Flux.1', 'Flux.2 / Klein', 'Chroma', 'Qwen Image', 'Anima', 'Krea 2', 'MOSS Image', 'Z-Image', 'Lumina 2', 'HiDream', 'MiniMax H3', 'Wan 2.x', 'LTX Video', 'Hunyuan Video', 'Cosmos', 'Mochi'] = auto), `kind` (['image', 'video'] = image), `res_mode` (['aspect + megapixels', 'preset', 'custom'] = aspect + megapixels), `aspect_ratio` (['1:1', '6:5', '5:4', '4:3', '7:5', '3:2', '16:10', '5:3', '16:9', '2:1', '21:9', '12:5', '5:2', '3:1', '32:9'] = 1:1), `megapixels` (FLOAT = 1.0), `preset` (['1024x1024', '768x768', '512x512', '1152x896', '1216x832', '1344x768', '1536x640', '848x480', '1024x576', '1280x720', '1920x1080', '2560x1440', '768x512'] = 1024x1024), `width` (INT = 1024), `height` (INT = 1024), `orientation` (['landscape', 'portrait'] = landscape), `randomize_ratio` (BOOLEAN = False), `ratio_pool` (STRING), `randomize_orientation` (BOOLEAN = False), `seed` (INT = 0), `frames` (INT = 81), `seconds` (FLOAT = 0.0), `fps` (INT = 24), `batch_size` (INT = 1)

**Optional:** `model`, `pipe`

**Outputs:** `LATENT`, `WIDTH`, `HEIGHT`, `FRAMES`, `INFO`, `FRAME_INFO`

### `SAMURAI_FrameInterpolate` — Samurai Forge Legacy · Frame Interpolate (low memory)

Legacy node, replaced by Samurai Forge Frame Interpolate (new key). RIFE / FILM 

**Inputs:** `frames` (IMAGE), `multiplier` (INT = 2), `ckpt_name` (['rife_v4.26.safetensors', 'blend (no model, instant)'] = rife_v4.26.safetensors)

**Optional:** `batch_size`, `overlap`, `scale`, `clear_cache`, `auto`

**Outputs:** `IMAGE`

### `SAMURAI_H3Action` — Samurai Forge Legacy · H3 Action (adult presets)

Legacy node, replaced by Samurai Forge MiniMax H3 Action (new). Adult content fr

**Inputs:** `category` (['random', 'Solo female', 'Solo male', 'Oral', 'Hands', 'Positions', 'Anal', 'Other'] = Solo female), `action` (['random', 'Solo - standing, still', 'Solo - walking toward camera', 'Solo - turning in place', 'Solo - seated on a chair', 'Solo - self touching, lying down', 'Solo - self touching, standing', 'Solo - self touching, sitting', 'Solo - masturbating with a hand', 'Solo - masturbating with a toy', 'Solo - toy, standing against a wall', 'Solo - in the shower', 'Solo - in front of a mirror', 'Solo - male, jerking off', 'Solo - male, jerking off with a toy', 'Solo - striptease', 'Oral - blowjob, kneeling', 'Oral - blowjob, lying between the legs', 'Oral - blowjob, from the side', 'Oral - face sitting', 'Oral - cunnilingus', 'Oral - 69', 'Oral - deepthroat, kneeling', 'Hands - handjob', 'Hands - handjob from behind', 'Hands - fingering from behind', 'Hands - titfuck, lying', 'Hands - titfuck, sitting', 'Hands - mutual masturbation', 'Position - missionary', 'Position - missionary, legs on shoulders', 'Position - missionary, pillow under the hips', 'Position - prone bone', 'Position - spooning', 'Position - scissoring', 'Position - cowgirl', 'Position - cowgirl, leaning back', 'Position - reverse cowgirl', 'Position - reverse cowgirl, leaning forward', 'Position - lotus', 'Position - seated reverse', 'Position - seated on the edge of the bed', 'Position - edge of the bed', 'Position - standing, face to face', 'Position - standing, from behind', 'Position - standing, one leg up', 'Position - against the wall', 'Position - standing 69', 'Position - doggy style', 'Position - doggy style, facing a mirror', 'Position - kneeling, pulled up by the hips', 'Position - leapfrog', 'Position - wheelbarrow', 'Position - anal, doggy style', 'Position - anal, missionary', 'Position - anal, spooning', 'Position - anal, cowgirl', 'Position - intercrural, between the thighs', 'Position - footjob', 'Position - piledriver', 'Position - butterfly', 'Position - V', 'Solo - female, sitting on the floor', 'Solo - female, kneeling upright', 'Solo - female, on all fours', 'Solo - female, lying with a pillow', 'Solo - female, two fingers inside', 'Solo - female, toy on the clitoris', 'Solo - female, toy from behind', 'Solo - female, in the bath', 'Solo - female, sitting on a washing machine', 'Solo - female, mirror, standing', 'Solo - male, sitting, jerking off', 'Solo - male, lying, jerking off', 'Solo - male, standing in the shower', 'Solo - male, toy, on all fours', 'Position - standing anal, from behind', 'Position - prone bone anal', 'Position - lotus anal', 'Position - reverse cowgirl anal, lean forward', 'Position - spooning, top leg raised', 'Position - mission, slow and deep', 'Position - table, bent over', 'Position - squatting cowgirl', 'Position - sitting on his lap, grinding', 'Position - standing, her back arched', 'Position - edge of the bed, legs up', 'Oral - blowjob, from below', 'Oral - cunnilingus, from behind', 'Hands - fingering, standing'] = Solo - standing, still), `camera_angle` (['random', "(writer's choice)", 'POV (the viewer is B)', 'POV (the viewer is A)', 'side view, full bodies', 'from behind', 'side view, close on the hips', 'front view', 'close-up on the action', 'wide shot', 'high angle, looking down', 'low angle, looking up', 'over the shoulder', 'handheld', 'static, locked off', 'slow orbit'] = (writer's choice))

**Optional:** `penetration`, `subject_1_from`, `subject_1_look`, `subject_2_from`, `subject_2_look`, `subject_3_from`, `subject_3_look`, `notes`, `negative_prompt`, `dialogue`, `dialogue_language`, `dialogue_language_other`

**Outputs:** `action`

### `SAMURAI_H3ContinueFrom` — Samurai Forge Legacy · H3 Continue Existing Video

Legacy node, replaced by Samurai Forge MiniMax H3 Continue (new). Extend a video

**Inputs:** `video` (IMAGE)

**Optional:** `audio`

**Outputs:** `continue_from`

### `SAMURAI_H3Continuity` — Samurai Forge Legacy · H3 Continuity

Legacy node, replaced by Samurai Forge MiniMax H3 Joins (new). How each part con

**Inputs:** `how_parts_join` (['carry the last frames forward', 'give the ending as a reference video', 'independent parts (no carry-over)'] = carry the last frames forward), `story_style` (['continue the same shot', 'let the story decide', 'cut to a new shot'] = continue the same shot), `carried_frames` (['1', '5', '22', '39', '56', '73'] = 22), `smooth_joins` (BOOLEAN = True), `check_joins` (BOOLEAN = False), `join_retries` (INT = 1)

**Outputs:** `continuity`

### `SAMURAI_H3Format` — Samurai Forge Legacy · H3 Video Format

Legacy node, replaced by Samurai Forge MiniMax H3 Format (new). How big and how 

**Inputs:** `aspect_ratio` (['1:1', '6:5', '5:4', '4:3', '7:5', '3:2', '16:10', '5:3', '16:9', '2:1', '21:9', '12:5', '5:2', '3:1', '32:9'] = 16:9), `orientation` (['landscape', 'portrait'] = landscape), `megapixels` (FLOAT = 0.5), `seconds` (FLOAT = 5.0)

**Outputs:** `format`

### `SAMURAI_H3Generate` — Samurai Forge Legacy · H3 Endless Video

Legacy node, replaced by Samurai Forge MiniMax H3 Generate (new). Makes a long M

**Inputs:** `model` (MODEL), `clip` (CLIP), `vae` (VAE), `audio_vae` (VAE), `writer` (SAMURAI_MODEL), `seed` (INT = 0)

**Optional:** `idea`, `action`, `writer_settings`, `references`, `format`, `continuity`, `sampling`, `second_stage`, `preview`, `performance`, `modes`, `parts`, `continue_from`, `decode_vae`

**Outputs:** `frames`, `audio`, `prompts`, `report`, `first_pass_frames`, `first_pass_audio`

### `SAMURAI_H3Idea` — Samurai Forge Legacy · H3 Idea (my text)

Legacy node, replaced by Samurai Forge MiniMax H3 Prompt (new). Your own text: w

**Inputs:** `general_prompt` (STRING)

**Optional:** `negative_prompt`, `dialogue`, `dialogue_language`, `dialogue_language_other`

**Outputs:** `idea`

### `SAMURAI_H3Modes` — Samurai Forge Legacy · H3 Modes

Legacy node, replaced by Samurai Forge MiniMax H3 Generate (new). What kind of v

**Inputs:** `mode` (['T2V - text to video', 'I2V - first frame to video', 'L2V - last frame to video', 'FL2V - first and last frame to video', 'REF2V - references (pictures, videos, sounds)'] = T2V - text to video), `generation` (['one clip', 'several parts (endless video)'] = one clip), `extend_existing_video` (BOOLEAN = False), `two_stage_upscale` (BOOLEAN = True), `prompt_source` (['my idea (Idea node)', 'action preset (Action node)', 'parts (Parts node)'] = my idea (Idea node))

**Outputs:** `modes`

### `SAMURAI_H3Parts` — Samurai Forge Legacy · H3 Parts (long video)

Legacy node, replaced by Samurai Forge MiniMax H3 Parts (new). For a long video 

**Inputs:** `parts` (INT = 3), `part_prompts` (STRING), `part_notes` (STRING), `category` (['random', 'Solo female', 'Solo male', 'Oral', 'Hands', 'Positions', 'Anal', 'Other'] = Solo female), `action` (['random', 'Solo - standing, still', 'Solo - walking toward camera', 'Solo - turning in place', 'Solo - seated on a chair', 'Solo - self touching, lying down', 'Solo - self touching, standing', 'Solo - self touching, sitting', 'Solo - masturbating with a hand', 'Solo - masturbating with a toy', 'Solo - toy, standing against a wall', 'Solo - in the shower', 'Solo - in front of a mirror', 'Solo - male, jerking off', 'Solo - male, jerking off with a toy', 'Solo - striptease', 'Oral - blowjob, kneeling', 'Oral - blowjob, lying between the legs', 'Oral - blowjob, from the side', 'Oral - face sitting', 'Oral - cunnilingus', 'Oral - 69', 'Oral - deepthroat, kneeling', 'Hands - handjob', 'Hands - handjob from behind', 'Hands - fingering from behind', 'Hands - titfuck, lying', 'Hands - titfuck, sitting', 'Hands - mutual masturbation', 'Position - missionary', 'Position - missionary, legs on shoulders', 'Position - missionary, pillow under the hips', 'Position - prone bone', 'Position - spooning', 'Position - scissoring', 'Position - cowgirl', 'Position - cowgirl, leaning back', 'Position - reverse cowgirl', 'Position - reverse cowgirl, leaning forward', 'Position - lotus', 'Position - seated reverse', 'Position - seated on the edge of the bed', 'Position - edge of the bed', 'Position - standing, face to face', 'Position - standing, from behind', 'Position - standing, one leg up', 'Position - against the wall', 'Position - standing 69', 'Position - doggy style', 'Position - doggy style, facing a mirror', 'Position - kneeling, pulled up by the hips', 'Position - leapfrog', 'Position - wheelbarrow', 'Position - anal, doggy style', 'Position - anal, missionary', 'Position - anal, spooning', 'Position - anal, cowgirl', 'Position - intercrural, between the thighs', 'Position - footjob', 'Position - piledriver', 'Position - butterfly', 'Position - V', 'Solo - female, sitting on the floor', 'Solo - female, kneeling upright', 'Solo - female, on all fours', 'Solo - female, lying with a pillow', 'Solo - female, two fingers inside', 'Solo - female, toy on the clitoris', 'Solo - female, toy from behind', 'Solo - female, in the bath', 'Solo - female, sitting on a washing machine', 'Solo - female, mirror, standing', 'Solo - male, sitting, jerking off', 'Solo - male, lying, jerking off', 'Solo - male, standing in the shower', 'Solo - male, toy, on all fours', 'Position - standing anal, from behind', 'Position - prone bone anal', 'Position - lotus anal', 'Position - reverse cowgirl anal, lean forward', 'Position - spooning, top leg raised', 'Position - mission, slow and deep', 'Position - table, bent over', 'Position - squatting cowgirl', 'Position - sitting on his lap, grinding', 'Position - standing, her back arched', 'Position - edge of the bed, legs up', 'Oral - blowjob, from below', 'Oral - cunnilingus, from behind', 'Hands - fingering, standing'] = Solo - standing, still)

**Optional:** `penetration`, `camera_angle`, `subject_1_from`, `subject_1_look`, `subject_2_from`, `subject_2_look`, `subject_3_from`, `subject_3_look`

**Outputs:** `parts`

### `SAMURAI_H3Performance` — Samurai Forge Legacy · H3 Speed and Memory

Legacy node, replaced by Samurai Forge MiniMax H3 Speed (new). Speed and memory 

**Inputs:** `attention` (['comfy kitchen attention', 'pytorch attention', 'as connected'] = comfy kitchen attention), `ffn_chunks` (INT = 3), `sparse_attention` (BOOLEAN = False), `keep_percent` (FLOAT = 10.0), `decode_tile` (INT = 0), `decode_frames` (INT = 0), `decode_tiles` (INT = 0), `decode_output` (['auto', 'gpu', 'cpu'] = auto), `decode_retry` (BOOLEAN = True)

**Outputs:** `performance`

### `SAMURAI_H3Preview` — Samurai Forge Legacy · H3 Live Preview

Legacy node, replaced by Samurai Forge MiniMax H3 Preview (new). What you see wh

**Inputs:** `mode` (['live', 'none', "ComfyUI's own"] = live), `frames` (INT = 4), `fps` (INT = 8), `size` (INT = 512), `decoder` (['latent2rgb (instant, no file)', 'minimaxH3Preview_v10.safetensors', 'taeh3-approx.safetensors'] = taeh3-approx.safetensors)

**Outputs:** `preview`

### `SAMURAI_H3References` — Samurai Forge Legacy · H3 References

Legacy node, replaced by Samurai Forge MiniMax H3 References (new). Everything t


**Optional:** `first_frame`, `last_frame`, `image_1`, `description_1`, `image_2`, `description_2`, `image_3`, `description_3`, `image_4`, `image_5`, `image_6`, `image_7`, `image_8`, `image_9`, `video_1`, `video_audio_1`, `video_2`, `video_audio_2`, `video_3`, `video_audio_3`, `audio_1`, `audio_2`, `audio_3`, `description_4`, `description_5`, `description_6`, `description_7`, `description_8`, `description_9`, `video_description_1`, `video_description_2`, `video_description_3`, `audio_description_1`, `audio_description_2`, `audio_description_3`

**Outputs:** `references`

### `SAMURAI_H3Sampling` — Samurai Forge Legacy · H3 Sampling

Legacy node, replaced by Samurai Forge MiniMax H3 Sampler (new). How every part 

**Inputs:** `sampler_name` (['euler', 'euler_cfg_pp', 'euler_ancestral', 'euler_ancestral_cfg_pp', 'heun', 'heunpp2', 'exp_heun_2_x0', 'exp_heun_2_x0_sde', 'dpm_2', 'dpm_2_ancestral', 'lms', 'dpm_fast', 'dpm_adaptive', 'dpmpp_2s_ancestral', 'dpmpp_2s_ancestral_cfg_pp', 'dpmpp_sde', 'dpmpp_sde_gpu', 'dpmpp_2m', 'dpmpp_2m_cfg_pp', 'dpmpp_2m_sde', 'dpmpp_2m_sde_gpu', 'dpmpp_2m_sde_heun', 'dpmpp_2m_sde_heun_gpu', 'dpmpp_3m_sde', 'dpmpp_3m_sde_gpu', 'ddpm', 'lcm', 'ipndm', 'ipndm_v', 'deis', 'cfgpp_ud10_ab', 'res_multistep', 'res_multistep_cfg_pp', 'res_multistep_ancestral', 'res_multistep_ancestral_cfg_pp', 'gradient_estimation', 'gradient_estimation_cfg_pp', 'er_sde', 'seeds_2', 'seeds_3', 'sa_solver', 'sa_solver_pece', 'ddim', 'uni_pc', 'uni_pc_bh2', 'legacy_rk', 'rk', 'rk_beta', 'deis_3m_ode', 'deis_2m_ode', 'deis_3m', 'deis_2m', 'res_6s_ode', 'res_5s_ode', 'res_3s_ode', 'res_2s_ode', 'res_3m_ode', 'res_2m_ode', 'res_6s', 'res_5s', 'res_3s', 'res_2s', 'res_3m', 'res_2m'] = euler), `scheduler` (['simple', 'sgm_uniform', 'karras', 'exponential', 'ddim_uniform', 'beta', 'normal', 'linear_quadratic', 'kl_optimal', 'bong_tangent', 'beta57'] = beta57), `steps` (INT = 8), `cfg` (FLOAT = 1.0), `shift_video` (FLOAT = 0.0), `shift_audio` (FLOAT = 0.0)

**Outputs:** `sampling`

### `SAMURAI_H3SecondStage` — Samurai Forge Legacy · H3 Second Stage (upscale)

Legacy node, replaced by Samurai Forge MiniMax H3 Upscale (new). Connect this to

**Inputs:** `upscale_model` (['Minimax_h3_NEXORA_LatentUpscaler_FP16_Steps400.safetensors', 'Minimax_h3_NEXORA_LatentUpscaler_FP16_Steps6056.safetensors', 'minimax_h3_bf16_CONSERVATIVE_v5.safetensors', 'minimax_h3_latent_upscaler_3d_conv_v1_fp16.safetensors', 'minimax_h3_latent_upscaler_3d_conv_v1_fp32.pth'] = minimax_h3_latent_upscaler_3d_conv_v1_fp32.pth), `size_mode` (['scale by multiplier', 'megapixels', 'target dimensions'] = scale by multiplier), `scale` (FLOAT = 2.0), `megapixels` (FLOAT = 1.0), `width` (INT = 1280), `height` (INT = 704), `align` (INT = 32), `precision` (['fp16', 'bf16', 'fp32'] = fp16), `steps` (INT = 3), `start_sigma` (FLOAT = 0.9035), `sampler_name` (['euler', 'euler_cfg_pp', 'euler_ancestral', 'euler_ancestral_cfg_pp', 'heun', 'heunpp2', 'exp_heun_2_x0', 'exp_heun_2_x0_sde', 'dpm_2', 'dpm_2_ancestral', 'lms', 'dpm_fast', 'dpm_adaptive', 'dpmpp_2s_ancestral', 'dpmpp_2s_ancestral_cfg_pp', 'dpmpp_sde', 'dpmpp_sde_gpu', 'dpmpp_2m', 'dpmpp_2m_cfg_pp', 'dpmpp_2m_sde', 'dpmpp_2m_sde_gpu', 'dpmpp_2m_sde_heun', 'dpmpp_2m_sde_heun_gpu', 'dpmpp_3m_sde', 'dpmpp_3m_sde_gpu', 'ddpm', 'lcm', 'ipndm', 'ipndm_v', 'deis', 'cfgpp_ud10_ab', 'res_multistep', 'res_multistep_cfg_pp', 'res_multistep_ancestral', 'res_multistep_ancestral_cfg_pp', 'gradient_estimation', 'gradient_estimation_cfg_pp', 'er_sde', 'seeds_2', 'seeds_3', 'sa_solver', 'sa_solver_pece', 'ddim', 'uni_pc', 'uni_pc_bh2', 'legacy_rk', 'rk', 'rk_beta', 'deis_3m_ode', 'deis_2m_ode', 'deis_3m', 'deis_2m', 'res_6s_ode', 'res_5s_ode', 'res_3s_ode', 'res_2s_ode', 'res_3m_ode', 'res_2m_ode', 'res_6s', 'res_5s', 'res_3s', 'res_2s', 'res_3m', 'res_2m'] = er_sde)

**Optional:** `model`

**Outputs:** `second_stage`

### `SAMURAI_H3Writer` — Samurai Forge Legacy · H3 Prompt Writer Settings

Legacy node, replaced by Samurai Forge MiniMax H3 Prompt (new). How the prompt w

**Inputs:** `use_prompt_writer` (BOOLEAN = True), `prompt_template` (['automatic (by mode and style)', 'MiniMax H3 FL2VA', 'MiniMax H3 FL2VA (legacy)', 'MiniMax H3 I2VA', 'MiniMax H3 I2VA (legacy)', 'MiniMax H3 L2VA', 'MiniMax H3 L2VA (legacy)', 'MiniMax H3 Ref2VA', 'MiniMax H3 Ref2VA (legacy)', 'MiniMax H3 T2VA', 'MiniMax H3 T2VA (legacy)', 'MiniMax H3 T2VA lean'] = automatic (by mode and style)), `prompt_style` (['standard', 'NSFW'] = standard), `writer_creativity` (FLOAT = 0.7), `writer_top_p` (FLOAT = 0.8), `writer_top_k` (INT = 20), `writer_repetition_penalty` (FLOAT = 1.0), `writer_presence_penalty` (FLOAT = 1.0), `writer_max_tokens` (INT = 3072), `check_prompts` (BOOLEAN = True), `review_prompts` (BOOLEAN = False)

**Outputs:** `writer_settings`

### `SAMURAI_ImageScale` — Samurai Forge Legacy · Image Scale

Legacy node, replaced by Samurai Forge Image Scale (new key).

**Inputs:** `image` (IMAGE), `megapixels` (FLOAT = 1.0), `method` (['lanczos', 'area', 'bilinear', 'bicubic', 'nearest-exact'] = lanczos), `step` (INT = 16)

**Outputs:** `IMAGE`, `WIDTH`, `HEIGHT`

### `SAMURAI_KreaEditEncode` — Samurai Forge Legacy · Krea Edit Encode

Legacy node, replaced by Samurai Forge Krea 2 Edit Encode (new).

**Inputs:** `clip` (CLIP), `prompt` (STRING), `negative` (STRING = deformed, blurry, bad anatomy, bad hands, low quality), `image` (IMAGE)

**Optional:** `grounding_px`, `system_prompt`

**Outputs:** `POSITIVE`, `NEGATIVE`

### `SAMURAI_KreaEditModelPatch` — Samurai Forge Legacy · Krea Edit Model Patch

Legacy node, replaced by Samurai Forge Krea 2 Edit (new).

**Inputs:** `model` (MODEL), `source_latent` (LATENT), `use_nag` (BOOLEAN = True)

**Optional:** `nag_negative`, `source_latent_b`, `ref_boost`, `ref_boost_a`, `ref_boost_mask`, `fit_mode`, `vae`, `source_image`, `target_latent`, `ref_position`, `ref_position_a`, `phi`, `tau`, `alpha`

**Outputs:** `MODEL`

### `SAMURAI_KreaNAG` — Samurai Forge Legacy · Krea NAG

Legacy node, replaced by the Krea 2 sampler.

**Inputs:** `model` (MODEL), `use_nag` (BOOLEAN = False)

**Optional:** `nag_negative`, `ref_position`, `ref_position_a`, `phi`, `tau`, `alpha`

**Outputs:** `MODEL`

### `SAMURAI_LoadAudio` — Samurai Forge Legacy · Load Audio

Legacy node, replaced by Samurai Forge Load Audio (new key). Load a sound from t

**Inputs:** `audio` (['', 'Inwestowanie w nieruchomości komercyjne krok po kroku – od czego zacząć_ _ rentiers academy.mp3', 'pf_cleanup_probe.mp4', 'pf_continue_source.mp4', 'pf_dir_test.mp4', 'pf_dir_test.wav', 'pf_q_source.mp4', 'pf_test_audio.wav', 'pf_test_source.mp4', 'pf_test_video.mp4', 'star_b.wav', 'voice-message-1793790121540.wav', 'wav_voice_05.wav']), `description` (STRING), `enabled` (BOOLEAN = True)

**Outputs:** `AUDIO`, `DESCRIPTION`

### `SAMURAI_LoadImage` — Samurai Forge Legacy · Load Image

Legacy node, replaced by Samurai Forge Load Image (new key). Load an image from 

**Inputs:** `image` (STRING), `description` (STRING), `enabled` (BOOLEAN = True)

**Outputs:** `IMAGE`, `MASK`, `DESCRIPTION`, `NAME`

### `SAMURAI_LoadVideo` — Samurai Forge Legacy · Load Video

Legacy node, replaced by Samurai Forge Load Video (new key). Load a video from t

**Inputs:** `video` (['', 'pf_cleanup_probe.mp4', 'pf_continue_source.mp4', 'pf_dir_test.mp4', 'pf_q_source.mp4', 'pf_test_source.mp4', 'pf_test_video.mp4']), `description` (STRING), `enabled` (BOOLEAN = True), `max_seconds` (FLOAT = 15.0)

**Outputs:** `IMAGES`, `AUDIO`, `DESCRIPTION`

### `SAMURAI_Loader` — Samurai Forge Legacy · Loader

Legacy node, replaced by the per-family loader. Loads a model, its text encoders

**Inputs:** `model` (['[ckpt] MiniMax H3/no tags/10Eros_Max_8stepTurbo_v1.0_hybrid-int8_HQ.safetensors', '[unet] Anima/anime/AnimaIka_v52.safetensors', '[unet] Anima/anime/mistoon_anima.safetensors', '[unet] Krea 2 Turbo/realistic/krea2_photographic_turbo_fp8_scaled.safetensors', '[unet] Krea 2/concept/krea2_turbo_anime_int8_convrot.safetensors', '[unet] Krea 2/concept/snofs_krea_v1_6_turbo_int8_convrot.safetensors', '[unet] Krea 2/realistic/FinePorn_V7_NVFP4.safetensors', '[unet] MOSS Image/moss/Dirty-MossV3.safetensors', '[unet] MiniMax H3 Image/finetunes/binyuan_H3image_edit_V2.0.safetensors', '[unet] MiniMax H3/fl2va/dasiwa_minimax_h3_ref2va_v5xs_pruned_graviton_turbo_int8_row-wise_convrot_runtime_mixed.safetensors', '[unet] MiniMax H3/video/Sulphur3_10ErosMax_SingularityV2_TriPRISM_TurboFusion_realism_int8_convrot.safetensors', '[unet] acestep_v1.5_merge_sft_turbo_ta_0.5.safetensors']), `family` (['auto', 'SD 1.5', 'SDXL / Illustrious / Pony', 'SD 3 / 3.5', 'Flux.1', 'Flux.2 / Klein', 'Flux.3', 'Chroma', 'Qwen Image', 'Anima', 'Krea 2', 'MOSS Image', 'Z-Image', 'Lumina 2', 'HiDream', 'Hunyuan Image', 'OmniGen 2', 'PixArt', 'AuraFlow', 'MiniMax H3 Image', 'MiniMax H3', 'Wan 2.x', 'LTX Video', 'Hunyuan Video', 'Cosmos', 'Mochi', 'CogVideoX', 'Kandinsky 5', 'ACE-Step (audio)', 'Stable Audio'] = auto), `weight_dtype` (['auto', 'default', 'fp8_e4m3fn', 'fp8_e4m3fn_fast', 'fp8_e5m2', 'bf16', 'fp16', 'fp32'] = auto), `optimize_for` (['balanced', 'quality', 'speed'] = balanced), `clip_1` (['(baked-in)', '(none)', '[te] Qwen3.5-9B-heretic-ara-v1-nvfp4-convrot-int8/qwen3.5-9b-heretic-ara-v1_nvfp4_convrot_int8.safetensors', '[te] clip_g.safetensors', '[te] clip_l.safetensors', '[te] minimax_h3_image_pe_heretic_nvfp4.safetensors', '[te] qwen3-0.6b-abliterated.safetensors', '[te] qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors', '[te] qwen_0.6b_ace15.safetensors', '[te] qwen_4b_ace15.safetensors', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated-Q8_0.gguf', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated.mmproj-F32.gguf'] = (baked-in)), `clip_2` (['(baked-in)', '(none)', '[te] Qwen3.5-9B-heretic-ara-v1-nvfp4-convrot-int8/qwen3.5-9b-heretic-ara-v1_nvfp4_convrot_int8.safetensors', '[te] clip_g.safetensors', '[te] clip_l.safetensors', '[te] minimax_h3_image_pe_heretic_nvfp4.safetensors', '[te] qwen3-0.6b-abliterated.safetensors', '[te] qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors', '[te] qwen_0.6b_ace15.safetensors', '[te] qwen_4b_ace15.safetensors', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated-Q8_0.gguf', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated.mmproj-F32.gguf'] = (none)), `clip_3` (['(baked-in)', '(none)', '[te] Qwen3.5-9B-heretic-ara-v1-nvfp4-convrot-int8/qwen3.5-9b-heretic-ara-v1_nvfp4_convrot_int8.safetensors', '[te] clip_g.safetensors', '[te] clip_l.safetensors', '[te] minimax_h3_image_pe_heretic_nvfp4.safetensors', '[te] qwen3-0.6b-abliterated.safetensors', '[te] qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors', '[te] qwen_0.6b_ace15.safetensors', '[te] qwen_4b_ace15.safetensors', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated-Q8_0.gguf', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated.mmproj-F32.gguf'] = (none)), `clip_4` (['(baked-in)', '(none)', '[te] Qwen3.5-9B-heretic-ara-v1-nvfp4-convrot-int8/qwen3.5-9b-heretic-ara-v1_nvfp4_convrot_int8.safetensors', '[te] clip_g.safetensors', '[te] clip_l.safetensors', '[te] minimax_h3_image_pe_heretic_nvfp4.safetensors', '[te] qwen3-0.6b-abliterated.safetensors', '[te] qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors', '[te] qwen_0.6b_ace15.safetensors', '[te] qwen_4b_ace15.safetensors', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated-Q8_0.gguf', '[gguf] Huihui-Qwen3-VL-4B-Instruct-abliterated/Huihui-Qwen3-VL-4B-Instruct-abliterated.mmproj-F32.gguf'] = (none)), `clip_type` (['auto', 'stable_diffusion', 'stable_cascade', 'sd3', 'stable_audio', 'hunyuan_dit', 'flux', 'mochi', 'ltxv', 'hunyuan_video', 'pixart', 'cosmos', 'lumina2', 'wan', 'hidream', 'chroma', 'ace', 'omnigen2', 'qwen_image', 'hunyuan_image', 'hunyuan_video_15', 'ovis', 'kandinsky5', 'kandinsky5_image', 'newbie', 'flux2', 'longcat_image', 'cogvideox', 'lens', 'pixeldit', 'ideogram4', 'boogu', 'krea2', 'joyimage', 'mage', 'minimax', 'yue2', 'flux3', 'moss_image', 'fibo2', 'pan2'] = auto), `clip_device` (['default', 'cpu'] = default), `vae` (['(baked-in)', '(none)', 'MiniMax-H3-X2-Detail-v1.safetensors', 'MiniMax-H3-X2-Detail-v1_int8_convrot.safetensors', 'Wan2.1_VAE_upscale2x_imageonly_real_v1.safetensors', 'Wan2_1_VAE_fp32.safetensors', 'ace_1.5_vae.safetensors', 'ae.safetensors', 'flux1dev.safetensors', 'flux2-vae.safetensors', 'krea2RealVae_v10.safetensors', 'minimaxH3Preview_v10.safetensors', 'minimax_h3_audio_vae_fp32.safetensors', 'minimax_h3_image_vae_fp16.safetensors', 'minimax_h3_video_vae_int8_convrot.safetensors', 'ostris_h3_image_vae_fp16.safetensors', 'qwen_image_vae.safetensors', 'taeh3.safetensors', 'wan_2.1_vae.safetensors', 'taeh3-approx.safetensors', 'pixel_space'] = (baked-in)), `audio_vae` (['(baked-in)', '(none)', 'MiniMax-H3-X2-Detail-v1.safetensors', 'MiniMax-H3-X2-Detail-v1_int8_convrot.safetensors', 'Wan2.1_VAE_upscale2x_imageonly_real_v1.safetensors', 'Wan2_1_VAE_fp32.safetensors', 'ace_1.5_vae.safetensors', 'ae.safetensors', 'flux1dev.safetensors', 'flux2-vae.safetensors', 'krea2RealVae_v10.safetensors', 'minimaxH3Preview_v10.safetensors', 'minimax_h3_audio_vae_fp32.safetensors', 'minimax_h3_image_vae_fp16.safetensors', 'minimax_h3_video_vae_int8_convrot.safetensors', 'ostris_h3_image_vae_fp16.safetensors', 'qwen_image_vae.safetensors', 'taeh3.safetensors', 'wan_2.1_vae.safetensors', 'taeh3-approx.safetensors', 'pixel_space'] = (none)), `extra_vae` (['(baked-in)', '(none)', 'MiniMax-H3-X2-Detail-v1.safetensors', 'MiniMax-H3-X2-Detail-v1_int8_convrot.safetensors', 'Wan2.1_VAE_upscale2x_imageonly_real_v1.safetensors', 'Wan2_1_VAE_fp32.safetensors', 'ace_1.5_vae.safetensors', 'ae.safetensors', 'flux1dev.safetensors', 'flux2-vae.safetensors', 'krea2RealVae_v10.safetensors', 'minimaxH3Preview_v10.safetensors', 'minimax_h3_audio_vae_fp32.safetensors', 'minimax_h3_image_vae_fp16.safetensors', 'minimax_h3_video_vae_int8_convrot.safetensors', 'ostris_h3_image_vae_fp16.safetensors', 'qwen_image_vae.safetensors', 'taeh3.safetensors', 'wan_2.1_vae.safetensors', 'taeh3-approx.safetensors', 'pixel_space'] = (none))

**Outputs:** `MODEL`, `CLIP`, `VAE`, `AUDIO_VAE`, `EXTRA_VAE`, `INFO`, `PIPE`

### `SAMURAI_LoraLoader` — Samurai Forge Legacy · LoRA Loader

Legacy node, replaced by the per-family LoRA loader. Searchable LoRA list with p

**Inputs:** `model` (MODEL), `loras` (STRING = {}), `seed` (INT = 0), `skip_mismatched` (BOOLEAN = True)

**Optional:** `clip`, `pipe`, `balance`, `balance_floor`

**Outputs:** `MODEL`, `CLIP`, `TRIGGER_WORDS`, `REPORT`

### `SAMURAI_MiniMaxDecode` — Samurai Forge Legacy · MiniMax H3 VAE Decode

Legacy node, replaced by Samurai Forge MiniMax H3 Decode (new). MiniMax H3 video

**Inputs:** `samples` (LATENT), `vae` (VAE), `tile_size` (INT = 0), `frames_per_pass` (INT = 0), `tiles_per_call` (INT = 0), `output_device` (['auto', 'gpu', 'cpu'] = auto), `retry_on_oom` (BOOLEAN = True)

**Outputs:** `images`, `INFO`

### `SAMURAI_Model` — Samurai Forge Legacy · Prompt Model

Legacy node, replaced by the per-family model node. Samurai Forge model and runt

**Inputs:** `model` (['connected clip', '────── local models (on disk, ready) ──────', '[gguf] [LOCAL Q4] [VISION] Qwen3.8-9B Distill Heretic GGUF [9B, vision]', '[safetensors] [LOCAL] text_encoders/Qwen3.5-9B-heretic-ara-v1-nvfp4-convrot-int8/qwen3.5-9b-heretic-ara-v1_nvfp4_convrot_int8.safetensors', '[safetensors] [LOCAL] text_encoders/minimax_h3_image_pe_heretic_nvfp4.safetensors', '[safetensors] [LOCAL] text_encoders/qwen3-0.6b-abliterated.safetensors', '[safetensors] [LOCAL] text_encoders/qwen3vl_32b_heretic_minimax_h3_nvfp4.safetensors', '[safetensors] [LOCAL] text_encoders/qwen_0.6b_ace15.safetensors', '[safetensors] [LOCAL] text_encoders/qwen_4b_ace15.safetensors', '────── not downloaded (fetched on first use) ──────', '[gguf] [DOWNLOAD] [TEXT] Qwen3-8B abliterated GGUF [8B]', '[gguf] [DOWNLOAD] [TEXT] Qwen3-14B abliterated GGUF [14B]', '[gguf] [DOWNLOAD] [VISION] Qwen3-VL-4B abliterated GGUF [4B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3-VL-8B abliterated GGUF [8B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen2.5-VL-7B abliterated GGUF [7B, vision]', '[gguf] [DOWNLOAD] [TEXT] Qwen2.5-14B abliterated GGUF [14B]', '[gguf] [DOWNLOAD] [TEXT] Phi-4-14B abliterated GGUF [14B]', '[gguf] [DOWNLOAD] [TEXT] Llama-3.3-8B Thinking Heretic GGUF [8B]', '[gguf] [DOWNLOAD] [TEXT] Ministral-8B abliterated GGUF [8B]', '[gguf] [DOWNLOAD] [VISION dl] Gemma-4-12B Heretic GGUF [12B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Gemma-4-E4B Heretic GGUF [4B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Gemma-4-12B QAT Uncensored GGUF [12B, vision]', '[gguf] [DOWNLOAD] [VISION] Qwen3.8-9B Heretic GGUF [9B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-4B Uncensored GGUF [4B, vision]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-9B Defiant Fable GGUF [9B]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-9B Uncensored HauhauCS Aggressive GGUF [9B]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.6-27B Fable Fusion GGUF [27B]', '[gguf] [DOWNLOAD] [VISION dl] Qwen3.5-4B Claude OS Heretic GGUF [4B]', '[safetensors] [DOWNLOAD] Qwen3-8B abliterated (HF) [8B]', '[safetensors] [DOWNLOAD] Qwen3-14B abliterated (HF) [14B]', '[safetensors] [DOWNLOAD] Qwen3-VL-4B abliterated (HF) [4B, vision]', '[safetensors] [DOWNLOAD] Qwen2.5-VL-7B abliterated (HF) [7B, vision]', '[safetensors] [DOWNLOAD] Gemma-3-12B abliterated (HF) [12B, vision]', '[safetensors] [DOWNLOAD] Llama-3-8B abliterated (HF) [8B]', '[safetensors] [DOWNLOAD] Qwen3.5-9B Defiant Fable Heretic (HF) [9B]', '[safetensors] [DOWNLOAD] Qwen3.5-4B Deckard Heretic Thinking (HF) [4B, text-only]', '[safetensors] [DOWNLOAD] Qwen3.6-27B Fable Fusion Heretic (HF) [27B]'] = [gguf] [LOCAL Q4] [VISION] Qwen3.8-9B Distill Heretic GGUF [9B, vision]), `quantization` (['auto', 'fp16', 'q8', 'q6', 'q5', 'q4'] = auto), `context_size` (INT = 0), `local_model_path` (STRING), `mmproj_path` (STRING)

**Optional:** `clip`

**Outputs:** `MODEL`, `REPORT`

### `SAMURAI_MossEditEncode` — Samurai Forge Legacy · MOSS Edit Encode

Legacy node, replaced by Samurai Forge MOSS Image Encode (new).

**Inputs:** `clip` (CLIP), `prompt` (STRING), `negative` (STRING = nsfw, worst quality, bad anatomy, watermark, jpeg artifact), `edit_format` (['ai-toolkit', 'ai-toolkit (kv_cache off)', 'Moss-Image-Edit'] = Moss-Image-Edit), `image` (IMAGE)

**Optional:** `image2`, `image3`, `image4`, `image_strength`, `negative_image_strength`, `vae`

**Outputs:** `POSITIVE`, `NEGATIVE`

### `SAMURAI_PreviewOverride` — Samurai Forge Legacy · Preview Override

Legacy node, replaced by Samurai Forge Preview Override (new key). Live preview 

**Inputs:** `model` (MODEL), `max_resolution` (INT = 768), `jpeg_quality` (INT = 80), `suppress_default_preview` (BOOLEAN = True), `preview_frames` (INT = 8), `preview_fps` (INT = 12), `tiny_vae` (['latent2rgb (instant, no file)', 'minimaxH3Preview_v10.safetensors', 'taeh3-approx.safetensors'] = taeh3-approx.safetensors)

**Outputs:** `model`

### `SAMURAI_PromptEnhancer` — Samurai Forge Legacy · Prompt Enhancer

Legacy node, replaced by the per-family enhancer node. Writes the prompt for the

**Inputs:** `model` (SAMURAI_MODEL), `prompt_text` (STRING), `mode` (['text_only', 'inputs'] = text_only), `enhancement_preset` (['auto', 'ACE-Step 1.5', 'Anima Tags', 'Artistic Style', 'Creative Rewrite', 'Detailed Visual', 'Enhance', 'Krea 2 Edit', 'Krea 2 Edit - Two People', 'Krea 2 Edit - Two References', 'Krea 2 Identity Edit', 'Krea 2 T2I', 'Krea 2 T2I lean', 'MOSS Image Edit', 'MOSS Image T2I', 'MiniMax H3 FL2VA', 'MiniMax H3 FL2VA (legacy)', 'MiniMax H3 I2VA', 'MiniMax H3 I2VA (legacy)', 'MiniMax H3 L2VA', 'MiniMax H3 L2VA (legacy)', 'MiniMax H3 Ref2VA', 'MiniMax H3 Ref2VA (legacy)', 'MiniMax H3 T2VA', 'MiniMax H3 T2VA (legacy)', 'MiniMax H3 T2VA lean', 'MiniMax Image Combine', 'MiniMax Image Edit', 'MiniMax Image T2I', 'MiniMax Image T2I lean', 'Qwen Image Edit', 'Qwen Image T2I', 'Technical Specs'] = auto), `seed` (INT = 1), `max_tokens` (INT = 3072), `temperature` (FLOAT = 0.7), `top_p` (FLOAT = 0.9), `top_k` (INT = 30), `min_p` (FLOAT = 0.0), `num_beams` (INT = 1), `repetition_penalty` (FLOAT = 1.0), `presence_penalty` (FLOAT = 0.5), `system_prompt_override` (STRING)

**Optional:** `video_seconds`, `image`, `image2`, `image3`, `video`, `frame_count`, `negative_prompt`, `pipe`, `dialogue`, `dialogue_language`, `dialogue_language_other`, `auto_retry`, `continuation`, `context_video`, `rules`, `frame_info`, `length_words`, `llm_backend`, `api_url`, `api_key`, `api_type`, `api_model`, `api_model_custom`, `api_sampling`, `api_profile`, `api_fallback`

**Outputs:** `ENHANCED_PROMPT`, `THINKING`, `REQUEST`

### `SAMURAI_PromptLibrary` — Samurai Forge Legacy · Prompt Library

Legacy node, replaced by Samurai Forge Prompt Library (new key).

**Inputs:** `text` (STRING)

**Outputs:** `STRING`

### `SAMURAI_QuantizeModel` — Samurai Forge Legacy · Quantize Model (NVFP4 / INT8)

Legacy node, replaced by Samurai Forge Quantize Model (new key). Converts a diff

**Inputs:** `model` (['Anima/anime/AnimaIka_v52.safetensors', 'Anima/anime/mistoon_anima.safetensors', 'Krea 2 Turbo/realistic/krea2_photographic_turbo_fp8_scaled.safetensors', 'Krea 2/concept/krea2_turbo_anime_int8_convrot.safetensors', 'Krea 2/concept/snofs_krea_v1_6_turbo_int8_convrot.safetensors', 'Krea 2/realistic/FinePorn_V7_NVFP4.safetensors', 'MOSS Image/moss/Dirty-MossV3.safetensors', 'MiniMax H3 Image/finetunes/binyuan_H3image_edit_V2.0.safetensors', 'MiniMax H3/fl2va/dasiwa_minimax_h3_ref2va_v5xs_pruned_graviton_turbo_int8_row-wise_convrot_runtime_mixed.safetensors', 'MiniMax H3/video/Sulphur3_10ErosMax_SingularityV2_TriPRISM_TurboFusion_realism_int8_convrot.safetensors', 'acestep_v1.5_merge_sft_turbo_ta_0.5.safetensors']), `format` (['nvfp4', 'int8_convrot'] = nvfp4), `family` (['auto', 'SD 1.5', 'SDXL / Illustrious / Pony', 'SD 3 / 3.5', 'Flux.1', 'Flux.2 / Klein', 'Flux.3', 'Chroma', 'Qwen Image', 'Anima', 'Krea 2', 'MOSS Image', 'Z-Image', 'Lumina 2', 'HiDream', 'Hunyuan Image', 'OmniGen 2', 'PixArt', 'AuraFlow', 'MiniMax H3 Image', 'MiniMax H3', 'Wan 2.x', 'LTX Video', 'Hunyuan Video', 'Cosmos', 'Mochi', 'CogVideoX', 'Kandinsky 5', 'ACE-Step (audio)', 'Stable Audio'] = auto), `keep_edge_blocks` (INT = 0), `extra_keep` (STRING), `output_name` (STRING), `overwrite` (BOOLEAN = False)

**Outputs:** `INFO`

### `SAMURAI_QuantizeTextEncoder` — Samurai Forge Legacy · Quantize Text Encoder (NVFP4 / INT8, MTP)

Legacy node, replaced by Samurai Forge Quantize Text Encoder (new key). Turns a 

**Inputs:** `folder` (['(no model folder found in models/LLM or models/text_encoders)']), `format` (['mixed', 'nvfp4', 'int8_convrot'] = mixed), `keep_edge_blocks` (INT = 0), `output_name` (STRING), `overwrite` (BOOLEAN = False)

**Outputs:** `INFO`

### `SAMURAI_Sampler` — Samurai Forge Legacy · Sampler

Legacy node, replaced by the per-family sampler. KSampler with family-aware sche

**Inputs:** `model` (MODEL), `positive` (CONDITIONING), `negative` (CONDITIONING), `latent_image` (LATENT), `seed` (INT = 0), `steps` (INT = 20), `cfg` (FLOAT = 4.0), `sampler_name` (['euler', 'euler_cfg_pp', 'euler_ancestral', 'euler_ancestral_cfg_pp', 'heun', 'heunpp2', 'exp_heun_2_x0', 'exp_heun_2_x0_sde', 'dpm_2', 'dpm_2_ancestral', 'lms', 'dpm_fast', 'dpm_adaptive', 'dpmpp_2s_ancestral', 'dpmpp_2s_ancestral_cfg_pp', 'dpmpp_sde', 'dpmpp_sde_gpu', 'dpmpp_2m', 'dpmpp_2m_cfg_pp', 'dpmpp_2m_sde', 'dpmpp_2m_sde_gpu', 'dpmpp_2m_sde_heun', 'dpmpp_2m_sde_heun_gpu', 'dpmpp_3m_sde', 'dpmpp_3m_sde_gpu', 'ddpm', 'lcm', 'ipndm', 'ipndm_v', 'deis', 'cfgpp_ud10_ab', 'res_multistep', 'res_multistep_cfg_pp', 'res_multistep_ancestral', 'res_multistep_ancestral_cfg_pp', 'gradient_estimation', 'gradient_estimation_cfg_pp', 'er_sde', 'seeds_2', 'seeds_3', 'sa_solver', 'sa_solver_pece', 'ddim', 'uni_pc', 'uni_pc_bh2', 'legacy_rk', 'rk', 'rk_beta', 'deis_3m_ode', 'deis_2m_ode', 'deis_3m', 'deis_2m', 'res_6s_ode', 'res_5s_ode', 'res_3s_ode', 'res_2s_ode', 'res_3m_ode', 'res_2m_ode', 'res_6s', 'res_5s', 'res_3s', 'res_2s', 'res_3m', 'res_2m'] = euler), `scheduler` (['auto', 'simple', 'sgm_uniform', 'karras', 'exponential', 'ddim_uniform', 'beta', 'normal', 'linear_quadratic', 'kl_optimal', 'bong_tangent', 'beta57'] = auto), `denoise` (FLOAT = 1.0), `runs` (INT = 1)

**Optional:** `pipe`, `sigmas`, `custom_sigmas`, `step_cache`, `cache_threshold`, `cache_start`, `cache_end`, `start_at_step`, `end_at_step`, `add_noise`, `preview`

**Outputs:** `LATENT`, `SIGMAS`, `INFO`

### `SAMURAI_SaveImage` — Samurai Forge Legacy · Save Image

Legacy node, replaced by Samurai Forge Save Image (new key).

**Inputs:** `images` (IMAGE), `filename_prefix` (STRING = Samurai Forge/image)

**Optional:** `save`

### `SAMURAI_SaveVideo` — Samurai Forge Legacy · Save Video (fast)

Legacy node, replaced by Samurai Forge MiniMax H3 Save Video (new). VHS-style vi

**Inputs:** `images` (IMAGE), `frame_rate` (FLOAT = 24.0), `filename_prefix` (STRING = Samurai Forge/video), `codec` (['h264 (nvenc)', 'h265 (nvenc)', 'av1 (nvenc, RTX 40+)', 'h264 (cpu x264)', 'h265 (cpu x265)', 'av1 (cpu svt-av1)'] = h264 (nvenc)), `speed` (['fastest', 'fast', 'balanced', 'slow'] = slow), `rate_control` (['quality', 'bitrate'] = quality), `quality` (INT = 19), `bitrate_mbit` (INT = 15), `bit_depth` (['8', '10'] = 8), `save_output` (BOOLEAN = True), `pingpong` (BOOLEAN = False), `save_metadata` (BOOLEAN = True)

**Optional:** `audio`, `audio_bitrate_kbps`, `show_preview`, `loop_preview`, `autoplay_preview`, `film_grain`

### `SAMURAI_SkipLayerGuidance` — Samurai Forge Legacy · Skip Layer Guidance

Legacy node, replaced by the per-family sampler.

**Inputs:** `model` (MODEL), `single_layers` (STRING = 22), `start_percent` (FLOAT = 0.0), `end_percent` (FLOAT = 1.0)

**Outputs:** `MODEL`

### `SAMURAI_TextEncode` — Samurai Forge Legacy · Text Encode

Legacy node, replaced by the per-family encode node.

**Inputs:** `clip` (CLIP), `text` (STRING), `negative` (STRING = worst quality, bad anatomy, watermark, jpeg artifact)

**Outputs:** `POSITIVE`, `NEGATIVE`

### `SAMURAI_TwoStageSampler` — Samurai Forge Two-Stage Sampler

Runs two models on one denoise: stage 1 to a boundary sigma, stage 2 from exactl

**Inputs:** `stage1_model` (MODEL), `stage2_model` (MODEL), `positive` (CONDITIONING), `negative` (CONDITIONING), `latent_image` (LATENT), `seed` (INT = 0), `handoff_percent` (FLOAT = 50.0), `stage1_steps` (INT = 8), `stage1_cfg` (FLOAT = 1.0), `stage1_sampler_name` (['euler', 'euler_cfg_pp', 'euler_ancestral', 'euler_ancestral_cfg_pp', 'heun', 'heunpp2', 'exp_heun_2_x0', 'exp_heun_2_x0_sde', 'dpm_2', 'dpm_2_ancestral', 'lms', 'dpm_fast', 'dpm_adaptive', 'dpmpp_2s_ancestral', 'dpmpp_2s_ancestral_cfg_pp', 'dpmpp_sde', 'dpmpp_sde_gpu', 'dpmpp_2m', 'dpmpp_2m_cfg_pp', 'dpmpp_2m_sde', 'dpmpp_2m_sde_gpu', 'dpmpp_2m_sde_heun', 'dpmpp_2m_sde_heun_gpu', 'dpmpp_3m_sde', 'dpmpp_3m_sde_gpu', 'ddpm', 'lcm', 'ipndm', 'ipndm_v', 'deis', 'cfgpp_ud10_ab', 'res_multistep', 'res_multistep_cfg_pp', 'res_multistep_ancestral', 'res_multistep_ancestral_cfg_pp', 'gradient_estimation', 'gradient_estimation_cfg_pp', 'er_sde', 'seeds_2', 'seeds_3', 'sa_solver', 'sa_solver_pece', 'ddim', 'uni_pc', 'uni_pc_bh2', 'legacy_rk', 'rk', 'rk_beta', 'deis_3m_ode', 'deis_2m_ode', 'deis_3m', 'deis_2m', 'res_6s_ode', 'res_5s_ode', 'res_3s_ode', 'res_2s_ode', 'res_3m_ode', 'res_2m_ode', 'res_6s', 'res_5s', 'res_3s', 'res_2s', 'res_3m', 'res_2m'] = euler), `stage1_scheduler` (['simple', 'sgm_uniform', 'karras', 'exponential', 'ddim_uniform', 'beta', 'normal', 'linear_quadratic', 'kl_optimal', 'bong_tangent', 'beta57'] = simple), `stage2_steps` (INT = 8), `stage2_cfg` (FLOAT = 1.0), `stage2_sampler_name` (['euler', 'euler_cfg_pp', 'euler_ancestral', 'euler_ancestral_cfg_pp', 'heun', 'heunpp2', 'exp_heun_2_x0', 'exp_heun_2_x0_sde', 'dpm_2', 'dpm_2_ancestral', 'lms', 'dpm_fast', 'dpm_adaptive', 'dpmpp_2s_ancestral', 'dpmpp_2s_ancestral_cfg_pp', 'dpmpp_sde', 'dpmpp_sde_gpu', 'dpmpp_2m', 'dpmpp_2m_cfg_pp', 'dpmpp_2m_sde', 'dpmpp_2m_sde_gpu', 'dpmpp_2m_sde_heun', 'dpmpp_2m_sde_heun_gpu', 'dpmpp_3m_sde', 'dpmpp_3m_sde_gpu', 'ddpm', 'lcm', 'ipndm', 'ipndm_v', 'deis', 'cfgpp_ud10_ab', 'res_multistep', 'res_multistep_cfg_pp', 'res_multistep_ancestral', 'res_multistep_ancestral_cfg_pp', 'gradient_estimation', 'gradient_estimation_cfg_pp', 'er_sde', 'seeds_2', 'seeds_3', 'sa_solver', 'sa_solver_pece', 'ddim', 'uni_pc', 'uni_pc_bh2', 'legacy_rk', 'rk', 'rk_beta', 'deis_3m_ode', 'deis_2m_ode', 'deis_3m', 'deis_2m', 'res_6s_ode', 'res_5s_ode', 'res_3s_ode', 'res_2s_ode', 'res_3m_ode', 'res_2m_ode', 'res_6s', 'res_5s', 'res_3s', 'res_2s', 'res_3m', 'res_2m'] = euler), `stage2_scheduler` (['simple', 'sgm_uniform', 'karras', 'exponential', 'ddim_uniform', 'beta', 'normal', 'linear_quadratic', 'kl_optimal', 'bong_tangent', 'beta57'] = simple), `final_megapixels` (FLOAT = 0.0)

**Optional:** `upscale_method`, `stage2_positive`, `stage2_negative`

**Outputs:** `LATENT`, `INFO`

### `SAMURAI_VAEDecode` — Samurai Forge Legacy · VAE Decode

Legacy node, replaced by the per-family decoder.

**Inputs:** `samples` (LATENT), `vae` (VAE)

**Outputs:** `IMAGE`
