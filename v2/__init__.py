"""V2 nodes are registered separately from the frozen legacy keys."""
from . import shared, live, media, refs, masking, performance, image, upscale, swap, krea, prompting, h3, h3_director, browser, resources, action_node, lorebook, lorebook_sync, prompt_store, model_profiles, writer_presets, image_refs, writer_reference, auto_loras  # noqa: F401  (these two only register routes)

MODULES = (shared, media, refs, masking, performance, image, upscale, swap, krea, prompting, h3, h3_director, browser, resources, action_node, lorebook, lorebook_sync, prompt_store, image_refs, writer_reference)
NODE_CLASS_MAPPINGS = {key: value for module in MODULES for key, value in module.NODE_CLASS_MAPPINGS.items()}
NODE_DISPLAY_NAME_MAPPINGS = {key: value for module in MODULES for key, value in module.NODE_DISPLAY_NAME_MAPPINGS.items()}
