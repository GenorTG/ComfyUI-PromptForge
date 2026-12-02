"""CPU H3 integration fixtures; run in a fresh process with ComfyUI's Python.

python -m unittest discover -s tests -p test_v2_h3.py -v
Real native conditioning is exercised with tiny encoder doubles. Sampling and
VAE decode are replaced only for sequence control-flow tests, not quality claims.
"""
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class H3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("h3_runtime_bootstrap", Path(__file__).parents[1] / "scripts/check_v2_runtime.py")
        bootstrap = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bootstrap)
        cls.runtime = bootstrap.bootstrap()
        cls.h3 = cls.runtime.pack.v2.h3
        cls.contracts = cls.runtime.pack.v2.contracts
        import torch
        cls.torch = torch
        torch.set_num_threads(1)

    @classmethod
    def tearDownClass(cls):
        cls.runtime.loop.close()
        cls.runtime.temporary.cleanup()

    def pipe(self):
        torch = self.torch
        class Clip:
            def tokenize(self, text, **kwargs):
                return text
            def encode_from_tokens_scheduled(self, tokens):
                return [[torch.ones(1, 2, 3), {}]]
        class VideoVae:
            def encode(self, images):
                return torch.zeros(1, 24, 2, images.shape[1] // 16, images.shape[2] // 16)
        audio_vae = SimpleNamespace(audio_sample_rate=48000, encode=lambda wave: torch.zeros(1, 32, 2, 8))
        pipe = self.h3.H3Format.execute(self.contracts.new_pipe("minimax_h3"), width=32, height=32, seconds=.2).args[0]
        return self.contracts.evolve(pipe, section="prompt", settings=dict(source="raw", negative=""), artifacts=dict(
            text="subject_definitions: a tree", clip=Clip(), vae=VideoVae(), audio_vae=audio_vae))

    def decoded(self, pipe, value=0):
        n = pipe["settings"]["format"]["frames"]
        return self.contracts.evolve(pipe, artifacts=dict(images=self.torch.full((n, 32, 32, 3), float(value)),
            audio=dict(waveform=self.torch.full((1, 2, round(n / 24 * 48000)), float(value)), sample_rate=48000)))

    def test_format_native_grid_and_branch_isolation(self):
        base = self.contracts.new_pipe("minimax_h3")
        result = self.h3.H3Format.execute(base, seconds=5, aspect="16:9", megapixels=1, orientation="portrait").args[0]
        fmt = result["settings"]["format"]
        self.assertGreater(fmt["height"], fmt["width"])
        self.assertEqual((fmt["width"] % 32, fmt["height"] % 32, fmt["frames"] % 17), (0, 0, 5))
        self.assertGreaterEqual(fmt["seconds"], 5)
        self.assertEqual(base["settings"], {})
        with self.assertRaisesRegex(ValueError, "family"):
            self.h3.H3Format.execute(self.contracts.new_pipe("krea2"))

    def test_all_six_native_conditioning_modes(self):
        image = self.torch.zeros(1, 32, 32, 3)
        for mode in self.h3.MODES:
            with self.subTest(mode=mode):
                pipe = self.h3.H3References.execute(self.pipe(), mode=mode, first_frame=image,
                    last_frame=image, reference_video=image.repeat(5, 1, 1, 1)).args[0]
                encoded = self.h3.H3Encode.execute(pipe).args[0]
                self.assertTrue(self.contracts.require(encoded, "latent")["samples"].is_nested)
                self.assertNotIn("latent", pipe["artifacts"])

    def test_encode_requires_valid_writer_for_enhanced_sources(self):
        for source in ("idea", "action"):
            for status in (None, "raw", "failed"):
                with self.subTest(source=source, status=status):
                    pipe = self.contracts.evolve(self.pipe(), section="prompt", settings={"source": source},
                        artifacts={"writer": {"status": status}})
                    with patch.object(self.h3.core.MiniMaxH3ImageToVideo, "execute") as encode:
                        with self.assertRaisesRegex(ValueError, "prompt writer successfully"):
                            self.h3.H3Encode.execute(pipe)
                        encode.assert_not_called()
            valid = self.contracts.evolve(pipe, artifacts={"writer": {"status": "valid"}})
            self.assertIn("positive", self.h3.H3Encode.execute(valid).args[0]["artifacts"])
        raw = self.contracts.evolve(self.pipe(), artifacts={"writer": {"status": "failed"}})
        self.assertIn("positive", self.h3.H3Encode.execute(raw).args[0]["artifacts"])

    def test_join_removes_overlap_and_crossfades_audio_on_same_clock(self):
        left = self.decoded(self.pipe(), 0)
        right = self.decoded(self.pipe(), 1)
        for transition in ("cut", "crossfade"):
            joined = self.h3.H3Join.execute(right, previous=left, overlap_frames=2, transition=transition, match_levels=False).args[0]
            self.assertEqual(joined["artifacts"]["images"].shape[0], 8)
            self.assertEqual(joined["artifacts"]["audio"]["waveform"].shape[-1], 16000)
            self.assertEqual(left["artifacts"]["images"].shape[0], 5)
            if transition == "crossfade":
                self.assertEqual(joined["artifacts"]["images"][3, 0, 0, 0].item(), 0)
                self.assertEqual(joined["artifacts"]["images"][4, 0, 0, 0].item(), 1)

    def test_join_source_resamples_video_and_supplies_silence(self):
        pipe = self.contracts.evolve(self.decoded(self.pipe()), artifacts=dict(
            continue_video=self.torch.zeros(30, 32, 32, 3), continue_fps=30))
        result = self.h3.H3Join.execute(pipe, use_source=True).args[0]
        self.assertEqual(result["artifacts"]["images"].shape[0], 29)
        self.assertEqual(result["artifacts"]["audio"]["waveform"].shape[-1], 58000)

    def test_sequence_limit_resume_raw_writer_bypass_and_changed_plan_rejection(self):
        pipe = self.h3.H3SamplingSettings.execute(self.pipe()).args[0]
        pipe = self.h3.H3Parts.execute(pipe, '[{"text":"First tree","seconds":0.2},{"text":"Second tree","seconds":0.2}]').args[0]
        with patch.object(self.h3, "sample", side_effect=lambda p, **kw: p), patch.object(self.h3, "decode", side_effect=lambda p, **kw: self.decoded(p)), patch.object(self.runtime.pack.v2.h3_sequence.H3PromptWriter, "execute", side_effect=AssertionError("raw writer ran")):
            first = self.h3.H3Sequence.execute(pipe, max_parts=1).args[0]
            second = self.h3.H3Sequence.execute(pipe, resume=first).args[0]
        self.assertEqual(second["artifacts"]["writer"]["status"], "raw")
        self.assertTrue(all(part["artifacts"]["writer"]["status"] == "raw" for part in second["artifacts"]["sequence_parts"]))
        self.assertEqual(second["artifacts"]["sequence_next"], 2)
        self.assertEqual(len(second["artifacts"]["sequence_parts"]), 2)
        self.assertEqual(second["settings"]["sampling"], pipe["settings"]["sampling"])
        changed = self.h3.H3Parts.execute(pipe, '[{"text":"Different tree"}]').args[0]
        with self.assertRaisesRegex(ValueError, "Resume"):
            self.h3.H3Sequence.execute(changed, resume=first)

    def test_sequence_upscale_runs_the_refine_pass_for_every_part(self):
        from comfy_api.latest import io
        base = self.h3.H3SamplingSettings.execute(self.pipe(), seed=10).args[0]
        base = self.h3.H3Parts.execute(base, '[{"text":"First tree","seconds":0.2},{"text":"Second tree","seconds":0.2}]').args[0]
        for enabled, expected in ((False, [(10, None), (11, None)]), (True, [(10, None), (17, .9035), (11, None), (18, .9035)])):
            with self.subTest(enabled=enabled):
                pipe = self.h3.H3UpscaleSettings.execute(base, upscale_model="m", enabled=enabled).args[0]
                calls = []
                def sample(p, **kwargs):
                    calls.append((kwargs["seed"], kwargs.get("start_sigma")))
                    return p
                with patch.object(self.h3, "sample", side_effect=sample), patch.object(self.h3, "decode", side_effect=lambda p, **kw: self.decoded(p)), patch.object(self.h3.H3LatentUpscale, "execute", side_effect=lambda p: io.NodeOutput(p)) as upscale:
                    self.h3.H3Sequence.execute(pipe)
                self.assertEqual(calls, expected)
                self.assertEqual(upscale.call_count, 2 if enabled else 0)

    def test_memory_guard_counts_tokens_and_adds_chunks_only_while_they_help(self):
        torch = self.torch
        h3 = self.h3
        latent = {"samples": SimpleNamespace(tensors=[torch.zeros(1, 24, 37, 48, 86), torch.zeros(1, 32, 2, 100)])}
        positive = [[torch.zeros(1, 1500, 8), {}]]
        self.assertEqual(h3.packed_tokens(latent, positive), 37 * 24 * 43 + 100 + 1500)
        block = SimpleNamespace(attn=SimpleNamespace(out_proj=SimpleNamespace(out_features=5376, in_features=7168)),
                                mlp=SimpleNamespace(fc2=SimpleNamespace(in_features=14336)))
        model = SimpleNamespace(get_model_object=lambda name: SimpleNamespace(blocks=[block]))
        with patch.object(h3.comfy.model_management, "get_total_memory", return_value=16 * 2**30), patch.object(h3.comfy.model_management, "get_torch_device", return_value="cpu"):
            self.assertEqual(h3.fit_memory(model, 20000, 1)[:2], (1, False))
            # a long clip needs the feed-forward split first; past the point where attention is the peak, attention is split
            chunks, split, estimate, budget = h3.fit_memory(model, 110000, 1)
            self.assertEqual((chunks, split), (2, False))
            chunks, split, estimate, budget = h3.fit_memory(model, 150000, 1)
            self.assertTrue(split)
            self.assertLessEqual(estimate, budget)
            self.assertEqual(h3.fit_memory(model, 110000, 4)[0], 4)

    def test_sequence_idea_action_writer_context_and_lazy_dependency(self):
        from comfy_api.latest import io
        pipe = self.h3.H3SamplingSettings.execute(self.pipe()).args[0]
        pipe = self.h3.H3Parts.execute(pipe, '[{"source":"idea","text":"First tree","seconds":0.2},{"source":"action","text":"Tree sways","seconds":0.2}]').args[0]
        self.assertFalse(any(getattr(item, "lazy", False) for item in self.h3.H3Sequence.define_schema().inputs))
        seen = []
        def writer(p, **kwargs):
            seen.append(p)
            return io.NodeOutput(self.contracts.evolve(p, artifacts=dict(text="subject_definitions: written tree", writer={"status": "valid"})))
        with patch.object(self.h3, "sample", side_effect=lambda p, **kw: p), patch.object(self.h3, "decode", side_effect=lambda p, **kw: self.decoded(p)), patch.object(self.runtime.pack.v2.h3_sequence.H3PromptWriter, "execute", side_effect=writer):
            result = self.h3.H3Sequence.execute(pipe, writer_model={"local": True}).args[0]
        self.assertEqual(len(seen), 2)
        self.assertEqual(seen[1]["settings"]["references"]["mode"], "i2v")
        self.assertIn("first_frame", seen[1]["artifacts"])
        self.assertNotIn("reference_audio", seen[1]["artifacts"])
        self.assertIn("The video so far ended with", seen[1]["settings"]["prompt"]["text"])
        self.assertEqual(result["artifacts"]["sequence_next"], 2)

    def long_pipe(self, parts, mode=None, **continuity):
        pipe = self.h3.H3SamplingSettings.execute(self.pipe(), seed=10).args[0]
        if mode:
            image = self.torch.zeros(1, 32, 32, 3)
            pipe = self.h3.H3References.execute(pipe, mode=mode, first_frame=image if mode != "ref2v" else None,
                last_frame=image + 1 if mode in ("l2v", "fl2v") else None,
                reference_images={"item_0": image} if mode == "ref2v" else None).args[0]
        pipe = self.h3.H3Continuity.execute(pipe, **continuity).args[0]
        import json
        return self.h3.H3Parts.execute(pipe, json.dumps(parts)).args[0]

    def sequence(self, pipe, **kwargs):
        """Runs Sequence with sampling and decoding replaced: (output, seeds sampled, encoded pipes)."""
        seeds, encoded = [], []
        real = self.h3.encode
        def sample(p, **settings):
            seeds.append(settings["seed"])
            return p
        def encode(p):
            result = real(p)
            encoded.append(result)
            return result
        with patch.object(self.h3, "sample", side_effect=sample), patch.object(self.h3, "encode", side_effect=encode), \
                patch.object(self.h3, "decode", side_effect=lambda p, **kw: self.decoded(p, .5)):
            return self.h3.H3Sequence.execute(pipe, **kwargs), seeds, encoded

    def test_saved_takes_resume_and_only_changed_parts_render_again(self):
        parts = [{"text": f"part {n}", "seconds": 1} for n in range(3)]
        pipe = self.long_pipe(parts)
        first, seeds, _ = self.sequence(pipe, run_name="resume", max_parts=2)
        self.assertEqual(seeds, [10, 11])
        self.assertIn("queue again", first.args[3])
        rest, seeds, _ = self.sequence(pipe, run_name="resume")
        self.assertEqual(seeds, [12])
        # a new global seed keeps every saved take
        reseeded = self.h3.H3SamplingSettings.execute(pipe, seed=99).args[0]
        again, seeds, _ = self.sequence(reseeded, run_name="resume")
        self.assertEqual(seeds, [])
        self.assertEqual(again.args[1].shape, rest.args[1].shape)
        self.assertIn("seed 10", again.args[3])
        # part 2 changed: it and what continues from it render; changing back finds the old takes
        changed = self.long_pipe([parts[0], {**parts[1], "seed": "7"}, parts[2]])
        self.assertEqual(self.sequence(changed, run_name="resume")[1], [7, 12])
        self.assertEqual(self.sequence(pipe, run_name="resume")[1], [])
        # appending keeps what is made
        self.assertEqual(self.sequence(self.long_pipe(parts + [{"text": "more", "seconds": 1}]), run_name="resume")[1], [13])
        # how parts join is not a reason to render them
        self.assertEqual(self.sequence(self.long_pipe(parts, transition="cut"), run_name="resume")[1], [])

    def test_a_failed_run_keeps_the_finished_parts(self):
        pipe = self.long_pipe([{"text": "a", "seconds": 1}, {"text": "b", "seconds": 1}])
        count = []
        def sample(p, **settings):
            count.append(1)
            if len(count) == 2:
                raise RuntimeError("crash")
            return p
        with patch.object(self.h3, "sample", side_effect=sample), patch.object(self.h3, "decode", side_effect=lambda p, **kw: self.decoded(p)):
            with self.assertRaisesRegex(RuntimeError, "crash"):
                self.h3.H3Sequence.execute(pipe, run_name="crash")
        self.assertEqual(self.sequence(pipe, run_name="crash")[1], [11])

    def test_run_name_stays_inside_the_output_folder(self):
        for name in ("../x", "a/b", ".hidden"):
            with self.assertRaises(ValueError):
                self.sequence(self.long_pipe([{"text": "a", "seconds": .2}]), run_name=name)

    def test_continued_parts_deliver_their_full_length(self):
        out, _, _ = self.sequence(self.long_pipe([{"text": "a", "seconds": 2}, {"text": "b", "seconds": 2}]))
        first = self.h3.core.align_frame_count(48)
        total = self.h3.core.align_frame_count(48 + 22) - 22 + first
        self.assertEqual(out.args[1].shape[0], total)
        self.assertGreaterEqual(total, 96)

    def test_ref2v_keeps_its_references_in_every_part(self):
        pipe = self.long_pipe([{"text": "a", "seconds": 1}, {"text": "b", "seconds": 1}], mode="ref2v")
        _, _, encoded = self.sequence(pipe)
        for part in encoded:
            self.assertEqual(part["settings"]["references"]["mode"], "ref2v")
            self.assertEqual(len(part["artifacts"]["reference_images"]), 1)
        self.assertNotIn("minimax_keyframes", encoded[0]["artifacts"]["positive"][0][1])
        self.assertEqual(len(encoded[1]["artifacts"]["positive"][0][1]["minimax_keyframes"]), 1)
        self.assertEqual(encoded[1]["artifacts"]["continuation_overlap"], 22)

    def test_last_frame_ends_the_whole_video(self):
        parts = [{"text": n, "seconds": 1} for n in "abc"]
        for mode, opening in (("fl2v", "i2v"), ("l2v", "t2v")):
            _, _, encoded = self.sequence(self.long_pipe(parts, mode=mode))
            self.assertEqual([p["settings"]["references"]["mode"] for p in encoded], [opening, "continue", "continue"])
            anchors = [[k["resolved_frame_index"] for k in p["artifacts"]["positive"][0][1].get("minimax_keyframes", [])] for p in encoded]
            self.assertEqual([len(a) for a in anchors], [int(mode == "fl2v"), 1, 2])
            self.assertEqual(anchors[2][-1], encoded[2]["settings"]["format"]["frames"] - 1)

    def test_review_answers_steer_the_run(self):
        from types import SimpleNamespace
        pipe = self.long_pipe([{"text": n, "seconds": 1} for n in "abc"])
        replies = iter([{"action": "render", "text": "broken", "seed": "5"}, None, {"action": "approve"}, {"action": "stop"}])
        shown = []
        def ask(node, payload):
            shown.append(payload)
            reply = next(replies)
            if reply is None:
                return {"action": "render", "text": payload["text"], "seed": "5"}
            return reply
        h3_sequence = self.runtime.pack.v2.h3_sequence
        server = h3_sequence.PromptServer.instance
        with patch.object(h3_sequence.h3_runs, "ask", side_effect=ask), patch.object(server, "client_id", "page"), \
                patch.object(server, "send_progress_text"), patch.object(self.h3.H3Sequence, "hidden", SimpleNamespace(unique_id="4"), create=True):
            # the broken prompt is refused, the part renders again with seed 5, is approved, and part 2 stops the run
            replies = iter([{"action": "render", "text": "", "seed": ""}, None, {"action": "approve"}, {"action": "stop"}])
            out, seeds, _ = self.sequence(pipe, run_name="review", review=True)
        self.assertEqual(seeds, [10, 5, 11])
        self.assertTrue(shown[1]["notice"])
        self.assertIn("Stopped after part 2 of 3", out.args[3])
        self.assertTrue(self.runtime.pack.v2.h3_sequence.h3_runs.unfinished["review"])
        self.assertEqual(self.sequence(pipe, run_name="review")[1], [12])

    def test_story_leads_raw_parts_and_finished_prompts_stay_whole(self):
        pipe = self.long_pipe([{"text": "a walk", "seconds": .2}])
        pipe = self.h3.H3Parts.execute(pipe, '[{"text":"a walk","seconds":0.2}]', story="A red fox.").args[0]
        text = self.sequence(pipe)[0].args[0]["artifacts"]["text"]
        self.assertIn("[Shot 1] A red fox.\n a walk", text)
        whole = text
        import json
        pipe = self.h3.H3Parts.execute(pipe, json.dumps([{"text": whole, "seconds": .2}]), story="A red fox.").args[0]
        self.assertEqual(self.sequence(pipe)[0].args[0]["artifacts"]["text"], whole)

    def test_colour_anchor_eases_toward_the_first_part_and_stays_small(self):
        anchor_color = self.runtime.pack.v2.h3_sequence.anchor_color
        images = self.torch.full((120, 4, 4, 3), .6)
        result = anchor_color(images, self.torch.full((3,), .2), 22)
        self.assertAlmostEqual(result[22, 0, 0, 0].item(), .6, 5)
        self.assertAlmostEqual(result[-1, 0, 0, 0].item(), .6 - 6 / 255, 5)

    def test_repair_stalls_leaves_a_held_frame_when_blending_would_double_the_picture(self):
        torch = self.torch
        # a small step between the neighbours is blended, a large one stays held
        small = torch.linspace(0, .2, 20).view(-1, 1, 1, 1).expand(20, 16, 16, 3).clone()
        small[10] = small[9]
        blended = self.h3.repair_stalls(small, 20)
        self.assertAlmostEqual(blended[10, 0, 0, 0].item(), (small[9, 0, 0, 0].item() + small[11, 0, 0, 0].item()) / 2, places=5)
        big = torch.zeros(20, 16, 16, 3)
        for index in range(11, 20):
            big[index, :, :8] = 1.0
        for index in range(0, 10):
            big[index, :, :int(index * 0.8)] = 1.0
        big[10] = big[9]
        held = self.h3.repair_stalls(big, 20)
        self.assertTrue(torch.equal(held[10], big[10]))

    def test_refine_reencodes_keyframes_on_upscaled_grid(self):
        pipe = self.h3.H3References.execute(self.pipe(), mode="i2v", frame_fit="crop to workflow aspect", first_frame=self.torch.zeros(1, 32, 32, 3)).args[0]
        pipe = self.h3.H3Encode.execute(pipe).args[0]
        latent = self.h3.core.EmptyMiniMaxH3LatentAV.execute(64, 64, 5).args[0]
        positive = self.h3.refresh_keyframes(pipe, pipe["artifacts"]["positive"], latent)
        self.assertEqual(positive[0][1]["minimax_keyframes"][0]["latent"].shape[-2:], (4, 4))
        self.assertEqual(pipe["artifacts"]["positive"][0][1]["minimax_keyframes"][0]["latent"].shape[-2:], (2, 2))

    def test_quality_refine_schedule_and_zero_shift_semantics(self):
        self.skip_memory_guard()
        from comfy_api.latest import io
        model = SimpleNamespace(get_model_object=lambda key: SimpleNamespace(shift=8.0, audio_shift=2.0))
        pipe = self.contracts.evolve(self.pipe(), artifacts=dict(model=model, positive=[], negative=[], latent={"samples": self.torch.ones(1)}))
        with patch.object(self.h3.core.MiniMaxH3SigmaShift, "execute", return_value=io.NodeOutput(model)) as shift, patch.object(self.h3.nodes_custom_sampler.SamplerCustom, "execute", return_value=io.NodeOutput({"samples": self.torch.ones(1)})) as dispatch:
            self.h3.sample(pipe, steps=3, sampler_name="er_sde", scheduler="linear from start", start_sigma=.9035, shift_video=0, shift_audio=0)
            shift.assert_not_called()
            sigmas = dispatch.call_args.args[7]
            self.torch.testing.assert_close(sigmas, self.torch.tensor([.9035, .9035 * 1.0486 * 2 / 3, .9035 * 1.0486 / 3, 0]))
            self.h3.sample(pipe, steps=3, scheduler="linear from start", start_sigma=.9035, shift_video=0, shift_audio=3)
            self.assertEqual(shift.call_args.args[1:], (8.0, 3))

    def test_disabled_stages_do_not_load_or_sample(self):
        pipe = self.contracts.evolve(self.pipe(), artifacts={"latent": {"samples": self.torch.ones(1)}})
        pipe = self.h3.H3SamplingSettings.execute(pipe).args[0]
        with patch.object(self.h3, "sample", side_effect=AssertionError("sample ran")):
            self.assertIs(self.h3.H3Refine.execute(pipe, enabled=False).args[0], pipe)
        with patch.object(self.h3.nodes_hunyuan.LatentUpscaleModelLoader, "execute", side_effect=AssertionError("loader ran")):
            self.assertIs(self.h3.H3LatentUpscale.execute(pipe, enabled=False).args[0], pipe)

    def test_manager_sockets_use_one_native_video_clock_and_names_filter(self):
        frames = self.torch.zeros(30, 32, 32, 3)
        refs = self.runtime.pack.v2.refs.ReferenceManager
        selected = refs.execute(self.pipe(), extra_video_fps=30.0, extra_videos={"item_0": frames},
                                extra_images={"item_0": self.torch.zeros(2, 32, 32, 3)}).args[0]
        artifacts = selected["artifacts"]
        self.assertEqual(artifacts["reference_video_fps"], 24)
        self.assertEqual(artifacts["reference_video"].shape[0], 24)
        self.assertIs(artifacts["reference_video"], artifacts["reference_videos"][0])
        self.assertEqual(len(artifacts["reference_images"]), 2)
        self.assertEqual(selected["settings"]["references"]["selected_names"], ["image 1", "image 2", "video 1"])
        only = refs.execute(self.pipe(), names="video 1", extra_videos={"item_0": frames}, extra_images={"item_0": self.torch.zeros(2, 32, 32, 3)}).args[0]
        self.assertEqual(only["artifacts"]["reference_images"], [])
        with self.assertRaisesRegex(ValueError, "Unknown references"):
            refs.execute(self.pipe(), names="missing")
        selected = self.h3.H3References.execute(selected, mode="continue").args[0]
        self.assertIn("positive", self.h3.H3Encode.execute(selected).args[0]["artifacts"])

    def test_join_levels_and_crossfades_the_seam_instead_of_stepping(self):
        left, right = self.decoded(self.pipe(), .3), self.decoded(self.pipe(), .4)
        matched = self.h3.join(left, right, 4)["artifacts"]["images"]
        stepped = self.h3.join(left, right, 4, "cut", False)["artifacts"]["images"]
        self.assertLess((matched[1:] - matched[:-1]).abs().max(), .02)
        self.assertGreater((stepped[1:] - stepped[:-1]).abs().max(), .09)
        independent = self.h3.join(left, right, 0)["artifacts"]["images"]
        self.assertLess((independent[1:] - independent[:-1]).abs().max(), .02)

    def skip_memory_guard(self):
        """These tests sample with stand-in latents and models: leave the card's memory out of them."""
        for name, value in (("fit_memory", (1, False, 0, 1)), ("packed_tokens", 0)):
            patcher = patch.object(self.h3, name, return_value=value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_beta57_uses_native_training_resolution_without_registration(self):
        self.skip_memory_guard()
        from comfy_api.latest import io
        native = SimpleNamespace(sigmas=self.torch.linspace(0, 1, 10001))
        model = SimpleNamespace(get_model_object=lambda key: native)
        pipe = self.contracts.evolve(self.pipe(), artifacts=dict(model=model, positive=[], negative=[], latent={"samples": self.torch.ones(1)}))
        schedulers = list(self.h3.comfy.samplers.KSampler.SCHEDULERS)
        expected = self.h3.comfy.samplers.beta_scheduler(native, 8, alpha=.5, beta=.7)
        with patch.object(self.h3.nodes_custom_sampler.SamplerCustom, "execute", return_value=io.NodeOutput({"samples": self.torch.ones(1)})) as dispatch:
            self.h3.sample(pipe, steps=8, scheduler="beta57", shift_video=0, shift_audio=0)
            self.torch.testing.assert_close(dispatch.call_args.args[7], expected)
        self.assertEqual(list(self.h3.comfy.samplers.KSampler.SCHEDULERS), schedulers)
        combo = next(item for item in self.h3.H3SamplingSettings.define_schema().inputs if item.id == "scheduler")
        self.assertIn("beta57", combo.options)

    def test_decode_audio_comes_from_the_chosen_pass(self):
        torch = self.torch
        second, first = torch.full((1,), 2.0), torch.full((1,), 1.0)
        latent = {"samples": SimpleNamespace(unbind=lambda: (torch.zeros(1), second))}
        pipe = self.contracts.evolve(self.pipe(), artifacts={"latent": latent, "first_pass_audio": first})
        frames = pipe["settings"]["format"]["frames"]
        seen = []
        def audio(vae, latent):
            seen.append(latent["samples"])
            return {"waveform": torch.zeros(1, 2, 48000), "sample_rate": 48000}
        decoder = SimpleNamespace(decode=lambda *args: (torch.zeros(frames, 32, 32, 3),))
        with patch.object(self.h3.minimax_decode, "PROMPTFORGE_MiniMaxDecode", return_value=decoder), patch.object(self.h3.nodes_audio, "vae_decode_audio", side_effect=audio):
            self.h3.decode(pipe)
            self.h3.decode(pipe, audio_from="first pass")
            self.h3.decode(self.contracts.evolve(pipe, invalidate=("first_pass_audio",)), audio_from="first pass")
        self.assertEqual([float(sample) for sample in seen], [2.0, 1.0, 2.0])

    def test_deflicker_removes_brightness_pumping_in_the_opening_frames_but_keeps_slow_changes(self):
        torch = self.torch
        level = torch.linspace(.30, .34, 60)                       # a slow, real brightness drift
        pump = torch.zeros(60); pump[13:19] = torch.tensor([.04, .06, .03, -.07, -.05, .06])
        clip = (level + pump).view(-1, 1, 1, 1).expand(60, 8, 8, 3).clone()
        fixed = self.h3.deflicker(clip, 58)
        before = (clip.mean((1, 2, 3)) - level).abs().max()
        after = (fixed.mean((1, 2, 3)) - level).abs().max()
        self.assertLess(float(after), float(before) / 3)
        self.assertTrue(torch.equal(fixed[58:], clip[58:]))
        self.assertTrue(torch.equal(self.h3.deflicker(clip[:5], 5), clip[:5]))

    def test_repair_stalls_fills_frames_that_barely_move_and_leaves_steady_motion(self):
        torch = self.torch
        level = torch.arange(40, dtype=torch.float32) * .01            # steady motion
        level[20:] += .01                                              # frame 20 repeats frame 19's place: a stall
        clip = level.view(-1, 1, 1, 1).expand(40, 8, 8, 3).clone()
        steady = (torch.arange(40, dtype=torch.float32) * .01).view(-1, 1, 1, 1).expand(40, 8, 8, 3).clone()
        fixed = self.h3.repair_stalls(clip, 40)
        step = lambda x: (x[1:] - x[:-1]).abs().mean((1, 2, 3))
        self.assertLess(float(step(fixed).max() - step(fixed).min()), float(step(clip).max() - step(clip).min()) + 1e-6)
        self.assertTrue(torch.equal(self.h3.repair_stalls(steady, 40), steady))
        self.assertTrue(torch.equal(self.h3.repair_stalls(clip[:8], 8), clip[:8]))

    def test_first_pass_preview_is_optional_and_keeps_original_pipe(self):
        from comfy_api.latest import io
        pipe = self.contracts.evolve(self.pipe(), artifacts={"latent": {"samples": self.torch.ones(1)}})
        with patch.object(self.h3, "decode", side_effect=AssertionError("disabled preview decoded")), patch.object(self.h3.H3PreviewSave, "execute", side_effect=AssertionError("disabled preview saved")):
            self.assertIs(self.h3.H3FirstPassPreview.execute(pipe).args[0], pipe)
        decoded = self.decoded(pipe)
        with patch.object(self.h3, "decode", return_value=decoded) as decode, patch.object(self.h3.H3PreviewSave, "execute", return_value=io.NodeOutput(decoded, ui={"preview": True})) as save:
            output = self.h3.H3FirstPassPreview.execute(pipe, enabled=True)
            self.assertIs(output.args[0], pipe)
            self.assertEqual(output.ui, {"preview": True})
            decode.assert_called_once()
            self.assertTrue(save.call_args.kwargs["save"])
            self.assertNotIn("images", pipe["artifacts"])

    def test_first_pass_preview_returns_a_player(self):
        pipe = self.contracts.evolve(self.pipe(), artifacts={"latent": {"samples": self.torch.ones(1)}})
        with patch.object(self.h3, "decode", return_value=self.decoded(pipe)):
            output = self.h3.H3FirstPassPreview.execute(pipe, enabled=True, save=False, filename_prefix="h3_first_fixture")
        shown = output.ui.as_dict()
        self.assertTrue(shown["images"][0]["filename"].endswith(".mp4"), shown)
        self.assertEqual(shown["animated"], (True,))

    def test_decode_with_picks_the_decode_vae_or_the_video_vae(self):
        torch = self.torch
        latent = {"samples": SimpleNamespace(unbind=lambda: (torch.zeros(1), torch.zeros(1)))}
        pipe = self.contracts.evolve(self.pipe(), artifacts={"latent": latent, "decode_vae": "separate"})
        used = []
        def frames(self_, latent, vae, *args):
            used.append(vae)
            return (torch.zeros(5, 32, 32, 3),)
        audio = {"waveform": torch.zeros(1, 2, 48000), "sample_rate": 48000}
        with patch.object(self.h3.minimax_decode.PROMPTFORGE_MiniMaxDecode, "decode", frames), patch.object(self.h3.nodes_audio, "vae_decode_audio", return_value=audio):
            self.h3.decode(pipe)
            self.h3.decode(pipe, decode_with="video vae")
        self.assertEqual(used, ["separate", pipe["artifacts"]["vae"]])

    def test_experimental_speedup_is_inert_by_default_and_patches_only_what_is_enabled(self):
        from comfy_api.latest import io
        performance = self.runtime.pack.v2.performance
        model = SimpleNamespace()
        pipe = self.contracts.evolve(self.pipe(), artifacts={"model": model})
        with patch.object(performance.BlockSparseAttention, "execute", side_effect=AssertionError("sparse ran")):
            result = performance.H3Speedup.execute(pipe, log_to_console=False)
        self.assertIs(result.args[1], model)
        self.assertFalse(result.args[0]["settings"]["speedup"]["sol_attention"])
        with patch.object(performance.BlockSparseAttention, "execute", return_value=io.NodeOutput("sparse")) as sparse:
            result = performance.H3Speedup.execute(pipe, sol_attention=True, sol_tau=1.1, log_to_console=False)
        self.assertEqual(result.args[0]["artifacts"]["model"], "sparse")
        self.assertEqual(sparse.call_args.args[1:], ({"selection": "sol-attn", "tau": 1.1}, 0.2, 1.0))
        busy = self.contracts.evolve(pipe, "performance", {"sparse_attention": True})
        with self.assertRaisesRegex(ValueError, "one sparse method"):
            performance.H3Speedup.execute(busy, sol_attention=True)

    def test_first_pass_preview_keeps_models_only_when_asked(self):
        latent = {"samples": self.torch.ones(1)}
        for keep in (False, True):
            pipe = self.contracts.evolve(self.pipe(), "speedup", {"keep_models_for_first_pass": keep}, {"latent": latent})
            with patch.object(self.h3, "decode", return_value=self.decoded(pipe)) as decode:
                self.h3.H3FirstPassPreview.execute(pipe, enabled=True, save=False, filename_prefix="h3_keep_fixture")
            self.assertEqual(decode.call_args.kwargs["keep_models"], keep)

    def test_real_cpu_preview_encodes_audio_and_video(self):
        result = self.h3.H3PreviewSave.execute(self.decoded(self.pipe()), filename_prefix="h3_fixture").args[0]
        self.assertEqual(self.contracts.require(result, "video").get_dimensions(), (32, 32))


if __name__ == "__main__":
    unittest.main()
