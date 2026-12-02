"""Writer routing and repair checks without loading language-model weights."""
import importlib.util
from pathlib import Path
import re
import unittest
from unittest.mock import patch


class PromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("prompt_bootstrap", Path(__file__).parents[1] / "scripts/check_v2_runtime.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cls.runtime = module.bootstrap()
        cls.prompts = cls.runtime.pack.v2.prompting
        cls.contracts = cls.runtime.pack.v2.contracts
        cls.service = cls.runtime.pack
        import torch
        cls.torch = torch

    @classmethod
    def tearDownClass(cls):
        cls.runtime.loop.close()
        cls.runtime.temporary.cleanup()

    def test_affirmative_lint_and_in_scene_quotes(self):
        lint = self.prompts.validation_issues
        self.assertTrue(lint("A portrait. No cut off face. Never blurry."))
        self.assertTrue(lint("A person without malformed hands. Without blur. No clutter."))
        self.assertTrue(lint("I need to write a lovely scene."))
        self.assertFalse(lint('A sign reads "No entry". A person says "Do not leave."'))
        self.assertFalse(lint("[Shot 1] A person waves.\nnon_diegetic_music: N/A"))

    def test_writer_repair_and_gguf_dispatch(self):
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a garden").args[0]
        outputs = ["I need to describe the garden first, so let me think about it.", "A person stands fully visible in a sunlit garden."]
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", side_effect=outputs) as generate:
            result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={"source": "GGUF", "gguf_model": "local"}, max_tokens=256).args[0]
        self.assertEqual(generate.call_count, 2)
        self.assertEqual(generate.call_args.kwargs["engine"], "gguf")
        self.assertEqual(generate.call_args.kwargs["max_tokens"], 8192)  # uncapped: never below 8192
        self.assertEqual(result["artifacts"]["writer"]["status"], "valid")
        self.assertNotIn("text", pipe["artifacts"])

    def test_writer_preset_override_and_mismatch(self):
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a garden").args[0]
        system = []
        def generate(**kwargs):
            system.append(kwargs["system_prompt"])
            return "A person stands fully visible in a sunlit garden."
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", side_effect=generate):
            result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, writer_preset="Anima Tags").args[0]
        self.assertIn(self.non_explicit("Anima Tags"), system[0])
        report = result["artifacts"]["writer"]
        self.assertEqual(report["preset"], "Anima Tags")
        self.assertIn("anima template", report["preset_mismatch"])
        self.assertEqual(result["settings"]["prompt"], pipe["settings"]["prompt"])

    def test_two_krea_references_use_the_two_people_template_and_one_reference_does_not(self):
        torch = self.torch
        base = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="the man and the woman are in a kitchen").args[0]
        photos = [torch.zeros(1, 8, 8, 3), torch.zeros(1, 8, 8, 3)]
        seen = []

        def generate(**kwargs):
            seen.append(kwargs["system_prompt"])
            return "The man from the first photo: short grey hair. The woman from the second photo: long dark hair. They stand in a kitchen."
        for count in (2, 1):
            pipe = self.contracts.evolve(base, artifacts={"krea_references": photos[:count]})
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", side_effect=generate):
                result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={}).args[0]
            self.assertEqual(result["artifacts"]["writer"]["preset"], "Krea 2 Edit - Two People" if count == 2 else "Krea 2 Edit")
            self.assertNotIn("preset_mismatch", result["artifacts"]["writer"])
        self.assertIn("TWO reference photos", seen[0])
        self.assertNotIn("TWO reference photos", seen[1])

    def test_two_people_template_keeps_only_the_act_rules_the_request_needs(self):
        service = self.service
        base = lambda request: self.prompts._system_text(service, "Krea 2 Edit - Two People", {"family": "krea2", "picture_count": 0, "video_count": 0, "audio": [], "references": [], "descriptions": []},
                                                          request=request, idea=request)
        oral = base("she kneels and gives him a blowjob in a greenhouse")
        self.assertIn("- Oral and hand acts:", oral)
        self.assertNotIn("- Penetration:", oral)
        sex = base("he fucks her from behind on a sofa")
        self.assertIn("- Penetration:", sex)
        self.assertNotIn("- Oral and hand acts:", sex)
        kiss = base("they kiss on a balcony")
        self.assertNotIn("- Penetration:", kiss)
        self.assertNotIn("- Oral and hand acts:", kiss)
        self.assertIn("use the noun the user used", kiss)
        self.assertIn("The girl from the second photo:", kiss)
        self.assertNotIn('by "the man" or "the woman"', kiss)

    def test_writer_auto_preset_stays_silent(self):
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("anima"), source="idea", text="garden").args[0]
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="sunlit garden, flowering plants"):
            result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={}).args[0]
        report = result["artifacts"]["writer"]
        self.assertEqual(report["preset"], "Anima Tags")
        self.assertNotIn("preset_mismatch", report)

    def test_h3_writer_preset_keeps_h3_layout(self):
        pipe = self.prompts.H3Prompt.execute(self.contracts.new_pipe("minimax_h3"), source="idea", text="a garden").args[0]
        replies = ["integrated_multimodal_description: [Shot 1] A tree sways in a breeze.\noverall_soundscape: Leaves rustle.\nnon_diegetic_music: N/A",
                   "overall_soundscape: Leaves rustle.\nnon_diegetic_music: N/A"]
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", side_effect=replies) as generate:
            self.prompts.H3PromptWriter.execute(pipe, writer_model={}, writer_preset="Creative Rewrite")
        system = generate.call_args_list[0].kwargs["system_prompt"]
        self.assertIn(self.non_explicit("Creative Rewrite", prune=False), system)
        self.assertIn("integrated_multimodal_description", system)

    def test_h3_writer_writes_the_soundscape_instead_of_copying_the_field(self):
        pipe = self.prompts.H3Prompt.execute(self.contracts.new_pipe("minimax_h3"), source="idea", text="a garden at dusk", soundscape="crickets and a distant river", music="N/A").args[0]
        picture = "integrated_multimodal_description: [Shot 1] A garden at dusk, a woman walks along the path.\nnon_diegetic_music: N/A"
        echo = "overall_soundscape:\ncrickets and a distant river\n\nnon_diegetic_music:\nN/A"
        own = "overall_soundscape:\nCrickets chirp in steady pulses over the low rush of a river far off, her soft footsteps crunch on the gravel path, a light breeze moves the leaves.\n\nnon_diegetic_music:\nN/A"
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", side_effect=[picture, echo, own]) as generate:
            result = self.prompts.H3PromptWriter.execute(pipe, writer_model={}, writer_preset="Creative Rewrite")
        text = result.args[1]
        self.assertIn("footsteps crunch on the gravel path", text)
        self.assertNotIn("overall_soundscape:\ncrickets and a distant river\n", text)
        self.assertIn("never repeat it word for word", generate.call_args_list[2].kwargs["user_prompt"])

    def test_an_idea_keeps_the_shot_angle_and_camera_settings_as_a_binding_framing_line(self):
        pipe = self.contracts.new_pipe("krea2")
        plain = self.prompts.ImagePrompt.execute(pipe, source="idea", text="a woman doing a tree pose").args[0]["settings"]["prompt"]
        self.assertNotIn("Framing", plain["text"])
        framed = self.prompts.ImagePrompt.execute(pipe, source="idea", text="a woman doing a tree pose", shot="full body", angle="front view").args[0]["settings"]["prompt"]
        self.assertTrue(framed["text"].startswith("a woman doing a tree pose\nFraming, the first sentence of the prompt and it outranks the order rules: open with a sentence like 'A full-length photograph"))
        self.assertIn("empty floor or ground around them", framed["text"])
        self.assertIn("front view", framed["text"])
        self.assertEqual(framed["shot"], "full body")
        wide = self.prompts.ImagePrompt.execute(pipe, source="idea", text="a woman doing a tree pose", shot="wide shot").args[0]["settings"]["prompt"]
        self.assertIn("a lot of floor and background visible all around them", wide["text"])
        # a close-up in the written prompt is caught, and "not a close-up" is not
        self.assertTrue(self.prompts._TIGHT_FRAMING.search("A close-up of her face"))
        self.assertFalse(self.prompts._TIGHT_FRAMING.search("Not a close-up: the whole figure is in frame"))

    def test_a_framing_named_in_the_idea_counts_like_the_dropdown(self):
        named = self.prompts._named_shot
        self.assertEqual(named("a girl, face in the frame, full body picture, smiling"), "full body")
        self.assertEqual(named("a wide shot of a man on a pier"), "wide shot")
        self.assertEqual(named("not a close-up, a girl at a window"), "auto")
        self.assertEqual(named("a girl at a window"), "auto")
        pipe = self.contracts.new_pipe("krea2")
        stored = self.prompts.ImagePrompt.execute(pipe, source="idea", text="a girl, full body picture").args[0]["settings"]["prompt"]
        self.assertIn("Framing, the first sentence of the prompt", stored["text"])
        self.assertEqual(stored["shot"], "full body")

    def test_an_idea_naming_a_position_gets_the_arrangement_from_the_action_library(self):
        prompts = self.prompts
        entries = {"Pair - piggyback": {"people": 2, "brief": "x"}, "Pair - lift": {"people": 2, "brief": "x"}, "Solo - lift": {"people": 1, "brief": "x"},
                   "Pair - piggyback ride": {"people": 2, "brief": "x"}}
        with patch.object(prompts._store, "labels", return_value=list(entries)), patch.object(prompts._store, "get", side_effect=lambda family, label: entries[label]),                 patch.object(prompts, "_action_text", return_value="Arrangement: the carrier stands, the rider is on the back."):
            self.assertEqual(prompts._named_act("two friends, a piggyback ride across a field", "image"), "Pair - piggyback ride")
            self.assertEqual(prompts._named_act("two friends, a piggyback across a field", "image"), "Pair - piggyback")
            self.assertIsNone(prompts._named_act("no piggyback, just standing", "image"))
            self.assertEqual(prompts._named_act("a lift", "image"), "Pair - lift")   # the solo entry of the same name is never chosen
            self.assertIsNone(prompts._named_act("two friends walking", "image"))
            stored = prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="two friends, a piggyback across a field").args[0]["settings"]["prompt"]["text"]
        self.assertIn("Position reference", stored)
        self.assertIn("the rider is on the back", stored)

    def test_a_written_prompt_that_talks_about_panels_is_rejected_unless_the_idea_asked_for_them(self):
        pattern = self.prompts._PANELS
        for text in ("A collage of two photos", "a split-screen view", "a comic page", "an inset image of her face", "two panels of the scene"):
            self.assertTrue(pattern.search(text), text)
        for text in ("A woman standing on a beach", "they lie side by side on a wall panel bed", "her panelled hallway"):
            self.assertFalse(pattern.search(text), text)

    def test_an_act_told_in_plain_words_counts_as_explicit_and_gets_the_named_arrangement(self):
        prompts = self.prompts
        plain = "A woman on all fours on a bed, a man kneeling behind her, entering her."
        self.assertTrue(prompts._EXPLICIT.search(plain))
        self.assertFalse(prompts._EXPLICIT.search("A woman on all fours in a garden, planting seeds"))
        self.assertFalse(prompts._EXPLICIT.search("a missionary preaching in a village"))
        entries = {"Sex - doggy style": {"people": 2, "brief": "x"}}
        with patch.object(prompts._store, "labels", return_value=list(entries)), patch.object(prompts._store, "get", side_effect=lambda family, label: entries[label]):
            self.assertEqual(prompts._named_act(plain, "image"), "Sex - doggy style")
            self.assertIsNone(prompts._named_act("A woman on all fours in a garden, a man behind her planting seeds", "image"))

    def test_garments_the_request_never_named_are_cut_from_an_explicit_prompt(self):
        cut = self.prompts._drop_unrequested_garments
        text = "She lies on the bed. She wears a black lace bra and panties pulled aside. His hands rest on her hips. She is not wearing underwear."
        self.assertEqual(cut(text, "two adults on a bed"), "She lies on the bed. His hands rest on her hips. She is not wearing underwear.")
        self.assertEqual(cut(text, "two adults on a bed, she wears a lace bra"), text)
        self.assertEqual(cut("Lace curtains hang.", "x"), "Lace curtains hang.")

    def test_oral_acts_told_in_plain_words_are_matched_to_their_arrangement(self):
        prompts = self.prompts
        entries = {"Oral - kneeling blowjob": {"people": 2, "brief": "x"}, "Oral - lying blowjob": {"people": 2, "brief": "x"}, "Oral - cunnilingus": {"people": 2, "brief": "x"}}
        with patch.object(prompts._store, "labels", return_value=list(entries)), patch.object(prompts._store, "get", side_effect=lambda family, label: entries[label]):
            self.assertEqual(prompts._named_act("oral sex, she kneels in front of him and takes his penis in her mouth", "image"), "Oral - kneeling blowjob")
            self.assertEqual(prompts._named_act("oral sex, he lies on his back and she takes his penis in her mouth", "image"), "Oral - lying blowjob")
            self.assertEqual(prompts._named_act("oral sex, she lies back and he has his face between her thighs", "image"), "Oral - cunnilingus")
            self.assertEqual(prompts._named_act("oral sex, she lies on her back and he kneels between her legs with his face between her thighs", "image"), "Oral - cunnilingus")
            self.assertIsNone(prompts._named_act("she kneels and puts a book between her thighs", "image"))

    def test_exhausted_repairs_block_output(self):
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("moss_image"), source="idea", text="portrait").args[0]
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="I need to write a face description, so let me think about it first.") as generate:
            with self.assertRaisesRegex(ValueError, "encoding blocked"):
                self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="1")
        self.assertEqual(generate.call_count, 2)
        self.assertNotIn("text", pipe["artifacts"])

    def test_h3_reference_roles_are_counted_once(self):
        image = self.torch.zeros(1, 16, 16, 3)
        pipe = self.contracts.evolve(self.contracts.new_pipe("minimax_h3"), "references", {"mode": "i2v"},
                                     {"first_frame": image, "source_image": image, "reference_images": [image]})
        images, video, mode, context = self.prompts._writer_context(pipe, True)
        self.assertEqual((len(images), mode, context["picture_count"]), (1, "i2va", 1))

    def test_many_references_and_audio_keep_mapping(self):
        image = self.torch.zeros(1, 16, 16, 3)
        audio = {"waveform": self.torch.zeros(1, 2, 24000), "sample_rate": 24000}
        pipe = self.contracts.evolve(self.contracts.new_pipe("minimax_h3"), "references", {"mode": "ref2v"},
                                     {"reference_images": [image] * 5, "reference_audio": audio})
        images, video, mode, context = self.prompts._writer_context(pipe, True)
        self.assertEqual(len(images), 1)
        self.assertEqual(context["picture_count"], 5)
        self.assertTrue(context["contact_sheet"])
        self.assertEqual(context["audio"][0]["duration"], 1)

    def test_h3_short_structured_prompt_is_valid(self):
        context = {"picture_count": 0, "video_count": 0, "audio": []}
        text = "integrated_multimodal_description: [Shot 1] A tree sways in a breeze.\noverall_soundscape: Leaves rustle.\nnon_diegetic_music: N/A"
        self.assertEqual(self.prompts._h3_issues(text, "t2va", context), [])
        self.assertTrue(self.prompts._h3_issues(text.replace("A tree", "<Picture 7> A tree"), "t2va", context))

    def non_explicit(self, name, prune=True):
        """The preset as the writer sees it for a request that is not sexual."""
        text = self.prompts._without_length_rules(self.service.PROMPTFORGE_PRESETS[name]["text"])
        text = self.prompts._SIZE_SECTION.sub("", self.prompts._EXPLICIT_SECTIONS.sub("", text))
        text = text.replace("whether it is worn, open, pulled aside or off", "and how it is worn")
        text = text.replace("and only the two or three props actually in frame", "and only the props the request names")
        text = text.replace("Start with: nsfw, anime style, 2d, flat colors.", "Start with: anime style, 2d, flat colors.").replace(self.prompts._RATING, 'Rating: "safe".')
        text = self.prompts._CAPABLE.sub("", text)
        return self.prompts._drop_unused_camera_rules(self.prompts._fit_to_idea(text, ""), "") if prune else text

    def test_auto_writer_sends_the_family_template_and_no_act_scaffolding_for_a_plain_idea(self):
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a knight on a cliff").args[0]
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="A knight stands on a cliff at sunset.") as generate:
            self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="off")
        system = generate.call_args.kwargs["system_prompt"]
        self.assertIn(self.non_explicit("Krea 2 T2I"), system)
        self.assertNotIn("which part enters what", system)
        self.assertNotIn("pulled aside or off", system)
        self.assertNotIn("two or three props", system)
        self.assertIn("give them no other position", system)
        self.assertIn("covers a face or body", system)
        self.assertNotIn("turns away from the lens", system)
        self.assertNotIn("NSFW capable", system)
        self.assertIn("they are dressed", system)
        self.assertNotIn("Contact sheet", system)
        self.assertNotIn("excluded_from_scene", system)

    def test_h3_action_brief_keeps_the_arrangement_subject_text_and_role_names(self):
        text = self.prompts._action_text("h3: Position - spooning", ("a tall brunette", "a bearded man", ""), "", "auto")
        self.assertIn("lie on their sides", text)
        self.assertIn("a tall brunette", text)
        self.assertIn("a bearded man", text)
        self.assertIn("Only the woman and the man appear", text)
        self.assertNotIn("Subject 1", text)
        solo = self.prompts._action_text("h3: Solo - male, jerking off", ("a muscular man", "", ""), "", "auto")
        self.assertIn("a muscular man", solo)
        self.assertNotIn("the woman", solo)
        image = self.prompts._action_text("image: Sex - doggy style", ("", "", ""), "", "auto")
        self.assertNotIn("NOT her on her back", image)
        self.assertIn("The woman is BOTTOM on hands and knees. The man kneels behind her.", image)
        scissors = self.prompts._action_text("image: Sex - scissors", ("", "", ""), "", "auto")
        self.assertIn("the first woman's", scissors)
        self.assertIn("the second woman's", scissors)
        self.assertNotIn("the man", scissors)
        self.assertNotIn("between his", scissors)
        self.assertNotIn("shaft enters", scissors)
        self.assertEqual(self.prompts._action_genders("Sex - scissors", 2, False), ["female", "female"])
        self.assertFalse(self.prompts._male_present({"source": "action", "action": "image: Sex - scissors", "text": ""}))
        self.assertEqual(self.prompts._drop_negations("A woman stands. No clothing, no background. Her hand rests on her hip, not moving. Without props."),
                         "A woman stands. Her hand rests on her hip.")
        self.assertEqual(self.prompts._drop_negations("She remains still, no movement, no shift in posture. The camera frames her face without cropping. Fingers spread but not gripping, palms open."),
                         "She remains still. The camera frames her face. Fingers spread, palms open.")
        self.assertEqual(self.prompts._drop_negations("A bus shelter is visible, with no signs. A woman, age unspecified, stands. She is not moving."),
                         "A bus shelter is visible. A woman stands. She is not moving.")
        hug = self.prompts._action_text("image: Couple - back hug", ("", "", ""), "", "auto")
        self.assertNotIn("Camera stage", hug)
        self.assertNotIn("Camera position", hug)
        self.assertNotIn("point of contact", hug)
        self.assertNotIn("mattress", hug)
        self.assertNotIn("four arms", hug)
        self.assertIn("Write two separate bodies.", hug)
        self.assertNotIn("horizontal on a bed", hug)
        self.assertNotIn("horizontal on a bed", self.prompts._action_text("image: Sex - against the wall", ("", "", ""), "", "auto"))

    def test_anima_nsfw_tag_only_for_explicit_requests(self):
        marker = "Start with: nsfw, anime style, 2d, flat colors."
        for source, text, action, expected in (("idea", "a knight on a cliff", None, False), ("idea", "a nude woman lying on a bed", None, True),
                                               ("action", "", "Portrait - profile", False), ("action", "", "Sex - doggy style", True)):
            kwargs = {"action": "image: " + action} if action else {}
            pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("anima"), source=source, text=text, **kwargs).args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="anime style, 2d, 1girl, standing") as generate:
                self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="off")
            self.assertEqual(marker in generate.call_args.kwargs["system_prompt"], expected, (source, text, action))

    def test_a_reply_that_only_echoes_the_context_fails_the_attempt(self):
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a garden").args[0]
        echo = '{"family": "krea2", "mode": "text_to_image", "references": []}'
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", side_effect=[echo, "A person stands in a sunlit garden holding a basket of flowers."]) as generate:
            result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="1").args[0]
        self.assertEqual(generate.call_count, 2)
        self.assertEqual(result["artifacts"]["text"], "A person stands in a sunlit garden holding a basket of flowers.")

    def test_explicit_template_sections_only_reach_explicit_requests(self):
        def system(family, source, text="", action=None, h3=False):
            kwargs = {"action": ("h3: " if h3 else "image: ") + action} if action else {}
            node, writer = (self.prompts.H3Prompt, self.prompts.H3PromptWriter) if h3 else (self.prompts.ImagePrompt, self.prompts.ImagePromptWriter)
            pipe = node.execute(self.contracts.new_pipe(family), source=source, text=text, **kwargs).args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="x") as generate:
                try:
                    writer.execute(pipe, writer_model={}, retries="off")
                except ValueError:
                    pass
            return generate.call_args_list[0].kwargs["system_prompt"]
        for family, heading in (("krea2", "# Genital anatomy and penetration"), ("anima", "# Genitals")):
            self.assertNotIn(heading, system(family, "idea", "a knight on a cliff"))
            self.assertIn(heading, system(family, "idea", "a nude woman lying on a bed"))
            self.assertIn(heading, system(family, "action", action="Sex - doggy style"))
            self.assertIn("# Age (high priority)", system(family, "idea", "a knight on a cliff"))
        self.assertNotIn("# NSFW audio (mandatory)", system("minimax_h3", "idea", "A woman walks along a rainy street.", h3=True))
        self.assertIn("# NSFW audio (mandatory)", system("minimax_h3", "action", action="Position - spooning", h3=True))

    def test_anima_tags_drop_copied_negations_but_keep_booru_absence_tags(self):
        cleaned = self.prompts._clean_tags("1girl, no humans, no ornamental words, standing, without props, no panties, never blur, solo")
        self.assertEqual(cleaned, "1girl, no humans, standing, no panties, solo")

    def test_rating_and_cast_follow_the_request(self):
        def system(family, source, text="", action=None, h3=False):
            kwargs = {"action": ("h3: " if h3 else "image: ") + action} if action else {}
            node, writer = (self.prompts.H3Prompt, self.prompts.H3PromptWriter) if h3 else (self.prompts.ImagePrompt, self.prompts.ImagePromptWriter)
            pipe = node.execute(self.contracts.new_pipe("minimax_h3" if h3 else family), source=source, text=text, **kwargs).args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="x") as generate:
                try:
                    writer.execute(pipe, writer_model={}, retries="off")
                except ValueError:
                    pass
            return generate.call_args_list[0].kwargs["system_prompt"]
        self.assertIn('Rating: "safe".', system("anima", "idea", "a knight on a cliff"))
        self.assertIn('Rating: "nsfw" for nudity, "explicit" for sex acts.', system("anima", "action", action="Sex - doggy style"))
        solo = system("krea2", "action", action="Nude - on the back, arms above head")
        self.assertIn("Everyone in this scene is female", solo)
        self.assertNotIn("1056", solo)
        self.assertNotIn("glans", solo)
        self.assertIn("glans", system("krea2", "action", action="Sex - doggy style"))
        h3_solo = system("minimax_h3", "action", action="Solo - standing, still", h3=True)
        self.assertIn("Everyone in this scene is female", h3_solo)
        self.assertNotIn("man's hips", h3_solo)
        self.assertIn("show the format", system("krea2", "idea", "a knight on a cliff"))

    def test_body_size_section_only_when_the_request_names_a_size(self):
        def system(text):
            pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text=text).args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="x") as generate:
                try:
                    self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="off")
                except ValueError:
                    pass
            return generate.call_args_list[0].kwargs["system_prompt"]
        self.assertNotIn("# Body size and scale", system("a nude woman lying on white sheets"))
        self.assertIn("# Body size and scale", system("a nude woman with narrow hips and small breasts"))

    def test_sfw_requests_ask_for_clothing_in_the_user_message_and_explicit_ones_do_not(self):
        def user(family, source, text="", action=None):
            kwargs = {"action": "image: " + action} if action else {}
            pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe(family), source=source, text=text, **kwargs).args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="x") as generate:
                try:
                    self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="off")
                except ValueError:
                    pass
            return generate.call_args_list[0].kwargs["user_prompt"]
        self.assertIn("what each person wears", user("krea2", "action", action="Couple - back hug"))
        self.assertIn("Write a camera only when the brief gives one", user("krea2", "action", action="Couple - back hug"))
        self.assertIn("what each person wears", user("krea2", "idea", "two friends at a cafe"))
        self.assertIn("Tag every garment", user("anima", "idea", "two friends at a cafe"))
        self.assertIn("never a camera tag", user("anima", "action", action="Couple - back hug"))
        self.assertNotIn("wears", user("krea2", "action", action="Sex - doggy style"))
        self.assertNotIn("wears", user("krea2", "idea", "a nude woman on a bed"))

    def test_anima_tag_lists_drop_a_wrong_solo_and_name_conflicting_shot_sizes(self):
        self.assertEqual(self.prompts._clean_tags("anime style, 1girl, 1boy, solo, full body"), "anime style, 1girl, 1boy, full body")
        self.assertEqual(self.prompts._clean_tags("anime style, 1girl 1boy, solo, full body"), "anime style, 1girl 1boy, full body")
        self.assertEqual(self.prompts._clean_tags("anime style, 2girls, solo"), "anime style, 2girls")
        self.assertEqual(self.prompts._clean_tags("anime style, 1girl, solo, full body"), "anime style, 1girl, solo, full body")
        self.assertEqual(self.prompts._shot_conflict("1girl, full body, from side"), "")
        self.assertTrue(self.prompts._shot_conflict("1girl, close-up, portrait, full body").startswith("conflicting shot sizes (close-up, portrait, full body)"))

    def test_action_output_loses_genitals_and_cameras_the_brief_never_gave(self):
        brief = "Action: The woman lies between the legs with the penis in the mouth.\nCamera: Still camera at chest height."
        text = ("The woman lies between his legs, mouth around the penis. The man's scrotum hangs low. The woman's vulva is visible above the shaft, "
                "clitoris prominent. Camera is chest height. The bed is bare.")
        self.assertEqual(self.prompts._grounded(text, brief), "The woman lies between his legs, mouth around the penis. The man's scrotum hangs low. Camera is chest height. The bed is bare.")
        self.assertEqual(self.prompts._grounded("1girl, fellatio, pussy, labia, penis, glans, from side", brief, tags=True), "1girl, fellatio, penis, glans, from side")
        self.assertEqual(self.prompts._grounded("Camera over the shoulder. She smiles.", "Action: She smiles."), "She smiles.")
        self.assertEqual(self.prompts._grounded("Her vulva shows.", "Action: She stands."), "Her vulva shows.")
        self.assertEqual(self.prompts._grounded("The woman lies between his legs, mouth around the penis shaft, her vulva visible above it. The bed is bare.", brief),
                         "The woman lies between his legs, mouth around the penis shaft. The bed is bare.")
        self.assertEqual(self.prompts._grounded("The vulva, labia majora, and vaginal opening are visible as the shaft enters the mouth. She waits.", brief), "She waits.")
        self.assertEqual(self.prompts._grounded("Her clitoris is visible, and her mouth holds the penis.", brief), "Her mouth holds the penis.")
        self.assertEqual(self.prompts._grounded("Camera is low. She smiles.", "Action: She smiles. Camera from the foot of the bed."), "Camera is low. She smiles.")
        self.assertEqual(self.prompts._grounded("Camera is low. She smiles.", "Action: She stands with her back to the camera."), "She smiles.")

    def test_negative_wording_after_the_last_retry_is_used_with_a_warning_but_leakage_still_blocks(self):
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a cat").args[0]
        blemished = "A grey cat sits on a mat. It does not blink. The tail is not long. The room has no door."
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value=blemished) as generate:
            result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="1").args[0]
        self.assertEqual(generate.call_count, 2)
        self.assertEqual(result["artifacts"]["writer"]["status"], "valid")
        self.assertTrue(result["artifacts"]["writer"]["validation"][0].startswith("negative wording"))
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="Final answer: A cat."):
            with self.assertRaises(ValueError):
                self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="1")

    def test_anima_action_system_text_drops_the_act_lists_that_get_copied_into_the_tags(self):
        def system(source, action=None):
            kwargs = {"action": "image: " + action} if action else {}
            pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("anima"), source=source, text="a nude woman", **kwargs).args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="x") as generate:
                try:
                    self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="off")
                except ValueError:
                    pass
            return generate.call_args_list[0].kwargs["system_prompt"]
        acted = system("action", "Oral - lying blowjob")
        for gone in ("creampie", "Choreography", "penis in pussy"):
            self.assertNotIn(gone, acted)
        self.assertIn("The brief names the act", acted)
        idea = system("idea")
        self.assertIn("creampie", idea)
        self.assertIn("Choreography", idea)

    def test_h3_repair_keeps_each_section_once_and_age_echo_goes(self):
        text = ("integrated_multimodal_description:\n[Shot 1] A woman aged exactly as specified in the request walks.\n\n"
                "overall_soundscape:\nwaves from the picture call\n\nnon_diegetic_music:\nN/A\n\n"
                "integrated_multimodal_description:\n[Shot 1] A copy of the scene.\n\n"
                "overall_soundscape:\nsurf and gulls\n\nnon_diegetic_music:\nsoft cello")
        pipe = self.contracts.new_pipe("minimax_h3")
        fixed = self.prompts._h3_repair_sections(text, pipe, "t2v")
        for heading in ("integrated_multimodal_description", "overall_soundscape", "non_diegetic_music"):
            self.assertEqual(fixed.count(heading + ":"), 1, heading)
        self.assertIn("A woman aged exactly as specified in the request walks.", fixed)
        self.assertNotIn("A copy of the scene", fixed)
        unlabeled = self.prompts._h3_repair_sections("integrated_multimodal_description:\nLive-action, a woman walks.\n\noverall_soundscape:\nsurf", pipe, "t2v")
        self.assertIn("integrated_multimodal_description:\n[Shot 1] Live-action, a woman walks.", unlabeled)
        ref = ("subject_definitions:\n<Subject 1> is a woman.\n\nsummary:\nThe clip, see [Shot 1].\n\nretention_analysis:\n[Shot 1] keeps <Subject 1>.\n\n"
               "detailed_description:\n[Shot 1] She walks. [Shot 2] She stops.\n\noverall_soundscape:\nsurf\n\nnon_diegetic_music:\nN/A")
        fixed_ref = self.prompts._h3_repair_sections(ref, pipe, "ref2v")
        self.assertEqual(re.findall(r"\[Shot \d+\]", fixed_ref), ["[Shot 1]", "[Shot 2]"])
        self.assertTrue(fixed_ref.index("[Shot 1]") > fixed_ref.index("detailed_description:"))
        doubled = self.prompts._h3_repair_sections("integrated_multimodal_description:\n[Shot 1] [Shot 1] She walks.\n\noverall_soundscape:\nsurf", pipe, "t2v")
        self.assertEqual(doubled.count("[Shot 1]"), 1)
        inline = self.prompts._h3_repair_sections("integrated_multimodal_description: [Shot 1] She walks.\n\noverall_soundscape: surf", pipe, "t2v")
        self.assertEqual(re.findall(r"\[Shot \d+\]", inline), ["[Shot 1]"])
        odd = self.prompts._h3_repair_sections("integrated_multimodal_description:\n[SHOT 2: close] She walks. [Shot  3 ] She stops.\n\noverall_soundscape:\n[Shot 1] surf", pipe, "t2v")
        self.assertEqual(re.findall(r"\[Shot \d+\]", odd), ["[Shot 1]", "[Shot 2]"])
        self.assertNotIn("[Shot 1] surf", odd)
        self.assertEqual(self.prompts._H3_AGE_ECHO.sub("", "A woman aged exactly as specified in the request walks."), "A woman walks.")
        self.assertEqual(self.prompts._H3_AGE_ECHO.sub("", "A man, aged as specified in the request, sits."), "A man sits.")

    def test_pov_camera_text_only_mentions_a_vulva_for_penetrative_actions(self):
        library = self.prompts._library("h3_actions")
        oral = library.brief("Oral - blowjob, from the side", library.POV_A, ("a woman", "a man", ""), "")
        self.assertIn("STRICT POV", oral)
        for word in ("labia", "perineum"):
            self.assertNotIn(word, oral)
        penetrative = next(label for label in library.labels() if library.penetration_modes(label))
        vaginal = library.brief(penetrative, library.POV_B, ("a woman", "a man", ""), "", "vaginal")
        self.assertIn("runs straight into Subject 1's vulva: the labia part", vaginal)
        self.assertIn("runs straight into Subject 1's anus", library.brief(penetrative, library.POV_B, ("a woman", "a man", ""), "", "anal"))
        self.assertIn("which hole", vaginal)
        for label in ("Oral - blowjob, from the side", "Hands - handjob", "Solo - standing, still"):
            text = library.brief(label, library.ANY_CAMERA, ("a woman", "a man", ""), "")
            for gone in ("which hole", "hips drive", "drawn back until", "goes into Subject"):
                self.assertNotIn(gone, text, label)
        self.assertEqual(library.default_camera("Oral - blowjob, kneeling"), library.SIDE)
        self.assertIn(library.POV_A, library.cameras("Oral - blowjob, kneeling"))
        self.assertNotIn("already in progress", library.brief("Solo - standing, still", library.ANY_CAMERA, ("a woman", "", ""), ""))
        self.assertIn("one steady rhythm", library.brief("Hands - handjob", library.ANY_CAMERA, ("a woman", "a man", ""), ""))
        self.assertNotIn("vulva, vagina", library.brief("Oral - blowjob, from the side", library.ANY_CAMERA, ("a woman", "a man", ""), ""))
        self.assertIn("vulva, vagina", library.brief("Oral - cunnilingus", library.ANY_CAMERA, ("a woman", "a man", ""), ""))

    def test_h3_description_loses_genitals_the_action_never_involves(self):
        oral = ("Subject 1 kneels and takes the erect penis into the mouth.\nSubject 1 is female: never a penis; Subject 2 is male: erect penis and balls, never a vulva. "
                "Subject 1 never grows a penis and Subject 2 never gets a vagina.")
        text = ("integrated_multimodal_description:\n[Shot 1] She takes the shaft into her mouth, her vulva exposed and labia parted. The man stands still.\n\n"
                "overall_soundscape:\nHer vulva is wet, the sound is soft.")
        fixed = self.prompts._grounded_h3(text, oral)
        self.assertIn("She takes the shaft into her mouth. The man stands still.", fixed)
        self.assertNotIn("labia", fixed)
        self.assertIn("overall_soundscape:\nHer vulva is wet", fixed)
        involved = oral.replace("female: never a penis", "female: vulva, vagina and clitoris, never a penis")
        self.assertEqual(self.prompts._grounded_h3(text, involved).count("vulva"), 2)

    def test_a_free_hand_is_not_negative_wording(self):
        self.assertEqual(self.prompts.validation_issues("Her left hand rests on the knee, the other hand free, fingers loose, eyes on the lens, hair down.", "krea2"), [])
        self.assertTrue(self.prompts._NEGATIVE.search("a watermark-free picture"))

    def test_penetrative_motion_never_asks_for_the_shaft_to_leave_and_a_pull_out_in_the_text_is_flagged(self):
        library = self.prompts._library("h3_actions")
        penetrative = next(label for label in library.labels() if library.penetration_modes(label))
        text = library.brief(penetrative, library.ANY_CAMERA, ("a woman", "a man", ""), "")
        self.assertNotIn("only the glans touches the entrance", text)
        self.assertIn("never leaves the named hole", text)
        self.assertTrue(self.prompts._LEAVES_THE_BODY.search("He pulls out completely, then pushes back in."))
        self.assertTrue(self.prompts._LEAVES_THE_BODY.search("The shaft slips out of her."))
        self.assertTrue(self.prompts._LEAVES_THE_BODY.search("His penis leaves her vagina for a moment."))
        self.assertFalse(self.prompts._LEAVES_THE_BODY.search("He pushes in and out in short strokes, the glans staying inside her."))

    def test_male_anatomy_anchor_covers_every_action_with_a_man_and_scrotum_as_vulva_is_flagged(self):
        library = self.prompts._library("h3_actions")
        for label in ("Oral - blowjob, from the side", "Hands - handjob", "Solo - male, jerking off", "Position - doggy style"):
            text = library.brief(label, library.ANY_CAMERA, ("a woman", "a man", ""), "")
            self.assertIn("loose rounded pouch of wrinkled skin", text, label)
        search = self.prompts._SCROTUM_AS_VULVA.search
        self.assertTrue(search("His scrotum has a slit down the middle like a vulva."))
        self.assertTrue(search("the balls parted into labia"))
        self.assertFalse(search("His scrotum slaps against her vulva with every stroke."))
        self.assertFalse(search("His balls swing between her thighs, her vulva spread."))

    def test_a_long_idea_gets_scaled_limits_a_clear_request_frame_and_a_dropped_facts_report(self):
        idea = ("the same exact girl from the provided image but now fully naked, petite uni student young adult girl that is cute with small breasts bent over a desk in a classroom "
                "full of students, she is naked and being taken from behind by her teacher while panting and blushing from embarrassment, her toes barely reaching the ground and curling, "
                "other students staring at the girl and the teacher having sex, class in session, realistic size difference between the girl and the professor with him being older")
        edit = self.service.PROMPTFORGE_PRESETS["Krea 2 Edit"]["text"]
        fitted = self.prompts._fit_to_idea(edit, idea)
        self.assertIn("usually 140-", fitted); self.assertNotIn("100-200 words", fitted)
        self.assertNotIn("two or three props", fitted); self.assertNotIn("four arms, four legs", fitted)
        self.assertIn("small whole figures", fitted)
        short_idea = self.prompts._fit_to_idea(edit, "a girl on a bed")
        self.assertIn("usually 140-380 words, more when the request has more facts", short_idea)
        self.assertIn("four arms, four legs", short_idea)
        short = "The same person as the photo: petite build, long dark hair. She is nude on a desk, a man behind her, soft light, three-quarter view."
        missing = self.prompts._dropped_facts(idea, short)
        for word in ("classroom", "students", "blushing", "toes", "panting"):
            self.assertIn(word, missing)
        self.assertNotIn("naked", missing)
        full = short + " The classroom of students stares, she is blushing and panting, her toes curling, her teacher behind her."
        self.assertEqual([w for w in self.prompts._dropped_facts(idea, full) if w in ("classroom", "students", "blushing", "toes", "panting", "teacher")], [])
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text=idea).args[0]
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value=short) as generate:
            result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="1").args[0]
        self.assertEqual(generate.call_count, 1)                      # measured, never retried
        self.assertIn("classroom", result["artifacts"]["writer"]["attempts"][0]["dropped_facts"])
        user = generate.call_args_list[0].kwargs["user_prompt"]
        self.assertTrue(user.startswith("Write the prompt for this request."))
        self.assertIn("Request:\n" + idea, user)

    def test_an_ideas_sound_and_music_fields_reach_the_h3_writer(self):
        written = ("subject_definitions:\n<Subject 1> is a robot.\n\nsummary:\nA robot walks.\n\nretention_analysis:\n<Subject 1> (appears in ): fully_preserved - all.\n\n"
                   "detailed_description:\n[Shot 1] The robot walks.\n\noverall_soundscape:\nsteps.\n\nnon_diegetic_music:\nN/A")
        base = self.contracts.new_pipe("minimax_h3")
        for fields, expected in (({"soundscape": "rain on a tin roof", "music": "slow cello"}, True), ({"soundscape": "", "music": "N/A"}, False)):
            pipe = self.prompts.H3Prompt.execute(base, source="idea", text="a robot walks", **fields).args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value=written) as generate:
                self.prompts.H3PromptWriter.execute(pipe, writer_model={}, retries="off").args[0]
            for call in generate.call_args_list:
                user = call.kwargs["user_prompt"]
                self.assertEqual("Sound direction, binding: rain on a tin roof" in user, expected)
                self.assertEqual("Music direction, binding: slow cello" in user, expected)
            if expected:
                # the dedicated sound call is told they are binding
                self.assertTrue(any("directions in the brief are binding" in call.kwargs["user_prompt"] for call in generate.call_args_list))

    def test_a_negative_can_go_to_the_encoder_only_the_writer_only_or_both(self):
        written = "A red barn in a field at noon, sharp and clean, a small tractor beside it."
        for target, encoded, avoided in (("writer and encoder", True, True), ("encoder only", True, False), ("writer only", False, True)):
            pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a red barn", negative="blurry, watermark", negative_goes_to=target).args[0]
            settings = pipe["settings"]["prompt"]
            self.assertEqual(settings["negative"], "blurry, watermark" if encoded else "", target)
            self.assertEqual(settings["avoid"], "blurry, watermark" if avoided else "", target)
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value=written) as generate:
                result = self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="off").args[0]
            self.assertEqual("The scene must not contain: blurry, watermark" in generate.call_args_list[0].kwargs["system_prompt"], avoided, target)
            # the encoder always gets the setting as written, never the writer's rewording
            self.assertEqual(result["settings"]["prompt"]["negative"], "blurry, watermark" if encoded else "")
        # a workflow saved before the setting existed can hold an empty value there: it means both
        legacy = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a red barn", negative="blurry", negative_goes_to="").args[0]
        self.assertEqual((legacy["settings"]["prompt"]["negative"], legacy["settings"]["prompt"]["avoid"]), ("blurry", "blurry"))

    def test_the_prompt_writer_holds_the_model_choice_and_later_nodes_find_it(self):
        written = "A red barn in a field at noon, sharp and clean."
        config = {"source": "GGUF", "gguf_model": "[gguf] [LOCAL Q4] [VISION] Qwen Test 9B"}
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a red barn").args[0]
        with patch.object(self.service.PROMPTFORGE_Model, "build", return_value=(config, "")) as build,                 patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value=written):
            result = self.prompts.ImagePromptWriter.execute(pipe, retries="off", writer_llm="[gguf] picked", llm_quantization="q4", llm_context_size=8192).args[0]
            self.assertEqual(build.call_args.args[:5], ("[gguf] picked", "q4", 8192, "", ""))
            self.assertEqual(result["artifacts"]["writer"]["model"], "Qwen Test 9B")
            # a node further on (Sequence) writes with the same choice
            self.assertEqual(self.prompts.writer_from_pipe(result), config)
        raw = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="raw", text="a red barn").args[0]
        with patch.object(self.service.PROMPTFORGE_Model, "build", return_value=(config, "")) as build:
            kept = self.prompts.ImagePromptWriter.execute(raw, writer_llm="[gguf] picked").args[0]
            build.assert_not_called()                      # a raw prompt never loads the writer
            self.assertEqual(kept["settings"]["writer_llm"]["model"], "[gguf] picked")
        # a page that saved an empty value where the picker now is means the default model
        empty = self.prompts.ImagePromptWriter.execute(raw, writer_llm="").args[0]
        with patch.object(self.service.PROMPTFORGE_Model, "build", return_value=(config, "")) as build:
            self.prompts.writer_from_pipe(empty)
            self.assertEqual(build.call_args.args[0], self.service._DEFAULT_MODEL)

    def test_unused_camera_rules_are_dropped_and_a_long_idea_gets_a_facts_first_block(self):
        edit = self.service.PROMPTFORGE_PRESETS["Krea 2 Edit"]["text"]
        plain = self.prompts._drop_unused_camera_rules(edit, "a girl on a bed")
        self.assertNotIn("POV means the camera IS", plain)
        self.assertNotIn("Over-the-shoulder keeps", plain)
        self.assertIn("POV means the camera IS", self.prompts._drop_unused_camera_rules(edit, "a POV shot of a girl"))
        self.assertIn("Over-the-shoulder keeps", self.prompts._drop_unused_camera_rules(edit, "seen from behind"))
        pipe = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="idea", text="a classroom full of students and a blushing girl at a desk").args[0]
        with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="x") as generate:
            try:
                self.prompts.ImagePromptWriter.execute(pipe, writer_model={}, retries="off")
            except ValueError:
                pass
        system = generate.call_args_list[0].kwargs["system_prompt"]
        self.assertIn("# Priority", system)
        self.assertIn("never replace one", system)
        self.assertIn("There is no length limit", system)
        self.assertNotIn("140-380", system)
        self.assertNotIn("POV means the camera IS", system)
        self.assertIn("140-380", self.service.PROMPTFORGE_PRESETS["Krea 2 Edit"]["text"])
        self.assertEqual(self.service.OUTPUT_CAPS["krea 2 edit"], 440)



    def test_h3_clip_length_budgets_shots_and_flags_late_ones(self):
        self.assertEqual([self.prompts._shot_budget(s) for s in (3, 5.17, 8, 10.1, 15)], [1, 1, 2, 3, 5])
        self.assertIn("no timestamp", self.prompts._clip_length_line(5.17))
        self.assertIn("exactly 10.12 seconds", self.prompts._clip_length_line(10.12))
        text = "[Shot 1] a. [Shot 2] At 00:04.000, the camera cuts. [Shot 3] At 00:07.500, the camera cuts."
        self.assertEqual(self.prompts._late_shots(text, 5.17), [7.5])
        self.assertEqual(self.prompts._late_shots(text, 10), [])


    def test_h3_writer_request_carries_the_format_clip_length(self):
        h3 = self.runtime.pack.v2.h3
        for seconds, stated in ((5, "5.17"), (10, "10.12")):
            pipe = h3.H3Format.execute(self.contracts.new_pipe("minimax_h3"), seconds=seconds).args[0]
            pipe = self.prompts.H3Prompt.execute(pipe, source="idea", text="a person walks through a garden").args[0]
            with patch.object(self.service.PROMPTFORGE_PromptEnhancer, "_generate", return_value="x") as generate:
                try:
                    self.prompts.H3PromptWriter.execute(pipe, writer_model={}, retries="off")
                except ValueError:
                    pass
            asked = " ".join(str(value) for value in generate.call_args_list[0].kwargs.values())
            self.assertIn(f"The clip is exactly {stated} seconds long.", asked)
            print(f"\n{seconds} s request ends with: " + asked[asked.index("The clip is exactly"):][:230])


    def test_writer_length_is_uncapped_unless_the_user_sets_it(self):
        context = {"family": "krea2", "picture_count": 0, "video_count": 0, "audio": [], "references": [], "descriptions": [], "contact_sheet": False, "duration": 5, "orientation": "portrait", "width": 832, "height": 1216, "writer_mode": "t2i", "mode": "t2i"}
        counts = re.compile(r"\d+\s*-\s*\d+\s*(?:words|tags|environment|light tags|style tags)|Short idea: add \d")
        for preset in self.service.PROMPTFORGE_PRESETS:
            if not preset.startswith(("Krea", "MOSS", "Anima", "MiniMax", "Qwen")):
                continue
            family = dict(context, family="minimax_h3" if preset.startswith("MiniMax") else "anima" if preset.startswith("Anima") else "krea2")
            free = self.prompts._system_text(self.service, preset, family, idea="a tree")
            self.assertIsNone(counts.search(free), (preset, counts.search(free)))
            self.assertIn("There is no length limit", free)
            capped = self.prompts._system_text(self.service, preset, family, idea="a tree", length=240)
            self.assertIn("At most 240", capped, preset)
        node = next(item for item in self.prompts.ImagePromptWriter.define_schema().inputs if item.id == "length_words")
        self.assertEqual((node.id, node.default, node.optional), ("length_words", 0, True))


    def test_idea_advanced_writes_a_bound_request(self):
        import json
        from unittest import mock
        data = {"characters": [{"id": "a", "type": "female", "name": "Mira", "text": "red coat"}, {"id": "b", "type": "custom", "custom": "a wolf", "text": "grey fur"},
                               {"id": "c", "type": "male"}],
                "props": [{"id": "p", "name": "lantern", "text": ""}, {"id": "q"}],
                "background": [{"id": "g", "kind": "time", "text": "dusk, light snow"}],
                "actions": [{"id": "x", "who": ["a", "b"], "relation": "directed", "timing": "first", "text": "strokes its neck"},
                            {"id": "y", "who": ["b", "gone"], "text": ""}],
                "camera": [{"id": "k", "shot": "wide shot", "angle": "auto", "movement": "orbit", "focus": "a"}],
                "sound": [{"id": "s", "kind": "dialogue", "speaker": "a", "text": '"Good boy"'}, {"id": "t", "kind": "ambience", "text": "wind"}]}
        node = self.prompts.H3Prompt.execute(self.contracts.new_pipe("minimax_h3"), source="advanced", idea_advanced=json.dumps(data), soundscape="soft wind")
        pipe, request = node.args
        for part in ("- Time and weather: dusk, light snow.", "- Mira, a woman: red coat.", "- The wolf: grey fur.", "- The man.", "- Lantern.",
                     "1. Mira, acting on the wolf (first): strokes its neck.", "- Wide shot, orbit, focus on Mira.", 'Spoken lines:\n- Mira says: "Good boy"', "- Ambience: wind.", "Sound direction:\nsoft wind."):
            self.assertIn(part, request)
        self.assertNotIn("Prop 2", request)
        prompt = pipe["settings"]["prompt"]
        self.assertEqual((prompt["source"], prompt["origin"]), ("idea", "advanced"))
        self.assertNotIn("Characters", prompt["facts"])
        still = self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="advanced", idea_advanced=json.dumps(data), generation="image", text="ignored", text_in="keep it calm").args[1]
        self.assertIn("- keep it calm.", still)
        for part in ("orbit", "(first)", "Sound", "ignored"):
            self.assertNotIn(part, still)
        self.assertEqual(prompt["speech"], ["Good boy"])
        self.assertEqual(self.prompts._missing_speech(["Good boy"], "she says: <d>[English] Good, boy.</d>"), [])
        self.assertEqual(self.prompts._missing_speech(["Good boy"], "a good dog and a boy"), ["Good boy"])
        calls = []
        def write(*args, **kwargs):
            calls.append(args[4])
            return "A woman in a red coat strokes the neck of a grey wolf at dusk.", ""
        with mock.patch.object(self.prompts, "_write", side_effect=write):
            self.prompts.ImagePromptWriter.execute(self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="advanced", idea_advanced=json.dumps(data), generation="image").args[0], writer_model={}, retries="off")
        self.assertTrue(calls[0].startswith("This is a structured request"))
        self.assertNotIn("Numbered steps", calls[0])
        for empty in ("", "{}", '{"actions": [{"id": "x"}]}', "[1]", "{broken"):
            with self.assertRaises(ValueError):
                self.prompts.ImagePrompt.execute(self.contracts.new_pipe("krea2"), source="advanced", idea_advanced=empty)

    def test_prompt_presets_are_separate_per_source(self):
        import importlib, json, tempfile
        from unittest import mock
        from pathlib import Path
        presets = importlib.import_module(self.prompts.__name__.rsplit(".", 1)[0] + ".prompt_presets")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(presets._library, "store_dir", lambda: Path(folder)):
            old = {"a": {"source": "raw", "general_prompt": "r"}, "b": {"general_prompt": "legacy"}, "c": {"source": "action"}}
            (Path(folder) / "ideas.json").write_text(json.dumps(old))
            self.assertEqual({pool: sorted(found) for pool, found in presets.read().items()}, {"raw": ["a"], "idea": ["b"], "advanced": [], "action": ["c"]})
            presets.change("idea", "a", {"general_prompt": "i"})
            self.assertEqual(presets.read()["raw"]["a"]["general_prompt"], "r")
            presets.change("raw", "a")
            self.assertEqual((presets.read()["raw"], presets.read()["idea"]["a"]["general_prompt"]), ({}, "i"))
            self.assertEqual(json.loads((Path(folder) / "ideas.json").read_text()), old)
            (Path(folder) / "prompt_presets.json").write_text("{broken")
            with self.assertRaises(ValueError):
                presets.change("raw", "z", {})
            with self.assertRaises(ValueError):
                presets.change("other", "z", {})

if __name__ == "__main__":
    unittest.main()
