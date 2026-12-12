"""Freeze of the 1.30 node set.

Every node registered here is legacy: same behaviour, but the all-in-one names and configs are
replaced by per-family nodes. Workflow compatibility is kept (class keys never change), so this
module only decorates the display names and descriptions, at import time. See LEGACY.md.
"""

LEGACY = {
    "SAMURAI_Model": "the per-family model node",
    "SAMURAI_PromptEnhancer": "the per-family enhancer node",
    "SAMURAI_ConfigFinder": "the per-family settings report",
    "SAMURAI_TextEncode": "the per-family encode node",
    "SAMURAI_MossEditEncode": "Samurai Forge MOSS Image Encode (new)",
    "SAMURAI_KreaEditEncode": "Samurai Forge Krea 2 Edit Encode (new)",
    "SAMURAI_PromptLibrary": "Samurai Forge Prompt Library (new key)",
    "SAMURAI_EditLora": "the per-family edit LoRA node",
    "SAMURAI_KreaNAG": "the Krea 2 sampler",
    "SAMURAI_KreaEditModelPatch": "Samurai Forge Krea 2 Edit (new)",
    "SAMURAI_SkipLayerGuidance": "the per-family sampler",
    "SAMURAI_Loader": "the per-family loader",
    "SAMURAI_LoraLoader": "the per-family LoRA loader",
    "SAMURAI_EmptyLatent": "the per-family latent node",
    "SAMURAI_Sampler": "the per-family sampler",
    "SAMURAI_VAEDecode": "the per-family decoder",
    "SAMURAI_ImageScale": "Samurai Forge Image Scale (new key)",
    "SAMURAI_LoadImage": "Samurai Forge Load Image (new key)",
    "SAMURAI_LoadVideo": "Samurai Forge Load Video (new key)",
    "SAMURAI_LoadAudio": "Samurai Forge Load Audio (new key)",
    "SAMURAI_SaveImage": "Samurai Forge Save Image (new key)",
    "SAMURAI_SaveVideo": "Samurai Forge MiniMax H3 Save Video (new)",
    "SAMURAI_FrameInterpolate": "Samurai Forge Frame Interpolate (new key)",
    "SAMURAI_PreviewOverride": "Samurai Forge Preview Override (new key)",
    "SAMURAI_QuantizeModel": "Samurai Forge Quantize Model (new key)",
    "SAMURAI_QuantizeTextEncoder": "Samurai Forge Quantize Text Encoder (new key)",
    "SAMURAI_MiniMaxDecode": "Samurai Forge MiniMax H3 Decode (new)",
    "SAMURAI_H3Generate": "Samurai Forge MiniMax H3 Generate (new)",
    "SAMURAI_H3Modes": "Samurai Forge MiniMax H3 Generate (new)",
    "SAMURAI_H3Idea": "Samurai Forge MiniMax H3 Prompt (new)",
    "SAMURAI_H3Action": "Samurai Forge MiniMax H3 Action (new)",
    "SAMURAI_H3Writer": "Samurai Forge MiniMax H3 Prompt (new)",
    "SAMURAI_H3Parts": "Samurai Forge MiniMax H3 Parts (new)",
    "SAMURAI_H3References": "Samurai Forge MiniMax H3 References (new)",
    "SAMURAI_H3ContinueFrom": "Samurai Forge MiniMax H3 Continue (new)",
    "SAMURAI_H3Format": "Samurai Forge MiniMax H3 Format (new)",
    "SAMURAI_H3Continuity": "Samurai Forge MiniMax H3 Joins (new)",
    "SAMURAI_H3Sampling": "Samurai Forge MiniMax H3 Sampler (new)",
    "SAMURAI_H3SecondStage": "Samurai Forge MiniMax H3 Upscale (new)",
    "SAMURAI_H3Preview": "Samurai Forge MiniMax H3 Preview (new)",
    "SAMURAI_H3Performance": "Samurai Forge MiniMax H3 Speed (new)",
}


def mark(class_mappings, display_names):
    """Prefix every legacy node, so the picker shows the old set apart from the new one."""
    for key, replacement in LEGACY.items():
        name = display_names.get(key)
        if name:
            display_names[key] = name.replace("Samurai Forge ", "Samurai Forge Legacy · ")
        node = class_mappings.get(key)
        if node is not None:
            old = getattr(node, "DESCRIPTION", "") or ""
            node.DESCRIPTION = f"Legacy node, replaced by {replacement}." + (f" {old}" if old else "")
    return class_mappings, display_names
