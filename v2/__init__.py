"""V2 nodes are registered separately from the frozen legacy keys."""
from . import shared, media, refs, masking, performance, image, upscale, swap, krea, prompting, h3, h3_director, browser, resources, action_node, lorebook, lorebook_sync, model_profiles, writer_presets  # noqa: F401  (these two only register routes)

MODULES = (shared, media, refs, masking, performance, image, upscale, swap, krea, prompting, h3, h3_director, browser, resources, action_node, lorebook, lorebook_sync)
NODE_CLASS_MAPPINGS = {key: value for module in MODULES for key, value in module.NODE_CLASS_MAPPINGS.items()}
NODE_DISPLAY_NAME_MAPPINGS = {key: value for module in MODULES for key, value in module.NODE_DISPLAY_NAME_MAPPINGS.items()}
