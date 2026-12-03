"""The H3 Director: references, parts and every setting of a multipart video on one node.

It runs the same nodes a multipart chain does, in the same order, so a part renders and resumes exactly as it does there.
"""
import json

from comfy_api.latest import io

from .contracts import schema, PIPE, ensure_pipe, evolve
from .h3 import H3Format, H3References, H3SamplingSettings, H3UpscaleSettings, checked
from .h3_sequence import H3Continuity, H3Parts, H3Sequence, run_sequence
from .performance import H3Speedup, Performance
from .prompting import NEGATIVE_TARGETS, H3PromptWriter, _store_prompt, _writer_choice
from .refs import ReferenceManager, parse
from . import focus

Pipe = io.Custom(PIPE)
Writer = io.Custom("PROMPTFORGE_V2_WRITER_MODEL")
# what the reference board's pictures are in the modes that work from frames
FRAMES = {"i2v": ("first",), "l2v": ("last",), "fl2v": ("first", "last")}
WRITER_OPTIONS = ("writer_preset", "style_prefix", "max_tokens", "temperature", "top_p", "top_k", "repetition_penalty", "presence_penalty", "thinking", "checks", "retries",
                  "length_words", "thinking_tokens", "agentic", "revisions")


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


class H3Director(io.ComfyNode):
    @classmethod
    def define_schema(cls):
        return schema("H3", "DIRECTOR", "Director",
                      description="A long MiniMax H3 video on one node: references, the story, one card per part, size, sampling, how parts join, the writer, saving and review.",
                      inputs=[Pipe.Input("pipe", optional=True),
                              io.Int.Input("seed", default=0, min=0, max=0xffffffffffffffff, control_after_generate=True,
                                           tooltip="The first part's seed; later parts count up from it unless a part has its own."),
                              io.String.Input("parts_json", default='[{"text":"", "seconds":5}]', multiline=True),
                              io.String.Input("story", default="", multiline=True, tooltip="What holds for every part: who is who, the look, the place."),
                              io.String.Input("settings", default="{}", multiline=True, tooltip="Every setting the node's panel shows, as JSON."),
                              io.String.Input("notes", default="{}", multiline=True, tooltip="Negative prompt, soundscape and music, as JSON."),
                              io.String.Input("items", default="[]", multiline=True),
                              io.Combo.Input("sam3_checkpoint", options=focus.checkpoints(), default="auto", tooltip="Used by references whose Focus is on."),
                              Writer.Input("writer_model", optional=True),
                              io.Image.Input("first_frame", optional=True), io.Image.Input("last_frame", optional=True),
                              io.Image.Input("source_video", optional=True), io.Audio.Input("source_audio", optional=True),
                              Pipe.Input("resume", optional=True)],
                      outputs=[Pipe.Output("pipe"), io.Image.Output("images"), io.Audio.Output("audio"), io.String.Output("report")],
                      hidden=[io.Hidden.unique_id])

    @classmethod
    def fingerprint_inputs(cls, settings="{}", items="[]", **kwargs):
        run_name = json.loads(settings).get("run", {}).get("run_name", "")
        return f"{H3Sequence.fingerprint_inputs(run_name)}|{ReferenceManager.fingerprint_inputs(items)}"

    @classmethod
    def execute(cls, pipe=None, seed=0, parts_json='[{"text":"", "seconds":5}]', story="", settings="{}", notes="{}", items="[]",
                sam3_checkpoint="auto", writer_model=None, first_frame=None, last_frame=None, source_video=None, source_audio=None, resume=None):
        saved, notes = json.loads(settings), json.loads(notes)
        pipe = checked(ensure_pipe(pipe, family="minimax_h3"))
        if "performance" in saved:
            pipe = Performance.execute(pipe, **settings_for(Performance, saved["performance"])).args[0]
        if "speedup" in saved:
            pipe = H3Speedup.execute(pipe, **settings_for(H3Speedup, saved["speedup"])).args[0]
        references = settings_for(H3References, saved.get("references", {}))
        if references["mode"] in ("ref2v", "continue") and parse(items):
            pipe = ReferenceManager.execute(pipe, items=items, sam3_checkpoint=sam3_checkpoint).args[0]
        elif references["mode"] in FRAMES and parse(items):
            # the board's pictures are the frames, in order; a wired input wins
            pictures = ReferenceManager.execute(pipe, items=items, sam3_checkpoint=sam3_checkpoint).args[0]["artifacts"]["reference_images"]
            frames = dict(zip(FRAMES[references["mode"]], pictures))
            first_frame = frames.get("first") if first_frame is None else first_frame
            last_frame = frames.get("last") if last_frame is None else last_frame
        pipe = H3Format.execute(pipe, image=first_frame, seed=seed % 2**32, **settings_for(H3Format, saved.get("format", {}))).args[0]
        pipe = H3References.execute(pipe, first_frame=first_frame, last_frame=last_frame, reference_video=source_video,
                                    reference_audio=source_audio, **references).args[0]

        negative, target = notes.get("negative", ""), notes.get("negative_goes_to", NEGATIVE_TARGETS[0])
        pipe = _store_prompt(pipe, notes.get("source", "raw"), "", "" if target == "writer only" else negative,
                             "" if target == "encoder only" else negative, soundscape=notes.get("soundscape", ""), music=notes.get("music", "N/A"))
        writer = settings_for(H3PromptWriter, saved.get("writer", {}))
        pipe = evolve(pipe, section="writer_llm", settings=_writer_choice(
            *(writer.get(name) for name in ("writer_llm", "llm_quantization", "llm_context_size", "llm_local_path", "llm_mmproj_path"))))
        pipe = evolve(pipe, section="writer_options", settings={name: writer[name] for name in WRITER_OPTIONS if name in writer})

        pipe = H3SamplingSettings.execute(pipe, seed=seed, **settings_for(H3SamplingSettings, saved.get("sampling", {}))).args[0]
        pipe = H3UpscaleSettings.execute(pipe, **settings_for(H3UpscaleSettings, saved.get("upscale", {}))).args[0]
        pipe = H3Parts.execute(pipe, parts_json, saved.get("parts", {}).get("seed_policy", "increment"), story).args[0]
        pipe = H3Continuity.execute(pipe, **settings_for(H3Continuity, saved.get("continuity", {}))).args[0]
        run = settings_for(H3Sequence, saved.get("run", {}))
        return run_sequence(cls.hidden.unique_id if cls.hidden else None, pipe, run["max_parts"], run["save_first_pass"], resume,
                            writer_model, run["run_name"], run["review"])


NODES = [H3Director]
NODE_CLASS_MAPPINGS = {node.define_schema().node_id: node for node in NODES}
NODE_DISPLAY_NAME_MAPPINGS = {node.define_schema().node_id: node.define_schema().display_name for node in NODES}
