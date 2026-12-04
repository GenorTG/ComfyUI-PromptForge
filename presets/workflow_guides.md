=== krea_t2i
# Krea 2: text to image
Type what you want in **Prompt** and queue. Nothing else is needed.

=== krea_edit
# Krea 2: identity edit
1. Load the person's picture on **Reference 1**.
2. **Subject Mask** finds the area to keep (the template asks for face, hair and neck); a painted mask can replace it.
3. Describe the new picture in **Prompt**.

`ref_boost` on Edit Prepare (4 for one reference) sets how strongly the likeness holds. The Krea identity edit LoRA goes on **Edit Lora**.

=== krea_multi
# Krea 2: two references
1. Load one person on **Reference 1** and the other on **Reference 2**.
2. In **Prompt**, write what happens in your own words; "reference 1" and "reference 2" mean the two pictures.

Both references sit `beside` the picture with `crop_to_mask` on and boost 2. `aligned` pastes their own background and limbs into the result.

=== krea_transfer
# Krea 2: transfer between two pictures
1. **Reference 1** is the picture the edit works from; its subject mask marks the area to change.
2. **Reference 2** is the picture that area is pasted into by **Transfer Composite**. Matching framing works best.
3. Describe the change in **Prompt**.

=== anima_t2i
# Anima: text to image
Type tags or a description in **Prompt** and queue. With the writer on, an idea is turned into Anima tags.

=== moss_t2i
# MOSS Image: text to image
Type what you want in **Prompt** and queue.

=== minimax_t2i
# MiniMax H3 Image: text to image
Type what you want in **Prompt** and queue. Long, concrete descriptions work well; quote any lettering.

=== minimax_edit
# MiniMax H3 Image: edit
1. Load the picture to change on **<Picture 1>**.
2. Optional: enable **<Picture 2>** / **<Picture 3>** (or chain more Load Image nodes) for people, clothes or objects.
3. Say in **Prompt** what changes and what each picture gives, by its tag.

**Replacing a whole person** works best typed (`source` raw):
> Replace the man on the left in <Picture 1> with the whole character from <Picture 2>. Take only face, hair, body and clothing from <Picture 2>. Keep the seated pose, hands and head turn of the person replaced, still holding the paper cup in both hands.

Name what is held. The 9B writer tends to copy the reference's own stance, so read **Prompt Inspect** when you use it.

=== minimax_swap
# MiniMax H3 Image: character swap
1. Load the scene on **Source picture**.
2. Load one full-body picture per new character; enable Character 2 and 3 when you need them.
3. On **Who To Replace**, name the people in the source (for example `man`, `woman`) and their position, or paint a mask.
4. Select the multi character swap LoRA on **Swap LoRA** and keep `colour marks`. Without the LoRA choose `words only`.

Character 1 takes the red marks, 2 blue, 3 green. Poses and held objects come from the source picture.

=== krea2
## Settings that work (Krea 2)
Choosing a model on **Model** fills these in.

| Checkpoint | Steps / CFG | Sampler | Refine |
|---|---|---|---|
| Krea 2 Turbo anime | 8 / 1 | euler, simple | 4 at 0.25 |
| Muse by Stable Yogi V4.0 | 16 / 2 | er_sde, beta | 5 at 0.30 |

Start near 1 MP and let the second stage double it. Krea needs its Qwen3-VL text encoder and the Qwen or Krea VAE.

=== anima
## Settings that work (Anima)
Choosing a model on **Model** fills these in.

| Checkpoint | Steps / CFG | Sampler | Refine |
|---|---|---|---|
| AnimaIka v52 | 24 / 3.5 | er_sde, simple | 5 at 0.30 |
| mistoon Anima | 30 / 4.5 | er_sde, simple | 5 at 0.30 |

=== moss_image
## Settings that work (MOSS Image)
| Checkpoint | Steps / CFG | Sampler | Refine |
|---|---|---|---|
| Jib Mix Moss V3 B | 25 / 3 | er_sde, simple | 10 at 0.50 |

MOSS's upscaler is smooth, so its refine needs the higher denoise.

=== minimax_image
## Settings that work (MiniMax H3 Image)
- Model: the pruned INT8 file, or W4A8 INT4 (a few seconds faster, practically the same picture).
- Text encoder: Qwen3-VL 32B MiniMax H3 (nvfp4). VAE: the MiniMax H3 image VAE.
- 6 steps, CFG 1, `lcm` / `simple`. `lcm` is less gritty than `euler`.
- Refine 3 steps at 0.50, or 2 at 0.333. Other values fall between the model's fixed sigma steps and smear.

**Recipes** (top of the list on **Format**; click one):

| Recipe | Result |
|---|---|
| Fast 4 MP | quickest; small background detail smears |
| Two stage 4→16 | keeps the composition, smooth, slightly soft at 100% |
| Direct 16 MP | crispest at 100% |
| Single 8 MP, Direct 20 MP | one pass at that size |
| Two stage 8→16, 8→20, 10→20 | two passes; the first size sets the composition |
| Two stage 16→4 | 16 MP first pass, latent shrunk, refined at 4 MP |
| Sharp 16→4 | one pass, the finished picture shrunk to 4 MP |

On an RTX 5080 the 16 MP recipes take about half a minute once the models are loaded. Very small text, faces and patterns stay soft: the image VAE works on 16-pixel cells.

=== image_common
## Everyday controls
- **Format**: pick a size in the list at the bottom, or set `aspect` and `megapixels`; `closest to input` follows the reference's shape. `divisible_by` (default 32) rounds width and height; use 16 to keep 1280×720 exact.
- **Sampling Settings**: `second stage` turns **Latent Upscale** and **Refine** on or off. **Compare** shows before and after.
- **Decode**: `output_scale` below 1 shrinks the finished picture.

=== h3_t2v
# MiniMax H3: text to video
Describe the clip in **Prompt**: who, where, what happens in order, camera and sound.

=== h3_i2v
# MiniMax H3: from a first frame
Load the **First Frame**, then describe what happens next. `frame_fit` takes the video's shape from the frame.

=== h3_l2v
# MiniMax H3: toward a last frame
Load the **Last Frame**, then describe what leads up to it.

=== h3_fl2v
# MiniMax H3: between two frames
Load the **First Frame** and **Last Frame**, then describe the way from one to the other.

=== h3_ref2v
# MiniMax H3: from references
Add pictures, videos and voices on the **Reference Board**, name them, and refer to those names in **Prompt**. A scene picture competes with the people for the position; describing the place in words is safer.

=== h3_continue
# MiniMax H3: continue a video
Load the **Source Video** and describe what happens after it. **Join** puts the old and new part together.

=== h3_multipart
## Long videos in parts
- **Parts**: one card per part with length, seed and what happens. `story` holds what stays true throughout.
- **Sequence**: give a `run_name` and finished parts are kept; changing a part renders it and the ones after it again.
- Switch `review` on to approve or retake each part.
- Leave **Continuity** `anchor_color` off when the light or place changes on purpose.

=== h3_director
# MiniMax H3: long videos on the Director
1. Pick the mode at the top: `t2v` text only, `ref2v` from references, `i2v` / `fl2v` / `l2v` from the pictures on the board (first, then last), `continue` after a video.
2. **References** (`ref2v`, `continue`): add pictures, videos and voices, name them, and use those names in the text. A scene picture competes with the people for the position; describing the place in words is safer.
3. **Story** holds what stays true. **Parts** has one card per part: length, seed and what happens. A part carries on from the one before as one shot; tick `new scene` on its card to cut to somewhere else.
4. Give it a run name (**New run name**) and finished parts are kept; changing a part renders it and the ones after it again.
5. Tick `ask me after each part` to approve or retake each one.

Size, sampling, second pass, how parts join, writer and speed are in the folding sections on the right. Parts join with a straight cut at the end of the replayed second. The long video template has `anchor color` on against colour drift; switch it off when the light changes on purpose within a scene.

=== director_common
## Writer, prompts and LoRAs
- `parts are` under **Prompt and sound**: `raw` uses your words as they are; `idea` and `action` are written by the local writer. A part card can differ.
- Writer used most: Qwen3.8-9B **Distill** Heretic GGUF (vision), temperature 0.6, top_p 0.95, top_k 20.
- **LoRA Stack**: the `▸2` button gives a LoRA its own switch and strength for the second pass.
- **Presets** saves and restores this workflow's settings; **Run Inspect** lists what ran.

=== h3
## Settings that work (MiniMax H3)
Choosing a checkpoint on **Video Model** fills these in.

| Checkpoint | Steps | Sampler | Shift video / audio | Second pass |
|---|---|---|---|---|
| PRISM | 8, CFG 1 | euler, beta57 | 0 / 0 | er_sde, 3 steps, start sigma 0.9035 |
| Eros Max 8-step Turbo | 8, CFG 1 | lcm, simple | 12 / 3 | lcm, 3 steps; use 10% sparse attention on **Performance** |
| DaSiWa Turbo | 8, CFG 1 | euler, simple | 10 / 4 | euler, 3 steps |

- Start at 0.5 MP, 16:9. The latent upscale doubles the pixels, then RIFE doubles the frame rate. Each stage has a switch.
- Check the first pass on **First Pass Preview** before paying for the second.
- Use 9:16 for upright action and 16:9 for wide action; square frames can duplicate people.
- **Experimental Speedup** (Sol attention) is faster and changes the result; bypass it to compare.

=== common
## Writer, prompts and LoRAs
- `source` on **Prompt**: `raw` uses your words as they are; `idea`, `Idea Advanced` and `action` are written by the local writer.
- Writer used most: Qwen3.8-9B **Distill** Heretic GGUF (vision), temperature 0.6, top_p 0.95, top_k 20.
- **Prompt Inspect** shows exactly what is encoded.
- **LoRA Stack**: the `▸2` button gives a LoRA its own switch and strength for the second pass. Leave the `model` input of Encode, Sample and Refine unconnected so the stack applies.
- **Presets** saves and restores this workflow's settings; **Run Inspect** lists what ran.
