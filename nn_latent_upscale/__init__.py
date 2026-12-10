"""Universal NN latent upscaler, vendored from DenRakEiw/WAN_NN_Latent_Upscale (MIT).

A verbatim copy of the upstream code (based on Ttl's ComfyUi_NNLatentUpscale) with the
weights bundled in models/. This wrapper keeps one cached instance and exposes a plain
function for Latent Upscale's "NN" method.
"""
from .nn_upscale import UniversalNNLatentUpscale

_instance = None


def upscale(latent: dict, version: str, factor: float) -> dict:
    global _instance
    if _instance is None:
        _instance = UniversalNNLatentUpscale()
    (result,) = _instance.upscale(latent, version, factor)
    return result
