"""The H3 Director: a long video laid out on a timeline.

Parts are its prompt track, one render each. Pictures, videos and sounds are assets: a reference applies to the whole video,
a clip on a track is pinned to its moment. It runs the same stages a multipart chain does, so a part renders and resumes the same way.
"""
import json

import comfy.audio
from comfy_api.latest import io
from server import PromptServer

from .contracts import schema, PIPE, ensure_pipe, evolve
from .h3 import H3Format, H3References, H3SamplingSettings, H3UpscaleSettings, checked, video_at_24, _frame_format
from .h3_sequence import H3Continuity, H3Parts, H3Sequence, layout, part_pipe, run_sequence, writer_brief, written
from .performance import H3Speedup, Performance
from .prompting import NEGATIVE_TARGETS, WRITER_OPTIONS, H3PromptWriter, _store_prompt, _writer_choice
from .refs import ReferenceManager, parse, _load
from . import focus, h3_plan, media

Pipe = io.Custom(PIPE)
Writer = io.Custom("PROMPTFORGE_V2_WRITER_MODEL")


def settings_for(node, values):
    """The node's own defaults with the values saved on the Director over them; the seed is the Director's."""
    kwargs = {}
    for item in node.define_schema().inputs:
        default = getattr(item, "default", None)
        if default is None and isinstance(item, io.Combo.Input):
            default = item.options[0]
        if item.id != "seed" and (item.id in values or default is not None):
            kwargs[item.id] = values.get(item.id, default)
    return kwargs


def timeline_clips(clips, assets):
    """The track clips whose asset still exists and is switched on."""
    return [(clip, assets[clip["asset"]]) for clip in clips if clip.get("asset") in assets and assets[clip["asset"]].get("enabled", True)]


def load_asset(item, sam3_checkpoint, loaded, cache):
    """(picture, video at 24 fps or sound; the video's soundtrack) of an asset, loaded once."""
    if item["id"] not in cache:
        entry = _load(ensure_pipe(None), item, sam3_checkpoint, loaded)[1]
        if entry["kind"] == "video":
            cache[item["id"]] = (video_at_24(entry["data"], entry["fps"]), entry["audio"])
        else:
            cache[item["id"]] = (entry["data"], None)
    return cache[item["id"]]


def cut_sound(audio, start, seconds):
    rate = audio["sample_rate"]
    wave = audio["waveform"][..., round(start * rate):round((start + seconds) * rate)]
    return dict(audio, waveform=wave.clone()) if wave.shape[-1] >= rate // 10 else None


def pin_clips(pipe, clips, lead, load, extra):
    """The plan with every track clip pinned into the parts it falls in, and the media those pins read."""
    plan = [dict(part) for part in pipe["settings"]["parts"]["plan"]]
    spans = layout(pipe, lead)
    total = sum(span[1] for span in spans)
    held = {}

    def pin(index, kind, frame, key, note, stamp, **data):
        held[key] = data
        plan[index].setdefault("guides", []).append({"kind": kind, "frame": frame, "media": key, "note": note, "stamp": stamp})

    for clip, item in clips:
        track = clip["track"]
        if clip.get("use") == "continue":
            continue
        note = item.get("description", "").strip()
        stamp = [item["file"], media.changed(item["file"]), {name: item[name] for name in focus.DEFAULTS if name in item}]
        begin = max(0, min(total - 1, round(clip["start"] * 24)))
        end = total if track == "picture" else min(total, begin + max(1, round(clip["length"] * 24)))
        for index, (start, frames, _) in enumerate(spans):
            low, high = max(begin, start), min(end, start + frames)
            if track == "picture":
                if start <= begin < start + frames:
                    pin(index, "picture", begin - start, f"{clip['id']}:{index}", note, stamp, image=load(item)[0][:1])
                continue
            if high <= low:
                continue
            offset = clip.get("trim", 0) + (low - begin) / 24
            data = {}
            if track == "video":
                video, sound = load(item)
                frames_here = video[round(offset * 24):round(offset * 24) + high - low]
                if not frames_here.shape[0]:
                    continue
                data["image"] = frames_here.clone()
                if clip.get("sound", True) and sound is not None:
                    data["audio"] = cut_sound(sound, offset, (high - low) / 24)
            else:
                data["audio"] = cut_sound(load(item)[0], offset, (high - low) / 24)
                if data["audio"] is None:
                    continue
            pin(index, track, low - start, f"{clip['id']}:{index}", note, stamp + [offset, high - low], **data)
    # pictures wired into the node open and end the video
    for name, index, frame in (("first_frame", 0, 0), ("last_frame", len(plan) - 1, spans[-1][1] - 1)):
        if extra.get(name) is not None:
            pin(index, "picture", frame, name, "", name, image=extra[name][:1])
    return plan, held


def lay_over(audio, clips, load, lead):
    """The finished soundtrack with every clip set to play as it is put over what the model made."""
    rate = audio["sample_rate"]
    wave = audio["waveform"].clone()
    for clip, item in clips:
        if clip["track"] != "audio" or clip.get("use") != "exact":
            continue
        source = load(item)[0]
        part = cut_sound(source, clip.get("trim", 0), clip["length"])
        start = round((lead / 24 + clip["start"]) * rate)
        if part is None or start >= wave.shape[-1]:
            continue
        new = comfy.audio.resample(part["waveform"], part["sample_rate"], rate).to(wave)[..., :wave.shape[-1] - start]
        if new.shape[1] != wave.shape[1]:
            new = new.mean(1, keepdim=True).expand(-1, wave.shape[1], -1)
        weight = wave.new_ones(new.shape[-1])
        edge = min(round(.03 * rate), new.shape[-1] // 2)
        weight[:edge] = wave.new_tensor(range(edge)) / max(1, edge)
        weight[new.shape[-1] - edge:] = weight[:edge].flip(0)
        span = wave[..., start:start + new.shape[-1]]
        span.copy_(span * (1 - weight) + new * weight)
    return dict(audio, waveform=wave)


def fill_blanks(pipe, referenced, planned):
    """The plan's sound, music and reference descriptions where the user left them empty: (pipe, what was filled, for the page to keep)."""
    prompt = dict(pipe["settings"]["prompt"])
    filled = {"notes": {}, "assets": {}}
    for name in ("soundscape", "music"):
        if prompt.get(name, "") in ("", "N/A") and planned.get(name, "") not in ("", "N/A"):
            prompt[name] = filled["notes"][name] = planned[name]
    pipe = evolve(pipe, section="prompt", settings=prompt)
    found = planned.get("references", {})
    for item in referenced:
        if not item.get("description", "").strip() and found.get(item["name"].lower()):
            filled["assets"][item["id"]] = found[item["name"].lower()]
    if filled["assets"]:
        names = {item["name"]: filled["assets"][item["id"]] for item in referenced if item["id"] in filled["assets"]}
        references = pipe["settings"]["references"]
        described = [dict(entry, description=names.get(entry["name"], entry["description"])) for entry in references["descriptions"]]
        pipe = evolve(pipe, section="references", settings=dict(references, descriptions=described))
    return pipe, filled


class H3Director(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return schema("H3", "DIRECTOR", "Director",
                      description="A long MiniMax H3 video on a timeline: parts with their prompts, reference assets, pictures, videos and sounds pinned to moments, "
                                  "and every setting for rendering, joining, writing and review.",
                      inputs=[Pipe.Input("pipe", optional=True),
                              io.Int.Input("seed", default=0, min=0, max=0xffffffffffffffff, control_after_generate=True,
                                           tooltip="The first part's seed; later parts count up from it unless a part has its own."),
                              io.String.Input("parts_json", default='[{"text":"", "seconds":5}]', multiline=True),
                              io.String.Input("story", default="", multiline=True, tooltip="What holds for every part: who is who, the look, the place."),
                              io.String.Input("settings", default="{}", multiline=True, tooltip="The timeline's clips and every setting the node's panel shows, as JSON."),
                              io.String.Input("notes", default="{}", multiline=True, tooltip="Negative prompt, soundscape and music, as JSON."),
                              io.String.Input("items", default="[]", multiline=True, tooltip="The assets, as JSON."),
                              io.Combo.Input("sam3_checkpoint", options=focus.checkpoints(), default="auto", tooltip="Used by assets whose Focus is on."),
                              Writer.Input("writer_model", optional=True),
                              io.Image.Input("first_frame", optional=True), io.Image.Input("last_frame", optional=True),
                              io.Image.Input("source_video", optional=True, tooltip="24 fps frames the first part goes on from."), io.Audio.Input("source_audio", optional=True),
                              Pipe.Input("resume", optional=True)],
                      outputs=[Pipe.Output("pipe"), io.Image.Output("images"), io.Audio.Output("audio"), io.String.Output("report")],
                      hidden=[io.Hidden.unique_id, io.Hidden.prompt])

    @classmethod
    def fingerprint_inputs(cls, settings="{}", items="[]", **kwargs):
        run_name = json.loads(settings).get("run", {}).get("run_name", "")
        return f"{H3Sequence.fingerprint_inputs(run_name)}|{ReferenceManager.fingerprint_inputs(items)}"

    @classmethod
    def execute(cls, pipe=None, seed=0, parts_json='[{"text":"", "seconds":5}]', story="", settings="{}", notes="{}", items="[]",
                sam3_checkpoint="auto", writer_model=None, first_frame=None, last_frame=None, source_video=None, source_audio=None, resume=None):
        saved, notes = json.loads(settings), json.loads(notes)
        pipe = checked(ensure_pipe(pipe, family="minimax_h3"))
        # a settings node before the Director holds its section; what the Director saved is used where there is none
        given = set(pipe["settings"])
        if "performance" in saved and "performance" not in given:
            pipe = Performance.execute(pipe, **settings_for(Performance, saved["performance"])).args[0]
        if "speedup" in saved and "speedup" not in given:
            pipe = H3Speedup.execute(pipe, **settings_for(H3Speedup, saved["speedup"])).args[0]
        entries = parse(items)
        clips = timeline_clips(saved.get("timeline", {}).get("clips", []), {item["id"]: item for item in entries if "id" in item})
        # an asset is a reference for the whole video unless it was only put on a track
        referenced = [item for item in entries if item.get("ref", True) and item.get("enabled", True)]
        cache, loaded = {}, {}

        def load(item):
            return load_asset(item, sam3_checkpoint, loaded, cache)

        if referenced:
            pipe = ReferenceManager.execute(pipe, items=json.dumps(referenced), sam3_checkpoint=sam3_checkpoint).args[0]
        opening = first_frame
        if opening is None:
            opening = next((load(item)[0][:1] for clip, item in clips if clip["track"] == "picture" and clip["start"] < .05), None)
        if "format" not in given:
            pipe = H3Format.execute(pipe, image=opening, seed=seed % 2**32, **settings_for(H3Format, saved.get("format", {}))).args[0]
        references = settings_for(H3References, saved.get("references", {}))
        references["mode"] = "ref2v" if referenced else "t2v"
        pipe = H3References.execute(pipe, **references).args[0]
        fmt = pipe["settings"]["format"]
        if not referenced and opening is not None and references["frame_fit"] == "match first frame" and not fmt.get("closest"):
            pipe = _frame_format(pipe, opening)

        lead, lead_sound = source_video, source_audio
        for clip, item in clips:
            if clip.get("use") == "continue" and lead is None:
                video, sound = load(item)
                start = clip.get("trim", 0)
                lead = video[round(start * 24):round((start + clip["length"]) * 24)].clone()
                lead_sound = cut_sound(sound, start, lead.shape[0] / 24) if sound is not None else None
        if lead is not None:
            pipe = evolve(pipe, artifacts={"lead_video": lead, "lead_audio": lead_sound})

        negative, target = notes.get("negative", ""), notes.get("negative_goes_to", NEGATIVE_TARGETS[0])
        pipe = _store_prompt(pipe, notes.get("source", "raw"), "", "" if target == "writer only" else negative,
                             "" if target == "encoder only" else negative, soundscape=notes.get("soundscape", ""), music=notes.get("music", "N/A"))
        if "writer_options" not in given:
            writer = settings_for(H3PromptWriter, saved.get("writer", {}))
            pipe = evolve(pipe, section="writer_llm", settings=_writer_choice(
                *(writer.get(name) for name in ("writer_llm", "llm_quantization", "llm_context_size", "llm_local_path", "llm_mmproj_path",
                                                "llm_backend", "api_url", "api_key", "api_type", "api_model", "api_model_custom"))))
            pipe = evolve(pipe, section="writer_options", settings={name: writer[name] for name in WRITER_OPTIONS if name in writer})

        if "sampling" in given:
            stages = pipe["settings"]["sampling"]
            pipe = evolve(pipe, section="sampling", settings={"first": dict(stages["first"], seed=seed), "refine": dict(stages["refine"], seed=(seed + 7) % 2**64)})
        else:
            pipe = H3SamplingSettings.execute(pipe, seed=seed, **settings_for(H3SamplingSettings, saved.get("sampling", {}))).args[0]
        if "upscale" not in given:
            pipe = H3UpscaleSettings.execute(pipe, **settings_for(H3UpscaleSettings, saved.get("upscale", {}))).args[0]
        node_id = cls.hidden.unique_id if cls.hidden else None
        run = settings_for(H3Sequence, saved.get("run", {}))
        auto = saved.get("auto", {})
        # one prompt for the whole video is the way in, unless parts were already written by hand
        automatic = auto.get("on", not any(part.get("text") for part in json.loads(parts_json)))
        if automatic:
            script = auto.get("script", "").strip()
            if not script:
                raise ValueError("Write the video prompt in the Director first.")
            run["review"] = saved.get("run", {}).get("review", True)
            plan_story = auto.get("plan_story", "")
            # plan_mode: "each run" (default) re-plans every run, "lock" reuses the plan on the timeline,
            # "keep" re-plans now and leaves the new plan for the next runs. Only "lock" keeps the old plan.
            plan_mode = auto.get("plan_mode", "each run")
            reuse = plan_mode == "lock" and auto.get("planned") is True
            if not reuse:
                about = [f"{item['name']}: {item.get('description', '')}" for item in referenced]
                about += [f"at {clip['start']:.1f} s the {clip['track']} shows: {item.get('description') or item['name']}" for clip, item in clips]
                typed = evolve(pipe, section="parts", settings={"story": story.strip()})
                planned = h3_plan.plan(node_id, typed, auto, about, seed, writer_model)
                plan_story, auto = h3_plan.story_of(planned), dict(auto, plan_about=planned.get("about", ""))
                parts_json = json.dumps(planned["parts"])
                pipe, filled = fill_blanks(pipe, referenced, planned)
                if node_id is not None:
                    PromptServer.instance.send_sync("promptforge.v2.plan", {"node": str(node_id), "parts": planned["parts"], "plan_story": plan_story,
                                                    "plan_about": auto["plan_about"], "filled": filled}, PromptServer.instance.client_id)
            story = "\n".join(text for text in (story.strip(), plan_story) if text)
        pipe = H3Parts.execute(pipe, parts_json, saved.get("parts", {}).get("seed_policy", "increment"), story).args[0]
        if automatic:
            pipe = evolve(pipe, section="parts", settings=dict(pipe["settings"]["parts"], outline=True))
        pipe = H3Continuity.execute(pipe, **settings_for(H3Continuity, {"memory_frames": 3, **saved.get("continuity", {})})).args[0]
        lead_frames = 0 if lead is None else lead.shape[0]
        plan, held = pin_clips(pipe, clips, lead_frames, load, {"first_frame": first_frame, "last_frame": last_frame})
        pipe = evolve(pipe, section="parts", settings=dict(pipe["settings"]["parts"], plan=plan), artifacts={"timeline_media": held})
        replayed = layout(pipe, lead_frames)[0][2]
        if run.get("prompts_only"):
            report, prompts, previous = [], [], None
            for index, part in enumerate(plan):
                working, overlap = part_pipe(pipe, index, None)
                seed = part.get("seed", (pipe["settings"]["sampling"]["first"]["seed"] + index) % 2**64)
                prompted = written(working, part, writer_brief(pipe, index, prompts, overlap), writer_model, seed)
                text = prompted["artifacts"]["text"]
                report.append(f"Part {index + 1}/{len(plan)}:\n{text}")
                prompts.append({"artifacts": {"text": text, "writer": prompted["artifacts"].get("writer")}})
                previous = prompts[-1]
            return io.NodeOutput(evolve(pipe, artifacts={"sequence_report": report}), None, None, "\n\n".join(report),
                                 ui={"promptforge_prompts": [entry["artifacts"]["text"] for entry in prompts]})
        # the first pass is decoded and kept only when a First Pass Preview node is there to show it
        keep_first = any(entry.get("class_type") == "PROMPTFORGE_V2_H3_FIRST_PASS_PREVIEW" and entry["inputs"].get("enabled", True)
                         for entry in (cls.hidden.prompt if cls.hidden and cls.hidden.prompt else {}).values())
        result, images, audio, report = run_sequence(node_id, pipe, run["max_parts"], keep_first, resume, writer_model, run["run_name"],
                                                     run["review"], automatic and auto.get("ask_prompts", True)).args
        audio = lay_over(audio, clips, load, replayed)
        prompts = [part["artifacts"]["text"] for part in result["artifacts"]["sequence_parts"]]
        return io.NodeOutput(evolve(result, artifacts={"audio": audio}), images, audio, report, ui={"promptforge_prompts": prompts})


NODES = [H3Director]
NODE_CLASS_MAPPINGS = {node.define_schema().node_id: node for node in NODES}
NODE_DISPLAY_NAME_MAPPINGS = {node.define_schema().node_id: node.define_schema().display_name for node in NODES}
