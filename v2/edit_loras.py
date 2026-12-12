"""The edit LoRAs an edit mode cannot run without, and where to get them on a fresh install.

Only LoRAs the modes *require* live here. Anything optional (anatomy, style, detail) stays the user's own choice and is
never auto-added. A missing file is fetched from HuggingFace into the lora folder under the name the stack expects.
"""
from pathlib import Path

import folder_paths

# the name the stack uses -> (HuggingFace repo, file in that repo, folder inside models/loras)
REQUIRED = {
    "Krea 2/tool/krea2_identity_edit_v2.safetensors": ("conradlocke/krea2-identity-edit", "krea2_identity_edit_v2.safetensors", "Krea 2/tool"),
    "Krea 2/tool/krea2_general_edit_v2.safetensors": ("conradlocke/krea2-identity-edit", "krea2_general_edit_v2.safetensors", "Krea 2/tool"),
    "MOSS Image/tool/moss_image_edit_lora_rank_64_bf16.safetensors": ("PedroMarinhoDev/Moss-Image-Edit-ComfyUI", "moss_image_edit_lora_bf16.safetensors", "MOSS Image/tool"),
}
# what each edit mode needs to exist at all
MODE_LORAS = {
    "krea2": {"in-place": ("Krea 2/tool/krea2_general_edit_v2.safetensors",),
              "add object": ("Krea 2/tool/krea2_general_edit_v2.safetensors",),
              "remove object": ("Krea 2/tool/krea2_general_edit_v2.safetensors",),
              "swap background": ("Krea 2/tool/krea2_general_edit_v2.safetensors",),
              "restyle": ("Krea 2/tool/krea2_general_edit_v2.safetensors",),
              "person into scene": ("Krea 2/tool/krea2_identity_edit_v2.safetensors",),
              "two people": ("Krea 2/tool/krea2_identity_edit_v2.safetensors",),
              "two references": ("Krea 2/tool/krea2_general_edit_v2.safetensors",)},
    "moss_image": {"in-place": ("MOSS Image/tool/moss_image_edit_lora_rank_64_bf16.safetensors",)},
}


def lora_for(family, mode, wanted=""):
    """The single LoRA to run: the family's edit LoRAs, picked by `wanted` when one is asked for."""
    folder = {"krea2": "Krea 2/tool/", "moss_image": "MOSS Image/tool/"}.get(family, "")
    family_loras = tuple(name for name in REQUIRED if folder and name.startswith(folder))
    names = needed(family, mode) or family_loras
    if wanted == "identity":
        names = tuple(name for name in family_loras if "identity" in name.lower()) or names
    elif wanted == "general":
        names = tuple(name for name in family_loras if "general" in name.lower()) or names
    return names[0] if names else ""


def needed(family, mode):
    return MODE_LORAS.get(family, {}).get(mode, ())


def missing(family, mode):
    return [name for name in needed(family, mode) if folder_paths.get_full_path("loras", name) is None]


def ensure(family, mode):
    """Make sure every LoRA this mode needs is on disk; returns the names that could not be fetched."""
    broken = []
    for name in missing(family, mode):
        repo, filename, subfolder = REQUIRED[name]
        target = Path(folder_paths.get_folder_paths("loras")[0]) / subfolder
        target.mkdir(parents=True, exist_ok=True)
        try:
            from huggingface_hub import hf_hub_download
            print(f"[Samurai Forge] the edit mode needs {name}; fetching it from HuggingFace ({repo}).", flush=True)
            hf_hub_download(repo_id=repo, filename=filename, local_dir=target)
        except Exception as error:
            print(f"[Samurai Forge] could not fetch {name}: {error}", flush=True)
            broken.append(name)
            continue
        folder_paths.cache_helper.clear()
        if folder_paths.get_full_path("loras", name) is None:
            broken.append(name)
    return broken
