"""PromptForge Two-Stage Sampler: hand the generation between two models mid-denoise.

Adapted from Auryg's Krea-2-Two-Stage-Sampler (MIT): stage 1 runs its own model over
the first slice of the schedule and stops at a boundary sigma; stage 2 continues from
exactly that sigma on its own schedule. The handoff is sigma-locked, so no noise is
re-injected and the denoise reads as one continuous run. An optional final size resizes
between the stages instead, and stage 2 then starts from fresh noise at the boundary
sigma, which is how the low-res stage 1 / high-res stage 2 dual-resolution trick works.

0% handoff = stage 2 only, 100% = stage 1 only. In between, the percent is stage 1's
share of its own step count.
"""
import torch

import comfy.model_management
import comfy.sample
import comfy.samplers
import comfy.utils
import latent_preview
import nodes

UPSAMPLERS = ["nearest-exact", "bilinear", "area", "bicubic", "bislerp"]


def _sigma_schedule(model, steps, sampler_name, scheduler):
    ks = comfy.samplers.KSampler(model, steps=steps, device=getattr(model, "load_device", comfy.model_management.get_torch_device()),
                                 sampler=sampler_name, scheduler=scheduler, denoise=1.0, model_options=model.model_options)
    return ks.sigmas.detach().cpu()


def _handoff_stage(model, steps, sampler_name, scheduler, handoff_percent):
    """Stage 1 only: its full schedule, nothing handed off."""
    sigmas = _sigma_schedule(model, steps, sampler_name, scheduler)
    return sigmas, f"stage1 only, {steps} steps"


def _handoff_pair(stage1_model, stage2_model, stage1_steps, stage2_steps,
                  stage1_sampler, stage1_scheduler, stage2_sampler, stage2_scheduler, handoff_percent):
    """Slice both schedules so they meet exactly at one boundary sigma."""
    stage1 = _sigma_schedule(stage1_model, stage1_steps, stage1_sampler, stage1_scheduler)
    stage2 = _sigma_schedule(stage2_model, stage2_steps, stage2_sampler, stage2_scheduler)

    end = round(stage1_steps * handoff_percent / 100.0)
    end = max(1, min(end, len(stage1) - 2))
    boundary = float(stage1[end])

    candidates = [i for i in range(1, len(stage2) - 1) if float(stage2[i - 1]) > boundary]
    if not candidates:
        raise ValueError("[PromptForge] stage 2's schedule cannot reach the handoff sigma; give stage 2 more steps or a smaller handoff_percent.")
    start = min(candidates, key=lambda i: abs(float(stage2[i]) - boundary))

    stage1_slice = stage1[:end + 1].clone()
    stage2_slice = stage2[start:].clone()
    stage2_slice[0] = boundary
    return stage1_slice, stage2_slice, end, start, boundary


def _sample_stage(model, seed, cfg, sampler_name, scheduler, positive, negative, latent, sigmas, disable_noise):
    samples = comfy.sample.fix_empty_latent_channels(model, latent["samples"], latent.get("downscale_ratio_spacial"), latent.get("downscale_ratio_temporal"))
    if disable_noise:
        noise = torch.zeros(samples.size(), dtype=samples.dtype, device="cpu")
    else:
        noise = comfy.sample.prepare_noise(samples, seed, latent.get("batch_index"))
    callback = latent_preview.prepare_callback(model, len(sigmas) - 1)
    out = comfy.sample.sample(model, noise, len(sigmas) - 1, cfg, sampler_name, scheduler,
                              positive, negative, samples, denoise=1.0, disable_noise=disable_noise,
                              noise_mask=latent.get("noise_mask"), sigmas=sigmas.to(comfy.model_management.get_torch_device()),
                              callback=callback, disable_pbar=not comfy.utils.PROGRESS_BAR_ENABLED, seed=seed)
    out_latent = latent.copy()
    out_latent.pop("downscale_ratio_spacial", None)
    out_latent.pop("downscale_ratio_temporal", None)
    out_latent["samples"] = out
    return out_latent


def _resize_latent(latent, model, final_width, final_height, upscale_method):
    if final_width == 0 and final_height == 0:
        return latent, False
    samples = latent["samples"]
    height, width = samples.shape[-2:]
    downscale = getattr(model.get_model_object("latent_format"), "spacial_downscale_ratio", 8)
    if final_width == 0:
        final_width = max(64, round(width * downscale * final_height / (height * downscale)))
    elif final_height == 0:
        final_height = max(64, round(height * downscale * final_width / (width * downscale)))
    target = (max(1, round(final_width / downscale)), max(1, round(final_height / downscale)))
    if target == (width, height):
        return latent, False
    out = latent.copy()
    out["samples"] = comfy.utils.common_upscale(samples, target[0], target[1], upscale_method, "disabled")
    return out, True


class PROMPTFORGE_TwoStageSampler:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "stage1_model": ("MODEL",),
                "stage2_model": ("MODEL",),
                "positive": ("CONDITIONING",),
                "negative": ("CONDITIONING",),
                "latent_image": ("LATENT",),
                "seed": ("INT", {"default": 0, "min": 0, "max": 2 ** 64 - 1}),
                "handoff_percent": ("FLOAT", {"default": 50.0, "min": 0.0, "max": 100.0, "step": 1.0, "round": 0.01,
                                              "tooltip": "Stage 1's share of the denoise. 0% runs only stage 2, 100% only stage 1."}),
                "stage1_steps": ("INT", {"default": 8, "min": 1, "max": 10000}),
                "stage1_cfg": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 100.0, "step": 0.1, "round": 0.01}),
                "stage1_sampler_name": (comfy.samplers.KSampler.SAMPLERS, {"default": "euler"}),
                "stage1_scheduler": (comfy.samplers.KSampler.SCHEDULERS, {"default": "simple"}),
                "stage2_steps": ("INT", {"default": 8, "min": 1, "max": 10000}),
                "stage2_cfg": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 100.0, "step": 0.1, "round": 0.01}),
                "stage2_sampler_name": (comfy.samplers.KSampler.SAMPLERS, {"default": "euler"}),
                "stage2_scheduler": (comfy.samplers.KSampler.SCHEDULERS, {"default": "simple"}),
                "final_width": ("INT", {"default": 0, "min": 0, "max": nodes.MAX_RESOLUTION, "step": 8,
                                        "tooltip": "Optional final resolution; the latent is resized between the stages and stage 2 starts from fresh noise at the handoff sigma. 0 keeps stage 1's size."}),
                "final_height": ("INT", {"default": 0, "min": 0, "max": nodes.MAX_RESOLUTION, "step": 8}),
            },
            "optional": {
                "upscale_method": (UPSAMPLERS, {"default": "bislerp", "advanced": True}),
                "stage2_positive": ("CONDITIONING", {"tooltip": "Stage 2 positive conditioning; uses positive when unconnected."}),
                "stage2_negative": ("CONDITIONING", {"tooltip": "Stage 2 negative conditioning; uses negative when unconnected."}),
            },
        }

    RETURN_TYPES = ("LATENT", "STRING")
    RETURN_NAMES = ("LATENT", "INFO")
    FUNCTION = "sample"
    CATEGORY = "🔮 PromptForge/Sampling"
    DESCRIPTION = "Runs two models on one denoise: stage 1 to a boundary sigma, stage 2 from exactly that sigma. Dual-resolution via final_width/height."

    def sample(self, stage1_model, stage2_model, positive, negative, latent_image, seed, handoff_percent,
               stage1_steps, stage1_cfg, stage1_sampler_name, stage1_scheduler,
               stage2_steps, stage2_cfg, stage2_sampler_name, stage2_scheduler,
               final_width, final_height, upscale_method="bislerp", stage2_positive=None, stage2_negative=None):
        stage2_positive = positive if stage2_positive is None else stage2_positive
        stage2_negative = negative if stage2_negative is None else stage2_negative
        if handoff_percent >= 100.0:
            sigmas = _sigma_schedule(stage1_model, stage1_steps, stage1_sampler_name, stage1_scheduler)
            out = _sample_stage(stage1_model, seed, stage1_cfg, stage1_sampler_name, stage1_scheduler,
                                positive, negative, latent_image, sigmas, disable_noise=False)
            return out, f"two-stage: stage1 only ({stage1_sampler_name}/{stage1_scheduler}, {stage1_steps} steps, cfg {stage1_cfg:g}), seed {seed}"
        if handoff_percent <= 0.0:
            sigmas = _sigma_schedule(stage2_model, stage2_steps, stage2_sampler_name, stage2_scheduler)
            start, _ = _resize_latent(latent_image, stage2_model, final_width, final_height, upscale_method)
            out = _sample_stage(stage2_model, seed, stage2_cfg, stage2_sampler_name, stage2_scheduler,
                                stage2_positive, stage2_negative, start, sigmas, disable_noise=False)
            return out, f"two-stage: stage2 only ({stage2_sampler_name}/{stage2_scheduler}, {stage2_steps} steps, cfg {stage2_cfg:g}), seed {seed}"

        stage1_sigmas, stage2_sigmas, end, start, boundary = _handoff_pair(
            stage1_model, stage2_model, stage1_steps, stage2_steps,
            stage1_sampler_name, stage1_scheduler, stage2_sampler_name, stage2_scheduler, handoff_percent)
        growing = final_width > 0 or final_height > 0
        stage1_run = stage1_sigmas
        if growing:
            # stage 1 denoises fully, the resize starts stage 2 over from noise at the boundary sigma
            stage1_run = stage1_sigmas.clone()
            stage1_run[-1] = 0.0

        first = _sample_stage(stage1_model, seed, stage1_cfg, stage1_sampler_name, stage1_scheduler,
                              positive, negative, latent_image, stage1_run, disable_noise=False)
        first, resized = _resize_latent(first, stage2_model, final_width, final_height, upscale_method)
        second = _sample_stage(stage2_model, seed if resized else (seed + 1) % (2 ** 64 - 1), stage2_cfg,
                               stage2_sampler_name, stage2_scheduler, stage2_positive, stage2_negative, first,
                               stage2_sigmas, disable_noise=not resized)
        info = (f"two-stage: s1 {stage1_sampler_name}/{stage1_scheduler} {end}/{stage1_steps} steps cfg {stage1_cfg:g}"
                f" -> s2 {stage2_sampler_name}/{stage2_scheduler} from step {start}, boundary sigma {boundary:.4f}, seed {seed}"
                + (", resized + fresh noise" if resized else ", carried noise"))
        return second, info


NODE_CLASS_MAPPINGS = {"PROMPTFORGE_TwoStageSampler": PROMPTFORGE_TwoStageSampler}
NODE_DISPLAY_NAME_MAPPINGS = {"PROMPTFORGE_TwoStageSampler": "PromptForge Two-Stage Sampler"}
