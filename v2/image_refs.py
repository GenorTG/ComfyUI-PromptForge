"""Image-edit references: ordered pictures with names and descriptions, optional SAM3 focus per picture,
and one shared mask refinement. Krea 2 takes the first two pictures and their masks through its own
Edit Prepare; MOSS Image and MiniMax H3 Image read every picture from the pipe."""
import json
import math

import torch
import comfy.model_management
from comfy_api.latest import io

from .contracts import schema as nodes_schema, PIPE, ensure_pipe, evolve
from . import focus, masking, media
from .h3 import grown

Pipe = io.Custom(PIPE)
# a changed reference changes the conditioning, the latent and the Krea source latents alike
DIRTY = ("positive", "negative", "latent", "images", "audio", "video", "first_pass_audio",
         "krea_source_latents", "krea_references", "krea_text_references", "krea_masks")
MASK_MODES = ["no mask", "mask only", "crop to mask"]


def parse(items):
    try:
        data = json.loads(items or "[]")
    except ValueError as exc:
        raise ValueError("Reference list is not valid JSON.") from exc
    if not isinstance(data, list):
        raise ValueError("Reference list must be a list.")
    return [item for item in data if isinstance(item, dict)]


def sockets(group):
    """Autogrow values in socket order."""
    return [group[key] for key in sorted(group, key=lambda key: int(key.rsplit("_", 1)[1]))] if group else []


def at(values, index):
    return values[index] if len(values) > index else None


def refined(mask, grow=0, feather=0, fill=False, clear=False, min_fraction=0.005):
    """A mask with the islands dropped, the holes closed, then grown and feathered."""
    value = mask.reshape(-1, *mask.shape[-2:]).float()
    if clear:
        value = masking.clear_disconnected(value, min_fraction)
    if fill:
        value = masking.fill_holes(value)
    if grow or feather:
        value = media.MaskPrepare.execute(value, False, int(grow), int(feather)).args[0]
    return value.clamp(0, 1)


def finish_frame(pipe, images):
    """Format ran before the pictures existed: size the edit to the first picture now, latent included."""
    fmt = pipe["settings"].get("format") or {}
    if not fmt.get("frame_pending") or not images:
        return pipe
    from . import image as image_stage
    base = images[0]
    height, width = base.shape[1:3]
    ratio = max(width, height) / min(width, height)
    aspect = min(image_stage.ASPECTS, key=lambda name: abs(math.log(image_stage.ASPECTS[name] / ratio)))
    orientation = "portrait" if height > width else "landscape"
    megapixels = float(fmt.get("megapixels") or 1.0) or 1.0
    value = image_stage.ASPECTS[aspect] if orientation == "landscape" else 1 / image_stage.ASPECTS[aspect]
    w = math.sqrt(megapixels * 1_000_000 * value)
    h = math.sqrt(megapixels * 1_000_000 / value)
    step = max(int(fmt.get("divisible_by") or 32), 8)
    w, h = int(image_stage.snap(w, step)), int(image_stage.snap(h, step))
    settings = {**fmt, "aspect": aspect, "orientation": orientation, "width": w, "height": h}
    settings.pop("frame_pending", None)
    result = evolve(pipe, section="format", settings=settings, invalidate=("positive", "negative", "latent", "images"))
    model_obj = pipe["artifacts"].get("model")
    if model_obj is not None:
        latent_format = model_obj.model.latent_format
        latent_ratio = latent_format.spacial_downscale_ratio
        shape = [int(fmt.get("batch_size") or 1), latent_format.latent_channels, h // latent_ratio, w // latent_ratio]
        latent = {"samples": torch.zeros(shape, device=comfy.model_management.intermediate_device(),
                                         dtype=comfy.model_management.intermediate_dtype()),
                  "downscale_ratio_spacial": latent_ratio}
        result = evolve(result, artifacts={"latent": latent})
    print(f"[Samurai Forge] edit frame follows the base picture: {w}x{h} ({aspect}, {orientation})", flush=True)
    return result


class ImageReferences(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return nodes_schema("IMAGE", "REFERENCES", "Image References",
            description="Pictures for an image edit, in order, each with a name and a description: one for a single edit, two for Krea 2 "
                        "multi-reference, more for MOSS Image and MiniMax H3 Image. Focus (SAM3) and the mask settings are optional; "
                        "the pictures and their descriptions also go into the pipe, so the writer and the encoder see them.",
            inputs=[Pipe.Input("pipe", optional=True),
                    io.String.Input("items", default="[]", multiline=True),
                    grown(io.Image, "extra_images"),
                    io.Combo.Input("mask_mode", options=MASK_MODES, default="no mask",
                                  tooltip="no mask: the pictures go through untouched. mask only: the masks are refined and offered on the mask outputs. "
                                          "crop to mask: each picture is cut to its mask's box as well."),
                    io.Float.Input("crop_padding", default=0.15, min=0.0, max=2.0, step=0.05, tooltip="Margin kept around the mask when cropping, as a share of its size."),
                    io.Int.Input("mask_grow", default=0, min=-128, max=128, tooltip="Widen (or shrink, below 0) the mask, in pixels."),
                    io.Int.Input("mask_feather", default=0, min=0, max=128, tooltip="Soften the mask edge, in pixels."),
                    io.Boolean.Input("fill_holes", default=False, tooltip="Close the holes inside a mask."),
                    io.Boolean.Input("clear_disconnected", default=False, tooltip="Drop small separate islands of a mask."),
                    io.Float.Input("min_island", default=0.5, min=0.0, max=50.0, step=0.1,
                                   tooltip="Clear disconnected: islands below this share of the picture (percent) are dropped; the largest island always stays."),
                    io.Combo.Input("sam3_checkpoint", options=focus.checkpoints(), default="auto", optional=True, tooltip="Used by pictures whose Focus is on.")],
            outputs=[Pipe.Output(), io.Image.Output("image"), io.Image.Output("image_b"), io.Image.Output("image_c"), io.Image.Output("image_d"),
                     io.Mask.Output("mask"), io.Mask.Output("mask_b"), io.Mask.Output("mask_c"), io.Mask.Output("mask_d")])

    @classmethod
    def validate_inputs(cls, **kwargs):
        # a saved SAM3 checkpoint or picture may be gone when an old workflow runs again
        return True

    @classmethod
    def fingerprint_inputs(cls, items="[]", **kwargs):
        stamps = []
        for item in parse(items):
            try:
                stamps.append(media.changed(item.get("file", "")))
            except ValueError:
                stamps.append("missing")
        return "|".join(stamps)

    @classmethod
    def execute(cls, pipe=None, items="[]", extra_images=None, mask_mode="no mask", crop_padding=0.15, mask_grow=0, mask_feather=0,
                fill_holes=False, clear_disconnected=False, min_island=0.5, sam3_checkpoint="auto"):
        pipe = ensure_pipe(pipe)
        if pipe["family"] == "minimax_h3":
            raise ValueError("Image References is for image models; the H3 video path uses the Reference Manager.")
        entries, loaded = [], {}
        listed = [item for item in parse(items) if item.get("enabled") is not False and str(item.get("slot") or "") != "none"]
        # a row can be parked in "none" while still loaded: ten pictures in the list, one or two in the run
        slots = [str(item.get("slot") or "") for item in listed]
        ordered = listed
        if any(slot in ("a", "b") for slot in slots):
            ordered = [item for slot in ("a", "b") for item in listed if str(item.get("slot") or "") == slot]
        for item in ordered:
            file = item.get("file") or ""
            if not file:
                raise ValueError("Every reference needs a file.")
            result = media.LoadImage.execute(pipe=pipe, filename=file, role="reference", index=len(entries) + 1, enabled=True,
                                             description=item.get("description", ""), sam3_checkpoint=sam3_checkpoint, loaded=loaded,
                                             **{name: item[name] for name in focus.DEFAULTS if name in item}).args
            pipe = result[0]
            entries.append({"image": result[1], "mask": result[2], "name": item.get("name") or "", "description": item.get("description", ""),
                            "slot": str(item.get("slot") or ""),
                            **{key: item[key] for key in ("mask_mode", "crop_padding", "mask_grow", "mask_feather",
                                                          "fill_holes", "clear_disconnected", "min_island") if key in item}})
        for batch in sockets(extra_images):
            for index in range(batch.shape[0]):
                frame = batch[index:index + 1]
                entries.append({"image": frame, "mask": torch.zeros(frame.shape[:3], device=frame.device), "name": "", "description": ""})
        descriptions = []
        for number, entry in enumerate(entries, 1):
            entry["name"] = entry["name"] or f"image {number}"
            descriptions.append({"name": entry["name"], "kind": "image", "description": entry["description"], "index": number,
                                 "slot": str(entry.get("slot") or "")})
            if mask_mode == "no mask" or entry["mask"] is None:
                entry["mask"] = None
                continue
            # a row may carry its own mask handling; the node values are the defaults
            mode = str(entry.get("mask_mode") or mask_mode)
            grow = entry.get("mask_grow", mask_grow)
            feather = entry.get("mask_feather", mask_feather)
            fill = entry.get("fill_holes", fill_holes)
            clear = entry.get("clear_disconnected", clear_disconnected)
            island = float(entry.get("min_island", min_island))
            if mode == "no mask":
                entry["mask"] = None
                continue
            mask = refined(entry["mask"], int(grow), int(feather), bool(fill), bool(clear), island / 100)
            if mode == "crop to mask" and (mask > .5).any():
                entry["image"], mask = focus.compose(entry["image"], mask, "keep", True, float(entry.get("crop_padding", crop_padding)))
            entry["mask"] = mask
        images = [entry["image"] for entry in entries]
        masks = [entry["mask"] for entry in entries]
        pipe = finish_frame(pipe, images)
        refs = dict(pipe["settings"].get("references", {}), selected_names=[entry["name"] for entry in entries], descriptions=descriptions)
        out = evolve(pipe, section="references", settings=refs, invalidate=DIRTY,
                     artifacts={"reference_images": images, "reference_masks": masks})
        return io.NodeOutput(out, at(images, 0), at(images, 1), at(images, 2), at(images, 3),
                             at(masks, 0), at(masks, 1), at(masks, 2), at(masks, 3))


NODES = [ImageReferences]
NODE_CLASS_MAPPINGS = {node.define_schema().node_id: node for node in NODES}
NODE_DISPLAY_NAME_MAPPINGS = {node.define_schema().node_id: node.define_schema().display_name for node in NODES}
