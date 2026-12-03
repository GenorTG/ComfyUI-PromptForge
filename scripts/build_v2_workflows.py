#!/usr/bin/env python3
"""Build blank UI/API pairs from registered ComfyUI object_info, without model execution."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PIPE = "PROMPTFORGE_V2_PIPE"
PREFIX = "PROMPTFORGE_V2_"
GROUPS = ["01 Models & LoRAs", "02 Intent & References", "03 Prompt & Review",
          "04 Format & Sampling", "06 Encode & Sample", "07 Refine & Decode", "08 Optional RIFE", "09 Inspect & Save",
          "05 Performance & Preview"]
GAP = 56
SIDE_GAP = 40
GROUP_GAP = 38
ROW_GAP = 106
# stage -> (group, node title, node body): one hue per pipeline stage
GROUP_COLORS = {"01": ("#2a4a6b", "#2b5278", "#1d3347"), "02": ("#27564f", "#2a6b5f", "#1b403a"),
                "03": ("#3a5a2a", "#4a7a35", "#2c4421"), "04": ("#6b5527", "#8a6d2f", "#4a3b1b"),
                "05": ("#4a4a6b", "#5a5a8a", "#33334d"), "06": ("#6b2f2f", "#8a3b3b", "#4a2222"),
                "07": ("#5a2f6b", "#7a3b8a", "#3d2248"), "08": ("#4a4a4a", "#5a5a5a", "#333333"),
                "09": ("#2f5a6b", "#3b7a8a", "#223d48")}
NODE_SIZES = json.loads((Path(__file__).with_name("node_sizes.json")).read_text())
# geometry of the two hand-arranged workflows, and the column order every other template follows
LAYOUT = json.loads((Path(__file__).with_name("layout.json")).read_text())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def inputs(info):
    for section in ("required", "optional"):
        values = info.get("input", {}).get(section, {})
        order = info.get("input_order", {}).get(section, list(values))
        for name in order:
            yield name, values[name], section == "optional"


def is_widget(spec):
    return not spec[1].get("forceInput", False) and (isinstance(spec[0], list) or spec[0] in ("STRING", "INT", "FLOAT", "BOOLEAN", "COMBO"))


def socket_type(spec):
    return "COMBO" if isinstance(spec[0], list) else spec[0]


def default(spec):
    kind, options = spec
    if "default" in options:
        return options["default"]
    if isinstance(kind, list):
        return kind[0] if kind else "<SELECT_ARTIFACT>"
    if kind == "COMBO":
        return options.get("options", ["<SELECT_ARTIFACT>"])[0]
    return {"STRING": "", "INT": 0, "FLOAT": 0.0, "BOOLEAN": False}[kind]


class Graph:
    def __init__(self, catalogue, name, family, mode):
        self.catalogue, self.name, self.family, self.mode = catalogue, name, family, mode
        self.nodes, self.api, self.links, self.placeholders = [], {}, [], []
        self.pipe = None
        self.roles = {}

    def add(self, key, role, group, values=None, connections=None, chain=True):
        key = key if key.startswith(PREFIX) or key == "SaveImage" else PREFIX + key
        info = self.catalogue[key]
        values, connections = dict(values or {}), dict(connections or {})
        declared = {name for name, _, _ in inputs(info)}
        unknown = (values.keys() | connections.keys()) - declared
        if unknown:
            raise ValueError(f"{key}: unknown inputs {unknown}")
        if chain and "pipe" in declared and "pipe" not in connections and self.pipe is not None:
            connections["pipe"] = self.pipe
        node_id = len(self.nodes) + 1
        named, widgets, sockets, api_inputs = {}, [], [], {}
        for name, spec, optional in inputs(info):
            # Older object_info schemas omit the options dict on sockets.
            spec = (spec[0], spec[1] if len(spec) > 1 else {})
            if spec[0] == "COMFY_AUTOGROW_V3" and optional and name not in connections:
                continue
            widget = is_widget(spec)
            if widget:
                value = values.get(name, default(spec))
                named[name] = value
                widgets.append(value)
                # Current ComfyUI V3 frontend adds this control widget to
                # seed inputs even when V3 object_info omits the legacy flag.
                if spec[1].get("control_after_generate") or name == "seed" and spec[0] == "INT":
                    widgets.append("randomize")
                api_inputs[name] = value
                if isinstance(value, str) and value.startswith("<"):
                    self.placeholders.append({"node": str(node_id), "role": role, "input": name, "value": value})
            if not widget or name in connections:
                slot = {"name": name, "type": socket_type(spec), "link": None}
                if widget:
                    slot["widget"] = {"name": name}
                if optional:
                    slot["shape"] = 7
                sockets.append(slot)
            if name in connections:
                source, output = connections[name]
                link_id = len(self.links) + 1
                source_node = self.nodes[source - 1]
                source_type = source_node["outputs"][output]["type"]
                target_type = socket_type(spec)
                autogrow = target_type == "COMFY_AUTOGROW_V3"
                if not autogrow and source_type != target_type and "*" not in (source_type, target_type):
                    raise ValueError(f"{role}.{name}: {source_type} != {target_type}")
                sockets[-1]["link"] = link_id
                source_node["outputs"][output]["links"].append(link_id)
                self.links.append([link_id, source, output, node_id, len(sockets)-1, source_type])
                api_inputs[name] = {f"{name}.item_0": [str(source), output]} if autogrow else [str(source), output]
            elif not widget and not optional:
                raise ValueError(f"{role}.{name}: required socket has no link")
        output_names = info.get("output_name", info.get("output", []))
        outputs = [{"name": output_names[i], "type": kind, "links": [], "slot_index": i}
                   for i, kind in enumerate(info.get("output", []))]
        node = {"id": node_id, "type": key, "pos": [0, 0], "size": [430, 200], "flags": {},
                "order": node_id - 1, "mode": 0, "inputs": sockets, "outputs": outputs,
                "title": role.replace("_", " ").title(), "properties": {
                    "Node name for S&R": key, "promptforge_role": role,
                    "promptforge_v2_widget_values": named}, "widgets_values": widgets}
        self.nodes.append(node)
        self.roles[role] = (node_id, group)
        self.api[str(node_id)] = {"class_type": key, "inputs": api_inputs, "_meta": {"title": node["title"]}}
        if chain and PIPE in info.get("output", []):
            self.pipe = (node_id, info["output"].index(PIPE))
        return node_id

    def node_size(self, role, node):
        """The hand-arranged size of this role (own family first), else the measured default."""
        guides = ["h3_ref2v", "krea_ref2i_multi"] if self.family == "h3" else ["krea_ref2i_multi", "h3_ref2v"]
        for guide in guides:
            if role in LAYOUT["exact"][guide]["nodes"]:
                return tuple(LAYOUT["exact"][guide]["nodes"][role][2:])
        if role in ("first_frame", "last_frame"):
            return tuple(LAYOUT["exact"]["krea_ref2i_multi"]["nodes"]["reference_1"][2:])
        return tuple(NODE_SIZES[node["type"]])

    def place(self, node, label, x, y, size):
        node["pos"], node["size"] = [x, y], list(size)
        _, node["color"], node["bgcolor"] = GROUP_COLORS[label[:2]]

    def group(self, label, bounding):
        return {"title": label, "bounding": list(bounding), "color": GROUP_COLORS[label[:2]][0], "font_size": 24, "flags": {}}

    def layout(self):
        by_role = {role: (self.nodes[n - 1], group) for role, (n, group) in self.roles.items()}
        if "director" in by_role:
            return self.director_layout(by_role)
        exact = LAYOUT["exact"].get(self.name)
        if exact and set(exact["nodes"]) == set(by_role):
            for role, (node, label) in by_role.items():
                x, y, w, h = exact["nodes"][role]
                self.place(node, label, x, y, (w, h))
            return [self.group(label, bounding) for label, bounding in exact["groups"].items()]
        plans = {}
        for label in GROUPS:
            members = [role for role, (_, group) in by_role.items() if group == label]
            if not members:
                continue
            wanted = LAYOUT["columns"]["h3" if self.family == "h3" else "image"][label[:2]]
            columns = [[role for role in column if role in members] for column in wanted]
            columns = [column for column in columns if column]
            missing = [role for role in members if not any(role in column for column in columns)]
            if missing:
                raise ValueError(f"{self.name}: layout.json has no column for {missing}")
            sized = [[(role, self.node_size(role, by_role[role][0])) for role in column] for column in columns]
            widths = [max(size[0] for _, size in column) for column in sized]
            height = max(sum(size[1] for _, size in column) + GAP * (len(column) - 1) for column in sized)
            plans[label[:2]] = (label, sized, widths, sum(widths) + SIDE_GAP * (len(widths) - 1) + 32, 76 + height + 24)
        # groups 01-05 form the top row; 06-09 sit under 01-04, and the last one may reach under 05
        lefts, x = [], 28
        for column in range(5):
            top, bottom = plans.get(f"0{column + 1}"), plans.get(f"0{column + 6}")
            lefts.append(x)
            widths = [plan[3] for plan in (top, None if column == 3 and "05" in plans else bottom) if plan]
            if widths:
                x += max(widths) + GROUP_GAP
        second = max(plan[4] for key, plan in plans.items() if key < "06") + ROW_GAP
        groups = []
        for key, (label, sized, widths, width, height) in plans.items():
            left, top = lefts[(int(key) - 1) % 5], second if key >= "06" else 0
            x = left + 16
            for column, column_width in zip(sized, widths):
                y = top + 76
                for role, size in column:
                    self.place(by_role[role][0], label, x, y, size)
                    y += size[1] + GAP
                x += column_width + SIDE_GAP
            groups.append(self.group(label, (left, top, width, height)))
        return groups

    def director_layout(self, by_role):
        """A Director workflow is arranged the way `tools/workflows.py director` arranges a merged one."""
        spec = importlib.util.spec_from_file_location("workflows", ROOT / "tools/workflows.py")
        tools = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tools)
        for role, (node, label) in by_role.items():
            self.place(node, label, 0, 0, (959, 636) if role == "loras" else self.node_size(role, node))
        data = {"nodes": self.nodes, "links": self.links}
        tools.fit_heights(data)
        tools.arrange_director(data, by_role["director"][0])
        return data["groups"]

    def validate(self):
        by_id = {n["id"]: n for n in self.nodes}
        for link, source, output, target, slot, kind in self.links:
            assert by_id[source]["outputs"][output]["type"] == kind
            assert link in by_id[source]["outputs"][output]["links"]
            assert by_id[target]["inputs"][slot]["link"] == link
        preset = next(n for n in self.nodes if n["type"] == PREFIX + "PRESETS")
        reachable, pending = set(), [preset["id"]]
        while pending:
            current = pending.pop()
            if current in reachable:
                continue
            reachable.add(current)
            pending.extend(link[1] for link in self.links if link[3] == current and link[5] == PIPE)
        pipe_nodes = {n["id"] for n in self.nodes if n["id"] <= preset["id"] and any(o["type"] == PIPE for o in n["outputs"])}
        if not pipe_nodes <= reachable:
            raise ValueError(f"{self.name}: presets cannot reach pipe nodes {pipe_nodes - reachable}")
        for n in self.nodes:
            assert n["mode"] == 0
            assert n["type"] in self.catalogue
            assert n["type"].startswith(PREFIX) or n["type"] == "SaveImage"
            api_inputs = self.api[str(n["id"])]["inputs"]
            for name, value in n["properties"]["promptforge_v2_widget_values"].items():
                assert api_inputs[name] == value
            for name, spec, _ in inputs(self.catalogue[n["type"]]):
                if len(spec) < 2:
                    spec = (spec[0], {})
                if not is_widget(spec) or name not in api_inputs:
                    continue
                value = api_inputs[name]
                if isinstance(value, str) and value.startswith("<"):
                    continue
                options = spec[0] if isinstance(spec[0], list) else spec[1].get("options")
                if options is not None:
                    assert value in options, (n["type"], name, value)
                if name in ("text", "negative", "subject_1", "subject_2", "subject_3", "notes", "local_model_path", "mmproj_path"):
                    assert value in ("", "{}"), (n["type"], name, "template must be blank")
        for left in self.nodes:
            x, y = left["pos"]
            w, h = left["size"]
            for right in self.nodes[left["id"]:]:
                rx, ry = right["pos"]
                rw, rh = right["size"]
                assert x + w <= rx or rx + rw <= x or y + h <= ry or ry + rh <= y, "overlapping nodes"
        return {"registration": "passed", "links_and_types": "passed", "preset_upstream_reach": "passed",
                "ui_api_parity": "passed", "blank_content": "passed", "layout_overlap": "passed",
                "execution": "not run: blank inputs and model artifacts required"}

    def save(self, destination, template_menu):
        groups = self.layout()
        checks = self.validate()
        ui = {"last_node_id": len(self.nodes), "last_link_id": len(self.links), "nodes": self.nodes,
              "links": self.links, "groups": groups, "config": {}, "extra": {
                  "ds": {"scale": .32, "offset": [30, 30]}, "promptforge_v2": {
                      "template": self.name, "blank": True, "family": self.family, "mode": self.mode}}, "version": .4}
        write_json(destination / f"{self.name}.json", ui)
        write_json(template_menu / f"V2_{self.name}.json", ui)
        write_json(destination / f"{self.name}.api.json", self.api)
        artifacts = [{"role": item["role"], "input": item["input"], "placeholder": item["value"]}
                     for item in self.placeholders]
        notes = ["Fill blank prompt text before queueing.", "Raw mode skips writer execution; idea/action needs Writer Model."]
        if self.mode in ("edit", "transfer"):
            artifacts.append({"role": "loras", "input": "loras", "requirement": "Add the matching Krea identity/edit LoRA; stack starts empty."})
            notes.append("SAM3 automatic mask inference is untested with weights; a manual/alpha mask can replace Subject Mask.")
        if "multipart" in self.name:
            notes.append("Write both blank part cards on the Director before queueing; each part needs text and a positive length.")
        if self.family == "h3":
            notes.append("0.5 MP first pass, 2x latent upscale with a refine pass, then RIFE x2; each step has an enabled switch.")
        baselines = {"krea2": "Krea 2 turbo baseline: euler/simple, 10 steps, CFG 1, NAG off; verify against the selected checkpoint.",
                     "moss_image": "MOSS baseline from the legacy workflow: er_sde/bong_tangent, 8 steps, CFG 1 for text to image.",
                     "anima": "Anima baseline from the model card: er_sde/simple, 30 steps, CFG 4.5.",
                     "h3": "H3 baseline from the legacy workflow and quality notes: euler/beta57, 8 steps, CFG 1, shifts 0/0; second pass er_sde, 3 steps, start sigma 0.9035; the second pass is the Upscale Settings switch."}
        notes.append(baselines[self.family])
        manifest = {"template": self.name, "family": self.family, "task": self.mode,
                    "ui": f"{self.name}.json", "api": f"{self.name}.api.json", "blank": True,
                    "native_template_menu": {"file": f"V2_{self.name}.json", "intentional_ui_duplicate": True},
                    "custom_packs": ["ComfyUI-PromptForge"], "node_types": sorted({n["type"] for n in self.nodes}),
                    "roles": {role: str(value[0]) for role, value in self.roles.items()},
                    "placeholders": self.placeholders, "validation": checks, "artifacts": artifacts, "notes": notes,
                    "schema_sha256": {key: hashlib.sha256(json.dumps(self.catalogue[key], sort_keys=True).encode()).hexdigest()
                                      for key in sorted({n["type"] for n in self.nodes})}}
        write_json(destination / f"{self.name}.manifest.json", manifest)
        return manifest



def add_writer(graph, h3=False):
    writer = graph.add("WRITER_MODEL", "writer_model", GROUPS[0], chain=False)
    prompt = graph.add("H3_PROMPT" if h3 else "IMAGE_PROMPT", "prompt", GROUPS[1], {"source": "raw", "text": "", "negative": ""})
    writer_node = graph.add("H3_PROMPT_WRITER" if h3 else "IMAGE_PROMPT_WRITER", "prompt_writer", GROUPS[2],
                            connections={"writer_model": (writer, 0), "text": (prompt, 1)})
    graph.add("PROMPT_INSPECT", "prompt_review", GROUPS[2], {}, {"text": (writer_node, 1)})
    return writer, prompt


def add_end(graph, video=False, images=None, audio=None, group=GROUPS[7]):
    prefix = f"video/PromptForge/{graph.name}_second_pass" if video else f"PromptForge/{graph.name}"
    if video:
        wires = {"images": images} if images else {}
        if images and audio:
            wires["audio"] = audio
        graph.add("H3_PREVIEW_SAVE", "save_video", group,
                  {"save": True, "filename_prefix": prefix}, wires)
    else:
        graph.add("IMAGE_SAVE", "save_image", group, {"filename_prefix": prefix},
                  {"images": images} if images else None)
    graph.add("PRESETS", "presets", group, {
        "preset_name": "", "presets": '{"schema_version":2,"presets":{}}', "include_text": False})
    graph.add("RUN_INSPECT", "run_inspect", group)
    return graph


def image_graph(catalogue, name, family, task="t2i"):
    graph = Graph(catalogue, name, family, task)
    model = graph.add("IMAGE_MODEL", "model", GROUPS[0], {"family": family,
        "model": "<SELECT_DIFFUSION_MODEL>", "clip": "<SELECT_TEXT_ENCODER>", "vae": "<SELECT_IMAGE_VAE>"})
    loras = graph.add("LORA_STACK", "loras", GROUPS[0],
                      connections={"model": (model, 1), "clip": (model, 2)})
    model_out, clip_out = (loras, 1), (loras, 2)
    if task in ("edit", "transfer", "multi"):
        single = graph.add("SINGLE_LORA", "edit_lora", GROUPS[0],
                           {"lora_name": "Krea 2/tool/krea2_identity_edit_v2.safetensors"},
                           connections={"model": (loras, 1), "clip": (loras, 2)})
        model_out, clip_out = (single, 1), (single, 2)
    # Format precedes Edit Prepare; every stage remains on one upstream pipe.
    format_node = graph.add("IMAGE_FORMAT", "format", GROUPS[3],
                            {"aspect": "4:3", "orientation": "portrait", "megapixels": 1.5},
                            {"model": model_out})
    baseline = {"krea2": {"steps": 10, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple"},
                "anima": {"steps": 30, "cfg": 4.5, "sampler_name": "er_sde", "scheduler": "simple"}}.get(family, {})
    if family == "moss_image":
        baseline = {"steps": 20, "cfg": 2.0, "sampler_name": "euler", "scheduler": "normal"} if task == "edit" else \
                   {"steps": 8, "cfg": 1.0, "sampler_name": "er_sde", "scheduler": "bong_tangent"}
    loaded = []
    for index in range(2 if task in ("transfer", "multi") else 1 if task == "edit" else 0):
        loaded.append(graph.add("LOAD_IMAGE", f"reference_{index+1}", GROUPS[1],
            {"filename": f"<INPUT_REFERENCE_{index+1}.png>", "index": index+1}))
    if loaded:
        if task == "edit":
            # prepare scales the reference to the pipe format itself
            wires = {"image": (loaded[0], 1)}
            mask_image = (loaded[0], 1)
        elif task == "multi":
            wires = {"image": (loaded[0], 1), "image_b": (loaded[1], 1)}
            mask_image = (loaded[0], 1)
        else:
            scale = graph.add("IMAGE_SCALE", "reference_scale", GROUPS[1], {"use_format": True, "crop": "center"},
                              {"image": (loaded[0], 1)})
            wires = {"image": (scale, 0), "image_b": (scale, 0)}
            mask_image = (scale, 0)
        # one identity mask per reference; transfer masks its single picture for both slots
        mask_images = [(loaded[0], 1), (loaded[1], 1)] if task == "multi" else [mask_image]
        masks = []
        for index, image in enumerate(mask_images, start=1):
            subject = graph.add("SUBJECT_MASK", f"subject_mask_{index}", GROUPS[1],
                                {"checkpoint": "<SELECT_SAM3_CHECKPOINT>", "subject": "person" if task == "transfer" else "face, hair and neck"},
                                {"image": image})
            masks.append(graph.add("MASK_PREPARE", f"edit_mask_{index}", GROUPS[1], {"grow": 8, "feather": 4} if task != "transfer" else None,
                                   connections={"mask": (subject, 1)}, chain=False))
        wires["mask"] = (masks[0], 0)
        if task in ("multi", "transfer"):
            wires["mask_b"] = (masks[-1], 0)
        # references laid over the picture ("aligned") force their own scene and arms into it; "beside" keeps them out of the layout and kept both faces closest to the references ("bag" lost the likeness)
        boosts = {"edit": {"ref_boost": 4.0}, "multi": {"position": "beside", "position_a": "beside", "ref_boost": 2.0, "ref_boost_a": 2.0, "crop_to_mask": True}}.get(task, {})
        graph.add("KREA_EDIT_PREPARE", "edit_prepare", GROUPS[4], {"fit_mode": "fit", **boosts}, connections=wires)
    _, prompt = add_writer(graph)
    encode = graph.add("IMAGE_ENCODE", "encode", GROUPS[4], {"task": "edit" if loaded else "t2i"},
                       connections={"clip": clip_out, "vae": (model, 3), "model": model_out, "text": (prompt, 1),
                                  "latent": (format_node, 1)})
    # after Encode, so a new seed or step count reuses the encoded prompt instead of reloading the text encoder
    graph.add("IMAGE_SAMPLING_SETTINGS", "sampling_first", GROUPS[3], baseline)
    sample = graph.add("IMAGE_SAMPLE", "sample_first", GROUPS[4],
                       connections={"model": model_out, "positive": (encode, 1), "negative": (encode, 2), "latent": (encode, 3)})
    upscaled = graph.add("IMAGE_LATENT_UPSCALE", "latent_upscale", GROUPS[5],
                         {"method": "SesquiLSR Flux 2" if family == "moss_image" else "SesquiLSR Wan 2.1",
                          "scale": 1.41, "enabled": False},
                         connections={"latent": (sample, 1)})
    decoded = graph.add("IMAGE_DECODE", "decode", GROUPS[5],
                        connections={"vae": (model, 3), "latent": (upscaled, 1)})
    if task == "transfer":
        composite = graph.add("IMAGE_COMPOSITE", "transfer_composite", GROUPS[5], connections={
            "destination": (loaded[1], 1), "source": (decoded, 1), "mask": (masks[0], 0)}, chain=False)
        composited = graph.add("IMAGE_RESULT", "composite_result", GROUPS[5], connections={"images": (composite, 0)})
        return add_end(graph, images=(composited, 1))
    add_end(graph, images=(decoded, 1))
    return graph


def h3_graph(catalogue, name, mode, multipart=False):
    graph = Graph(catalogue, name, "h3", mode)
    model = graph.add("H3_MODEL", "model", GROUPS[0], {
        "model_name": "<SELECT_H3_DIFFUSION_MODEL>", "clip_name": "<SELECT_H3_TEXT_ENCODER>",
        "vae_name": "<SELECT_H3_VIDEO_VAE>", "audio_vae_name": "<SELECT_H3_AUDIO_VAE>"})
    loras = graph.add("LORA_STACK", "loras", GROUPS[0], {"layer_controls": "auto"},
                      {"model": (model, 1), "clip": (model, 2)})
    model_out, clip_out = (loras, 1), (loras, 2)
    if multipart:
        return director_graph(graph, mode)
    graph.add("PERFORMANCE", "performance", GROUPS[8])
    graph.add("PREVIEW_SETTINGS", "preview", GROUPS[8], {"enabled": True})
    # Sol attention on by default; GPUs without the kernel fall back to dense attention
    graph.add("H3_SPEEDUP", "speedup", GROUPS[8], {"sol_attention": True})
    graph.add("H3_FORMAT", "format", GROUPS[3], {"width": 960, "height": 544, "seconds": 5.0, "aspect": "16:9", "megapixels": 0.5})
    if mode in ("i2v", "fl2v"):
        graph.add("LOAD_IMAGE", "first_frame", GROUPS[1], {"filename": "<INPUT_FIRST_FRAME.png>", "role": "first_frame"})
    if mode in ("l2v", "fl2v"):
        graph.add("LOAD_IMAGE", "last_frame", GROUPS[1], {"filename": "<INPUT_LAST_FRAME.png>", "role": "last_frame"})
    if mode == "ref2v":
        graph.add("REFERENCES_MANAGER", "reference_board", GROUPS[1], {"items": "[]"})
    if mode == "continue":
        source = graph.add("LOAD_VIDEO", "source_video", GROUPS[1], {"filename": "<INPUT_SOURCE_VIDEO.mp4>", "role": "continue"})
        source_clip = graph.add("H3_SOURCE_CLIP", "source_clip", GROUPS[5], connections={"pipe": (source, 0)}, chain=False)
    graph.add("H3_REFERENCES", "references", GROUPS[1], {"mode": mode})
    writer, prompt = add_writer(graph, h3=True)
    graph.add("H3_SAMPLING_SETTINGS", "sampling_first_and_refine", GROUPS[3])
    upscale_model = "<SELECT_H3_FP32_LATENT_UPSCALER>"
    graph.add("H3_UPSCALE_SETTINGS", "upscale_settings", GROUPS[3],
              {"upscale_model": upscale_model, "enabled": True, "mode": "percent simplified", "percent": 200.0,
               "megapixels": 1.0})
    result = None
    if mode == "continue":
        graph.add("H3_CONTINUITY", "continuity", GROUPS[3])
    # no model wires from here on: a socket would replace the pipe's model and drop the Performance and Live Preview patches
    encode = graph.add("H3_ENCODE", "encode", GROUPS[4],
                       connections={"clip": clip_out, "vae": (model, 3), "text": (prompt, 1)})
    sample_node = graph.add("H3_SAMPLE", "sample_first", GROUPS[4],
                            connections={"positive": (encode, 1), "negative": (encode, 2), "latent": (encode, 3)})
    graph.add("H3_FIRST_PASS_PREVIEW", "first_pass_preview", GROUPS[5],
              {"enabled": True, "filename_prefix": f"video/PromptForge/{name}_first_pass"},
              connections={"pipe": (sample_node, 0)})
    upscaled = graph.add("H3_LATENT_UPSCALE", "latent_upscale", GROUPS[5],
                         connections={"latent": (sample_node, 1)})
    refined = graph.add("H3_REFINE", "sample_refine", GROUPS[5],
                        connections={"latent": (upscaled, 1)})
    decoded = graph.add("H3_DECODE", "decode", GROUPS[5],
                        connections={"vae": (model, 3), "latent": (refined, 1)})
    result = decoded
    if mode == "continue":
        result = graph.add("H3_JOIN", "join_source", GROUPS[5], {"overlap_frames": 22},
                           {"previous": (source_clip, 0), "images": (decoded, 1), "audio": (decoded, 2)})
    return finish(graph, result, GROUPS[6], GROUPS[7])


def finish(graph, result, post, end):
    """RIFE, cleanup, saving, presets and inspection after the frames of an H3 workflow."""
    interpolated = graph.add("FRAME_INTERPOLATE", "optional_rife", post, {"enabled": True, "multiplier": 2, "auto": True})
    cleaned = graph.add("VIDEO_CLEANUP", "optional_cleanup", post,
                        {"enabled": False, "denoise_quality": "Ultra", "deblur_quality": "Low"},
                        connections={"images": (interpolated, 1)})
    add_end(graph, video=True, images=(cleaned, 1), audio=(result, 2) if result else None, group=end)
    return graph


def director_graph(graph, mode):
    """A long video: the Director holds the references, parts and every setting between the models and the saving."""
    graph.add("PREVIEW_SETTINGS", "preview", GROUPS[0], {"enabled": True})
    settings = {"references": {"mode": mode}, "format": {"width": 960, "height": 544, "seconds": 5.0, "aspect": "16:9", "megapixels": 0.5},
                "upscale": {"enabled": True, "mode": "percent simplified", "percent": 200.0, "megapixels": 1.0},
                "continuity": {"mode": "independent" if mode == "ref2v" else "continue"},
                # Sol attention on by default; GPUs without the kernel fall back to dense attention
                "performance": {"ffn_chunks": 2}, "speedup": {"sol_attention": True}}
    graph.add("H3_DIRECTOR", "director", "02 Director", {"parts_json": '[{"text":"","seconds":5},{"text":"","seconds":5}]',
                                                        "settings": json.dumps(settings), "notes": "{}", "items": "[]"})
    graph.add("H3_FIRST_PASS_PREVIEW", "first_pass_preview", "07 First Pass & Finishing",
              {"enabled": True, "filename_prefix": f"video/PromptForge/{graph.name}_first_pass"})
    return finish(graph, None, "07 First Pass & Finishing", "09 Save & Inspect")


def build_catalogue(catalogue):
    graphs = [image_graph(catalogue, "krea_t2i", "krea2"),
              image_graph(catalogue, "krea_edit", "krea2", "edit"),
              image_graph(catalogue, "krea_ref2i_multi", "krea2", "multi"),
              image_graph(catalogue, "krea_transfer", "krea2", "transfer"),
              image_graph(catalogue, "moss_t2i", "moss_image"),
              image_graph(catalogue, "anima_t2i", "anima")]
    for mode in ("t2v", "i2v", "l2v", "fl2v", "ref2v"):
        graphs.append(h3_graph(catalogue, f"h3_{mode}", mode))
    graphs.extend([h3_graph(catalogue, "h3_multipart_t2v", "t2v", multipart=True),
                   h3_graph(catalogue, "h3_multipart_references", "ref2v", multipart=True),
                   h3_graph(catalogue, "h3_continue_existing", "continue")])
    return graphs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--object-info", type=Path, help="Registered ComfyUI /object_info JSON snapshot")
    parser.add_argument("--url", default="http://127.0.0.1:8199")
    parser.add_argument("--output", type=Path, default=ROOT / "example_workflows/v2")
    parser.add_argument("--template-menu-dir", type=Path, default=ROOT / "example_workflows",
                        help="UI-only copies for ComfyUI's nonrecursive native template discovery")
    args = parser.parse_args()
    if args.object_info:
        catalogue = json.loads(args.object_info.read_text())
    else:
        with urllib.request.urlopen(args.url.rstrip("/") + "/object_info", timeout=60) as response:
            catalogue = json.load(response)
    # Keep generated workflows aligned with the current source schemas even if
    # object_info came from the running service before it was restarted.
    stack = catalogue.get(PREFIX + "LORA_STACK", {})
    if "layer_controls" in stack.get("input", {}).get("required", {}):
        stack["input"]["required"]["layer_controls"] = [["auto", "standard", "minimax audiovisual"], {"default": "auto"}]
    save = catalogue.get(PREFIX + "H3_PREVIEW_SAVE", {})
    required = save.get("input", {}).get("required", {})
    order = save.setdefault("input_order", {}).setdefault("required", list(required))
    additions = {
        "pingpong": ["BOOLEAN", {"default": False}], "save_metadata": ["BOOLEAN", {"default": True}],
        "show_preview": ["BOOLEAN", {"default": True}], "loop_preview": ["BOOLEAN", {"default": True}],
        "autoplay_preview": ["BOOLEAN", {"default": True}],
    }
    for name, spec in additions.items():
        required.setdefault(name, spec)
        if name not in order:
            order.append(name)
    if PREFIX + "H3_FIRST_PASS_PREVIEW" in catalogue:
        catalogue[PREFIX + "H3_FIRST_PASS_PREVIEW"]["input"]["required"]["enabled"][1]["default"] = True
    if PREFIX + "PREVIEW_SETTINGS" in catalogue:
        catalogue[PREFIX + "PREVIEW_SETTINGS"]["input"]["required"]["enabled"][1]["default"] = True
    # This optional V2 node may be absent from a snapshot made before its latest
    # registration. Keep the builder usable with a captured object_info file.
    catalogue.setdefault(PREFIX + "H3_FIRST_PASS_PREVIEW", {
        "input": {"required": {"pipe": [PIPE, {}], "enabled": ["BOOLEAN", {"default": True}],
                                "filename_prefix": ["STRING", {"default": "video/PromptForge_H3_first_pass", "multiline": False}]}},
        "input_order": {"required": ["pipe", "enabled", "filename_prefix"]},
        "output": [PIPE], "output_name": ["pipe"]})
    args.output.mkdir(parents=True, exist_ok=True)
    args.template_menu_dir.mkdir(parents=True, exist_ok=True)
    manifests = [graph.save(args.output, args.template_menu_dir) for graph in build_catalogue(catalogue)]
    write_json(args.output / "manifest.json", {"schema_version": 2, "count": len(manifests), "templates": manifests})
    print(f"Validated and generated {len(manifests)} blank UI/API workflow pairs in {args.output}")


if __name__ == "__main__":
    main()
