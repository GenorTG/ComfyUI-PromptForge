// The H3 Director: assets, a monitor, an inspector and a timeline for a long video, over the node's saved text widgets.
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import { focusControls, openLibrary, openMediaLibrary, upload, viewUrl } from "./promptforge_refs.js";
import { readParts } from "./promptforge_h3_long.js";
import { h3Size } from "./promptforge_format_v2.js";
import { upstreamNodes } from "./promptforge_v2_presets.js";
import { writerPresetChooser } from "./promptforge_writer_presets.js";
import { ASSET, FPS, TRACK_OF, clock, element, layout, partAt, partMode, timeline } from "./promptforge_timeline.js";

const NODE = "PROMPTFORGE_V2_H3_DIRECTOR";
const SAVE = "PROMPTFORGE_V2_H3_PREVIEW_SAVE";
const SOURCE = {
  format: "PROMPTFORGE_V2_H3_FORMAT", references: "PROMPTFORGE_V2_H3_REFERENCES", sampling: "PROMPTFORGE_V2_H3_SAMPLING_SETTINGS",
  upscale: "PROMPTFORGE_V2_H3_UPSCALE_SETTINGS", continuity: "PROMPTFORGE_V2_H3_CONTINUITY", run: "PROMPTFORGE_V2_H3_SEQUENCE",
  parts: "PROMPTFORGE_V2_H3_PARTS", writer: "PROMPTFORGE_V2_H3_PROMPT_WRITER", writer_settings: "PROMPTFORGE_V2_H3_WRITER_SETTINGS", notes: "PROMPTFORGE_V2_H3_PROMPT",
  performance: "PROMPTFORGE_V2_PERFORMANCE", speedup: "PROMPTFORGE_V2_H3_SPEEDUP", preview: "PROMPTFORGE_V2_PREVIEW_SETTINGS",
};
const STORED = ["parts_json", "story", "settings", "notes", "items", "sam3_checkpoint"];
const SAMPLING = ["steps", "cfg", "sampler_name", "scheduler", "shift_video", "shift_audio", "refine_steps", "refine_cfg", "refine_sampler", "refine_scheduler", "start_sigma"];
const fields = (section, ...names) => names.map((name) => [section, name]);
const WRITER = ["writer_llm", "llm_quantization", "llm_context_size", "temperature", "top_p", "top_k", "min_p", "repetition_penalty", "presence_penalty", "max_tokens",
  "length_words", "thinking", "thinking_tokens", "checks", "retries", "agentic", "revisions"];
// the settings page, top to bottom. `from` names the node that holds a section instead when one sits before the Director;
// an optional section is applied only while its box is ticked; `more` fields show on request
const SECTIONS = [
  { group: "Video", title: "Size and length", sizes: true,
    fields: [...fields("format", "sizing", "aspect", "megapixels", "orientation", "width", "height", "seconds", "divisible_by")] },
  { group: "Video", title: "Sampling", fields: fields("sampling", ...SAMPLING) },
  { group: "Video", title: "Second pass", fields: fields("upscale", "enabled", "mode", "percent", "megapixels", "upscale_model") },
  { group: "Video", title: "Speedup", fields: fields("speedup", "sol_attention", "sol_when", "sol_tau", "sol_start_percent", "sol_end_percent", "sol_extra_tokens", "attention_backend", "keep_models_for_first_pass") },
  { group: "Video", title: "Live preview", fields: fields("preview", "enabled", "override_default_preview", "max_resolution", "preview_frames", "preview_fps", "preview_quality") },
  { group: "Join", title: "Parts join", fields: fields("continuity", "mode", "carried_frames", "transition", "overlap_frames", "match_levels", "anchor_color", "memory_frames") },
  { group: "Writer", title: "Writer", presets: true,
    fields: fields("writer", "writer_preset", "style_prefix", "max_tokens", "length_words", "temperature", "top_p", "top_k", "min_p",
                   "repetition_penalty", "presence_penalty", "thinking", "thinking_tokens", "checks", "retries", "agentic", "revisions",
                   "writer_llm", "llm_quantization", "llm_context_size", "llm_local_path", "llm_mmproj_path") },
  { group: "Writer", title: "Writer API", fields: fields("writer", "llm_backend", "api_url", "api_key", "api_type", "api_model", "api_model_custom", "api_sampling", "api_profile", "api_fallback"),
    apiModels: true, apiProfiles: true },
  { group: "Run", title: "Run", fields: [...fields("parts", "seed_policy"), ...fields("run", "max_parts", "prompts_only") ] },
];
// video: the pass pair is chosen separately from the shape
const PASSPAIRS = ["0.5 -> 1 MP", "0.5 -> 1.5 MP", "0.5 -> 2 MP", "0.6 -> 1 MP", "0.6 -> 1.5 MP", "0.6 -> 2 MP",
  "0.6 -> 2.5 MP", "0.6 -> 3 MP", "1 -> 1.5 MP", "1 -> 2 MP", "1 -> 2.5 MP", "1 -> 3 MP",
  "1.5 -> 2 MP", "1.5 -> 2.5 MP", "1.5 -> 3 MP", "2 -> 3 MP", "single pass only"];
const RATIOS = [["16:9", "landscape"], ["4:3", "landscape"], ["7:5", "landscape"], ["3:2", "landscape"],
  ["1:1", "landscape"], ["16:9", "portrait"], ["4:3", "portrait"], ["7:5", "portrait"]];
// name, aspect, orientation, megapixels (image families)
const SIZES = [
  ["Draft 16:9", "16:9", "landscape", 0.25], ["Landscape 16:9", "16:9", "landscape", 0.5], ["Landscape 16:9", "16:9", "landscape", 1],
  ["Portrait 9:16", "16:9", "portrait", 0.5], ["Portrait 9:16", "16:9", "portrait", 1], ["Landscape 7:5", "7:5", "landscape", 0.5],
  ["Portrait 5:7", "7:5", "portrait", 0.5], ["Landscape 4:3", "4:3", "landscape", 0.75], ["Portrait 3:4", "4:3", "portrait", 0.75],
  ["Square", "1:1", "landscape", 0.5], ["Square", "1:1", "landscape", 1],
];
// numbers only some of which mean something, offered as a list
const CHOICES = {
  "continuity.carried_frames": [1, 5, 22, 39, 56, 73, 90, 107, 124].map((count) => [count, count === 1 ? "1 (last frame only)" : `${count} (${(count / FPS).toFixed(1)} s)`]),
  "continuity.memory_frames": [[0, "off"], [1, "first frame"], [2, "first and last"], [3, "first, middle and last"]],
};
// where the Director starts out differently from the node a setting comes from
const OWN_DEFAULTS = { "continuity.memory_frames": 3 };
const LABELS = {
  "format.divisible_by": "divisible by", "writer.writer_llm": "writer model", "writer.llm_quantization": "quantization",
  "writer.llm_context_size": "context size", "writer.llm_local_path": "model path", "writer.llm_mmproj_path": "vision file", "upscale.enabled": "second pass",
  "upscale.megapixels": "second pass MP", "upscale.mode": "size second pass by", "continuity.mode": "next part starts from", "notes.source": "parts are", "notes.negative_goes_to": "negative goes to",
  "writer.writer_preset": "template", "writer.length_words": "longest (words)",
  "continuity.carried_frames": "replayed frames", "continuity.memory_frames": "also remember", "performance.use_slg": "skip layer guidance",
  "run.max_parts": "parts per run (0 all)", "speedup.sol_attention": "sol attention",
};
// settings that mean nothing with the others as they are
const SHOWN = {
  ...Object.fromEntries(["slg_layers", "slg_start", "slg_end"].map((name) => [`performance.${name}`, (get) => get("performance", "use_slg")])),
  "writer.thinking_tokens": (get) => get("writer", "thinking") === "on", "writer.revisions": (get) => get("writer", "agentic"),
  ...Object.fromEntries(["api_url", "api_key", "api_type", "api_model", "api_model_custom"].map((name) => [`writer.${name}`, (get) => get("writer", "llm_backend") === "api"])),
  "format.orientation": (get) => get("format", "aspect") !== "custom", "format.megapixels": (get) => get("format", "aspect") !== "custom",
  "format.width": (get) => get("format", "aspect") === "custom", "format.height": (get) => get("format", "aspect") === "custom",
  "upscale.upscale_model": (get) => get("upscale", "enabled"), "upscale.mode": (get) => get("upscale", "enabled"),
  "upscale.percent": (get) => get("upscale", "enabled") && get("upscale", "mode") !== "megapixels",
  "upscale.megapixels": (get) => get("upscale", "enabled") && get("upscale", "mode") === "megapixels",
  ...Object.fromEntries(["carried_frames", "memory_frames", "transition", "overlap_frames", "match_levels", "anchor_color"].map((name) => [`continuity.${name}`, (get) => get("continuity", "mode") !== "independent"])),
};
const KINDS = { image: ["Picture", "image/*"], video: ["Video", "video/*"], audio: ["Voice", "audio/*"] };
const FIELD = "background:var(--comfy-input-bg,#333);color:var(--input-text,#ddd);border:1px solid var(--border-color,#555);border-radius:4px;font:12px sans-serif;box-sizing:border-box;padding:4px 6px;min-width:0;width:100%";
const BUTTON = "cursor:pointer;font:12px sans-serif;padding:4px 10px;border-radius:5px;color:#eef5fa;border:1px solid #65717c;background:#252b31;white-space:nowrap";
const ON = ";border-color:#78c9ff;background:#24445a";
const PANEL = "border:1px solid #fff2;border-radius:8px;background:#ffffff08;min-width:0;min-height:0;display:flex;flex-direction:column;overflow:hidden";
const GRID = "display:grid;grid-template-columns:118px minmax(0,1fr);gap:5px 8px;align-items:center";

const definitions = {};
const directors = new Set();
const widget = (node, name) => node.widgets?.find((entry) => entry.name === name);
const newId = () => Math.random().toString(36).slice(2, 10);

function button(label, title, action, style = BUTTON) {
  const result = element("button", style, { type: "button", textContent: label, title });
  result.addEventListener("click", action);
  return result;
}

// type, choices and default of a setting, read from the node that owns it
function spec(section, name) {
  if (section === "notes" && name === "source") return { options: ["raw", "idea", "action"], value: "raw", tip: "What a part's text is unless the part says otherwise." };
  const input = definitions[SOURCE[section]]?.input;
  const entry = input?.required?.[name] ?? input?.optional?.[name];
  if (!entry) return null;
  const [type, settings = {}] = entry;
  const options = Array.isArray(type) ? type : type === "COMBO" ? settings.options : null;
  return { type, options, settings, value: settings.default ?? options?.[0] ?? (type === "BOOLEAN" ? false : ""), tip: settings.tooltip };
}

// how long a video or voice file is, asked once per file
function measure(item, durations, done) {
  if (item.kind === "image" || item.file in durations) return;
  durations[item.file] = 0;
  const media = document.createElement(item.kind === "video" ? "video" : "audio");
  media.preload = "metadata";
  media.addEventListener("loadedmetadata", () => { durations[item.file] = media.duration; done(item); });
  media.src = viewUrl(item.file);
}

function director(node) {
  const text = (name) => widget(node, name).value || "";
  const json = (name, empty = {}) => { try { return JSON.parse(text(name) || "null") ?? empty; } catch { return empty; } };
  const put = (name, value) => {
    node.graph?.beforeChange();
    widget(node, name).value = value;
    node.graph?.afterChange();
    node.setDirtyCanvas?.(true, true);
  };
  const section = (key) => (key === "notes" ? json("notes") : json("settings")[key] || {});
  const get = (key, name) => section(key)[name] ?? OWN_DEFAULTS[`${key}.${name}`] ?? spec(key, name)?.value;
  // a node of its own before the Director holds a section's settings in its place
  const upstream = (key) => upstreamNodes(node).find((entry) => entry.comfyClass === SOURCE[key] && entry.mode !== 2 && entry.mode !== 4);
  function set(key, name, value) {
    if (key === "notes") return put("notes", JSON.stringify({ ...json("notes"), [name]: value }));
    const settings = json("settings");
    settings[key] = { ...settings[key], [name]: value };
    put("settings", JSON.stringify(settings));
  }

  // the settings view fills the node: no library, no monitor, no timeline while it is open
  const settingsFull = element("div", "display:none;flex:1;min-height:0;overflow:auto;padding:12px;gap:10px;flex-direction:column");
  const settingsNav = element("div", "display:flex;gap:4px;flex-wrap:wrap;flex:none");
  const settingsBody = element("div", "display:flex;flex-direction:column;gap:8px");
  const state = { selected: { type: "part", index: 0 }, playhead: 0, zoom: 0, tab: "inspect", view: "plan", centre: "write", result: null, prompts: [], durations: {}, playing: 0, live: [], previewPane: "plan", clip: null };
  const auto = () => section("auto");
  // one prompt for the whole video is the way in, unless parts were already written by hand
  const automatic = () => auto().on ?? !json("parts_json", []).some((part) => part.text);
  const wanted = () => ({ script: (auto().script || "").trim(), seconds: Number(auto().seconds ?? 60), slice: Number(auto().slice ?? 8) });
  const planned = () => auto().planned === true;
  const equalClips = ({ seconds, slice }) => {
    const count = Math.max(1, Math.ceil(seconds / slice - 0.01));
    return Array.from({ length: count }, () => ({ text: "", seconds: Math.round((seconds / count) * 100) / 100, source: "idea" }));
  };
  const past = [], future = [];
  let typing = "";

  // ---- the saved timeline ----
  function read() {
    let parts;
    try { parts = readParts(text("parts_json")); } catch { parts = [{ text: "", seconds: 5 }]; }
    if (!parts.length) parts = [{ text: "", seconds: 5 }];
    // until the video is planned the timeline shows how it will be cut
    const pending = automatic() && !planned();
    if (pending) parts = equalClips(wanted());
    const assets = json("items", []);
    if (assets.some((item) => !item.id)) {
      for (const item of assets) item.id ||= newId();
      widget(node, "items").value = JSON.stringify(assets);
    }
    const clips = section("timeline").clips || [];
    const continuity = { mode: get("continuity", "mode") || "continue", carried_frames: Number(get("continuity", "carried_frames")) || 22 };
    const leading = clips.find((clip) => clip.use === "continue");
    const fallback = Number(get("format", "seconds")) || 5;
    const lead = leading ? Math.round(leading.length * FPS) : 0;
    return { parts, assets, clips, continuity, lead, fallback, pending, spans: layout(parts, continuity, lead, fallback),
      selected: state.selected, playhead: state.playhead, zoom: state.zoom, durations: state.durations };
  }
  const snapshot = () => ({ parts_json: text("parts_json"), story: text("story"), items: text("items"), clips: section("timeline").clips || [] });
  // `key` joins a run of keystrokes into one step back
  function remember(key = "") {
    if (key && key === typing) return;
    typing = key;
    past.push(snapshot());
    if (past.length > 100) past.shift();
    future.length = 0;
  }
  function restore(saved) {
    for (const name of ["parts_json", "story", "items"]) put(name, saved[name]);
    set("timeline", "clips", saved.clips);
  }
  function step(from, to) {
    if (!from.length) return;
    to.push(snapshot());
    restore(from.pop());
    typing = "";
    refresh();
  }
  function commit({ parts, assets, clips }, key = "") {
    remember(key);
    if (parts) put("parts_json", JSON.stringify(parts));
    if (assets) put("items", JSON.stringify(assets));
    if (clips) set("timeline", "clips", clips);
  }
  // changes to the parts carry the clips pinned inside each part along with it
  function reshape(change) {
    const model = read();
    const held = model.clips.map((clip) => {
      const index = partAt(model.spans, Math.round(clip.start * FPS));
      return { clip, part: model.parts[index], offset: clip.start - model.spans[index].start / FPS };
    });
    const parts = change(model.parts.slice());
    const spans = layout(parts, model.continuity, model.lead, model.fallback);
    const clips = held.flatMap(({ clip, part, offset }) => {
      if (clip.use === "continue") return [clip];
      const index = parts.indexOf(part);
      if (index < 0) return [];
      return [{ ...clip, start: spans[index].start / FPS + Math.min(offset, (spans[index].frames - 1) / FPS) }];
    });
    commit({ parts, clips });
    refresh();
  }

  // ---- actions ----
  function select(selected) {
    state.selected = selected;
    state.tab = "inspect";
    typing = "";
    refresh();
  }
  function clipFor(item, at, model) {
    const track = TRACK_OF[item.kind], total = model.spans.reduce((sum, span) => sum + span.frames, 0) / FPS;
    const clip = { id: newId(), asset: item.id, track, start: Math.max(0, Math.min(total - 1 / FPS, at)) };
    if (track !== "picture") {
      const span = model.spans[partAt(model.spans, Math.round(clip.start * FPS))];
      const room = track === "video" ? (span.start + span.frames) / FPS - clip.start : total - clip.start;
      clip.length = Math.max(0.25, Math.min(state.durations[item.file] || room, room));
      clip.trim = 0;
      clip.use = "guide";
    }
    return clip;
  }
  function addAsset(kind, file, ref, at = null) {
    const model = read(), assets = model.assets;
    const count = assets.filter((item) => item.kind === kind).length + 1;
    const item = { id: newId(), kind, file, name: `${KINDS[kind][0].toLowerCase()} ${count}`, description: "", enabled: true, ref };
    assets.push(item);
    const clips = at === null ? undefined : [...model.clips, clipFor(item, at, model)];
    commit({ assets, clips });
    measure(item, state.durations, lengthKnown);
    select(clips ? { type: "clip", id: clips.at(-1).id } : { type: "asset", id: item.id });
  }
  // a clip put down before its file's length was known is cut to it once it is
  function lengthKnown(item) {
    const model = read();
    const clips = model.clips.map((clip) => (clip.asset === item.id && clip.length > state.durations[item.file] - (clip.trim || 0)
      ? { ...clip, length: Math.max(0.25, state.durations[item.file] - (clip.trim || 0)) } : clip));
    if (clips.some((clip, index) => clip !== model.clips[index])) set("timeline", "clips", clips);
    refresh();
  }
  const kindOf = (file) => (file.type.startsWith("video") ? "video" : file.type.startsWith("audio") ? "audio" : "image");
  async function addFiles(files, ref, at = null) {
    for (const file of files) addAsset(kindOf(file), await upload(file), ref, at);
  }
  function pick(kind, at) {
    const ref = at === null;
    const chosen = (name, status) => { addAsset(kind, name, ref, at); if (at !== null) close(); else status.textContent = `Added ${name.split("/").pop()}.`; };
    const own = button("Upload…", "Upload a file from this computer", () => input.click());
    const input = element("input", "", { type: "file", accept: KINDS[kind][1] });
    input.addEventListener("change", async () => { close(); if (input.files[0]) await addFiles([input.files[0]], ref, at); });
    const close = kind === "image"
      ? openLibrary("Click a picture, or paste one with Ctrl+V.", chosen, async ([file]) => { close(); await addFiles([file], ref, at); }, [own])
      : openMediaLibrary(kind, "Click a file to add it.", chosen, [own]);
  }
  const actions = {
    select, pick,
    seek: (seconds) => { stop(); seek(seconds); },
    write(index, field = "text") {
      select({ type: "part", index });
      inspector.querySelector(`[data-field="${field}"]`)?.focus();
    },
    addPart() {
      const model = read();
      if (model.pending) return say("The clips appear once the video is planned. For more video, raise its length.");
      commit({ parts: [...model.parts, { text: "", seconds: model.parts.at(-1)?.seconds ?? model.fallback }] });
      select({ type: "part", index: model.parts.length });
    },
    resizePart(index, seconds) {
      if (read().pending) return refresh();
      state.selected = { type: "part", index };
      reshape((parts) => { parts[index].seconds = seconds; return parts; });
    },
    movePart(from, to) {
      if (read().pending) return refresh();
      state.selected = { type: "part", index: to };
      reshape((parts) => { parts.splice(to, 0, ...parts.splice(from, 1)); return parts; });
    },
    changeClip(id, changes) {
      commit({ clips: read().clips.map((clip) => (clip.id === id ? { ...clip, ...changes } : clip)) });
      select({ type: "clip", id });
    },
    place(id, at) {
      const model = read(), item = model.assets.find((entry) => entry.id === id);
      if (!item) return;
      const clip = clipFor(item, at, model);
      commit({ clips: [...model.clips, clip] });
      select({ type: "clip", id: clip.id });
    },
    drop: (files, at) => addFiles(files, false, at),
  };
  function remove() {
    const model = read(), selected = state.selected;
    if (!selected || selected.type === "part" && model.pending) return;
    if (selected.type === "part" && model.parts.length > 1) {
      state.selected = { type: "part", index: Math.max(0, selected.index - 1) };
      return reshape((parts) => parts.filter((_, index) => index !== selected.index));
    }
    if (selected.type === "clip") commit({ clips: model.clips.filter((clip) => clip.id !== selected.id) });
    if (selected.type === "asset") commit({ assets: model.assets.filter((item) => item.id !== selected.id), clips: model.clips.filter((clip) => clip.asset !== selected.id) });
    if (selected.type !== "part") select(null);
  }
  function duplicate() {
    const model = read(), selected = state.selected;
    if (selected?.type === "part" && model.pending) return say("The clips appear once the video is planned.");
    if (selected?.type === "part") {
      state.selected = { type: "part", index: selected.index + 1 };
      reshape((parts) => { const copy = { ...parts[selected.index] }; delete copy.seed; parts.splice(selected.index + 1, 0, copy); return parts; });
    } else if (selected?.type === "clip") {
      const clip = model.clips.find((entry) => entry.id === selected.id);
      const copy = { ...clip, id: newId(), start: state.playhead, use: clip.use === "continue" ? "guide" : clip.use };
      commit({ clips: [...model.clips, copy] });
      select({ type: "clip", id: copy.id });
    }
  }
  function split() {
    const model = read(), index = partAt(model.spans, Math.round(state.playhead * FPS)), span = model.spans[index];
    if (model.pending) return say("The clips appear once the video is planned.");
    const first = Math.round((state.playhead - span.start / FPS) * 2) / 2;
    const whole = Number(model.parts[index].seconds ?? model.fallback);
    if (first < 1 || whole - first < 1) return say("Put the playhead at least a second inside a part to split it.");
    const parts = model.parts.slice();
    const second = { ...parts[index], seconds: whole - first };
    delete second.new_scene;
    delete second.seed;
    parts.splice(index, 1, { ...parts[index], seconds: first }, second);
    commit({ parts });
    select({ type: "part", index: index + 1 });
  }

  // ---- layout of the panel ----
  const frame = element("div", "position:relative;width:100%;height:100%;min-width:0;overflow:hidden;contain:layout paint");
  const root = element("div", "position:absolute;inset:0;display:flex;flex-direction:column;gap:8px;color:var(--input-text,#ddd);font:12px sans-serif");
  frame.append(root);
  // saved prompts and plans: the local store shared with the other ComfyUI instance
  const storeSave = async (kind) => {
    const stamp = new Date(), two = (value) => String(value).padStart(2, "0");
    const name = `${kind === "plans" ? "plan" : "prompt"} ${stamp.getFullYear()}-${two(stamp.getMonth() + 1)}-${two(stamp.getDate())} ${two(stamp.getHours())}${two(stamp.getMinutes())}${two(stamp.getSeconds())}.json`;
    const data = kind === "plans"
      ? { parts: json("parts_json", []), plan_story: auto().plan_story || "", plan_about: auto().plan_about || "" }
      : { script: auto().script || "", notes: section("notes") };
    try {
      await (await fetch(api.apiURL("/promptforge/prompts/save"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ kind, name, data }) })).json();
      storeStatus.textContent = `Saved ${name}.`;
    } catch { storeStatus.textContent = "Saving failed."; }
  };
  const storeLoad = async (kind, name) => {
    if (!name) return;
    try {
      const response = await api.fetchApi(`/promptforge/prompts/get?kind=${kind}&name=${encodeURIComponent(name)}`);
      const item = await response.json();
      if (!response.ok) throw new Error(item.error || response.status);
      if (kind === "plans") {
        put("parts_json", JSON.stringify(item.data.parts || []));
        set("auto", "plan_story", item.data.plan_story || "");
        set("auto", "plan_about", item.data.plan_about || "");
      } else {
        set("auto", "script", item.data.script || "");
        for (const [key, next] of Object.entries(item.data.notes || {})) set("notes", key, next);
      }
      storeStatus.textContent = `Loaded ${name}.`;
      refresh();
    } catch (error) { storeStatus.textContent = String(error.message || error); }
  };
  const storeStatus = element("span", "opacity:.7;font-size:11px");
  const storeRow = element("div", "display:flex;gap:6px;align-items:center;flex-wrap:wrap;flex:none");
  const storeMenu = (kind) => {
    const select = element("select", FIELD + ";max-width:220px", {});
    select.append(new Option(kind === "plans" ? "load a saved plan…" : "load a saved prompt…", ""));
    select.addEventListener("focus", async () => {
      const current = select.value;
      const response = await api.fetchApi(`/promptforge/prompts/list?kind=${kind}`);
      const files = response.ok ? (await response.json()).files : [];
      select.replaceChildren(new Option(kind === "plans" ? "load a saved plan…" : "load a saved prompt…", ""), ...files.map((file) => new Option(file, file)));
      if (files.includes(current)) select.value = current;
    });
    select.addEventListener("change", () => { storeLoad(kind, select.value); select.value = ""; });
    return select;
  };
  storeRow.append(button("Save prompt", "Store the video prompt and its sound directions in the local store", () => storeSave("prompts")),
    button("Save plan", "Store the clips on the timeline and the plan story", () => storeSave("plans")),
    storeMenu("prompts"), storeMenu("plans"), storeStatus);
  // holds the keyboard for the timeline: ComfyUI leaves keys alone while a text field has focus, so Ctrl+Z does not undo the graph too
  const keys = element("textarea", "position:absolute;left:0;top:0;width:1px;height:1px;opacity:0;pointer-events:none", { readOnly: true, tabIndex: -1 });
  root.append(keys);
  const keep = (target) => { for (const name of ["pointerdown", "wheel", "keydown", "contextmenu", "paste"]) target.addEventListener(name, (event) => event.stopPropagation()); };
  keep(frame);

  const toolbar = element("div", "display:flex;gap:5px;align-items:center;flex-wrap:wrap;flex:none");
  const message = element("span", "color:#ffcf70;margin-left:6px");
  let messageTimer = 0;
  function say(words) {
    message.textContent = words;
    clearTimeout(messageTimer);
    messageTimer = setTimeout(() => { message.textContent = ""; }, 5000);
  }
  const summary = element("span", "opacity:.85;margin-left:auto");
  const zoom = (factor) => { state.zoom = factor ? Math.max(8, Math.min(400, track.scale() * factor)) : 0; refresh(); };
  let overlay = null;
  const full = button("Full screen", "Open the Director over the whole window", () => {
    if (overlay) {
      frame.append(root);
      overlay.remove();
      overlay = null;
    } else {
      overlay = element("div", "position:fixed;inset:0;z-index:9000;background:#14181d;padding:12px;box-sizing:border-box");
      const holder = element("div", "position:relative;width:100%;height:100%");
      holder.append(root);
      overlay.append(holder);
      keep(overlay);
      document.body.append(overlay);
    }
    full.textContent = overlay ? "Close full screen" : "Full screen";
    refresh();
    keys.focus({ preventScroll: true });
  });
  const autoTab = button("One prompt", "Write the whole video once; the writer splits it into clips and asks you", () => { set("auto", "on", true); state.view = "plan"; state.centre = "write"; refresh(); });
  const handTab = button("By hand", "Write every clip yourself on the timeline", () => {
    const parts = read().parts;
    // the planned clips stay and become yours
    commit({ parts });
    set("auto", "on", false);
    state.view = "plan";
    state.centre = "write";
    refresh();
  });
  const previewModeTab = button("Preview", "Watch the live sampling preview", () => { stop(); state.centre = "watch"; state.view = "live"; refresh(); });
  const settingsModeTab = button("Settings", "Every setting that used to sit on separate nodes: format, sampler, second pass, speedup, preview and the writer", () => { stop(); state.view = "plan"; state.centre = "settings"; refresh(); });
  toolbar.append(autoTab, handTab, previewModeTab, settingsModeTab, message, summary, full);
  // timeline management sits directly above the timeline it controls
  const timelineBar = element("div", "display:flex;gap:6px;align-items:center;flex:none;flex-wrap:wrap;padding:4px 2px");
  timelineBar.append(button("+ Part", "Add a part at the end", () => actions.addPart()),
    button("Split", "Split the part under the playhead (S)", split),
    button("Duplicate", "Duplicate the selected part or clip (Ctrl+D)", duplicate),
    button("Delete", "Delete what is selected (Del)", remove),
    button("Undo", "Ctrl+Z", () => step(past, future)),
    button("Redo", "Ctrl+Y", () => step(future, past)),
    element("span", "width:10px"),
    button("−", "Zoom out", () => zoom(1 / 1.35)), button("Fit", "Fit the whole video", () => zoom(0)), button("+", "Zoom in", () => zoom(1.35)));

  const library = element("div", PANEL);
  const writing = element("div", PANEL + ";padding:12px;gap:8px");
  const monitor = element("div", PANEL);
  const inspector = element("div", PANEL);
  const middle = element("div", "display:flex;flex-direction:column;min-width:0;min-height:0");
  middle.append(writing, monitor);
  const upper = element("div", "display:grid;gap:8px;flex:1;min-height:0;grid-template-columns:minmax(230px,300px) minmax(0,1fr) minmax(340px,480px);grid-template-rows:minmax(0,1fr)");
  upper.append(library, middle, inspector);

  const script = element("textarea", FIELD + ";flex:1;min-height:120px;resize:none;font:14px/1.55 sans-serif;padding:10px", {
    placeholder: "Describe the whole video: everything that happens, in order. Who is in it, where, what they do and say, how the camera moves, what is heard. The writer splits it into clips." });
  const runDefault = () => {
    if (get("run", "run_name")) return;
    const now = new Date(), two = (value) => String(value).padStart(2, "0");
    set("run", "run_name", `video ${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())} ${two(now.getHours())}${two(now.getMinutes())}${two(now.getSeconds())}`);
    runName.value = get("run", "run_name");
  };
  // a plan belongs to the prompt and lengths it was written from: changing them drops it, so nothing written from an old prompt stays in the workflow
  const unplan = () => {
    if (!planned()) return;
    put("parts_json", JSON.stringify(equalClips(wanted())));
    // what the plan filled in goes with it, unless it was changed since
    const filled = auto().filled || {};
    for (const [name, words] of Object.entries(filled.notes || {})) if (get("notes", name) === words) set("notes", name, name === "music" ? "N/A" : "");
    const assets = json("items", []);
    for (const item of assets) if (filled.assets?.[item.id] === item.description) item.description = "";
    put("items", JSON.stringify(assets));
    set("auto", "filled", null);
    set("auto", "plan_story", "");
    set("auto", "plan_about", "");
    set("auto", "planned", false);
  };
  script.addEventListener("input", () => { unplan(); set("auto", "script", script.value); runDefault(); redrawTimeline(); paintWriting(); });
  const amount = (name, min, max, step, fallback) => {
    const input = element("input", FIELD + ";width:84px", { type: "number", min, max, step });
    input.addEventListener("change", () => { unplan(); set("auto", name, Math.min(max, Math.max(min, Number(input.value) || fallback))); refresh(); });
    return input;
  };
  const length = amount("seconds", 4, 600, 1, 60), slice = amount("slice", 3, 14, 0.5, 8);
  const cutInto = element("span", "opacity:.75");
  const seedField = element("input", FIELD + ";width:150px", { type: "number", min: 0, step: 1, title: spec("seed")?.tip || "First part's seed; the rest count up from it" });
  seedField.addEventListener("change", () => { put("seed", Math.max(0, Math.floor(Number(seedField.value) || 0))); });
  const topBar = element("div", "display:flex;gap:10px;align-items:center;flex-wrap:wrap;flex:none;padding:4px 6px;border:1px solid var(--border-color,#555);border-radius:5px;background:rgba(0,0,0,.15)");
  topBar.append(element("b", "font-size:13px", { textContent: "Settings" }),
    element("span", "opacity:.75", { textContent: "Seed" }), seedField,
    element("span", "opacity:.75", { textContent: "Video length (s)" }), length,
    element("span", "opacity:.75", { textContent: "Clip length (s)" }), slice, cutInto);
  toolbar.append(element("span", "width:10px"), topBar);
  const ask = (label, read, write) => {
    const holder = element("label", "display:flex;gap:6px;align-items:center;cursor:pointer");
    const input = element("input", "", { type: "checkbox" });
    input.addEventListener("change", () => { write(input.checked); refresh(); });
    holder.append(input, label);
    holder.paint = () => { input.checked = read(); };
    return holder;
  };
  const asks = [ask("each prompt, before its clip renders", () => auto().ask_prompts ?? false, (value) => set("auto", "ask_prompts", value)),
    ask("each finished clip", () => section("run").review ?? false, (value) => set("run", "review", value))];
  const planMode = element("select", FIELD + ";flex:0 0 auto", {});
  for (const [value, label] of [["each run", "Plan again every run"], ["keep", "Plan once, keep for next runs"], ["lock", "Lock the plan on the timeline"]]) {
    planMode.append(new Option(label, value));
  }
  planMode.paint = () => { planMode.value = auto().plan_mode || "each run"; };
  planMode.addEventListener("change", () => set("auto", "plan_mode", planMode.value));
  const planState = element("span", "opacity:.75");
  const replan = button("Plan again", "Throw the clips away and split the prompt anew on the next run", () => { unplan(); refresh(); });
  const holds = element("textarea", FIELD + ";height:92px;resize:vertical;flex:none", { placeholder: "Written with the plan: the people, the place and the look. It is added to every clip, so keep camera views out of it." });
  holds.addEventListener("input", () => set("auto", "plan_story", holds.value));
  const holdsBox = element("div", "display:flex;flex-direction:column;gap:4px;flex:none");
  holdsBox.append(element("span", "opacity:.85", { textContent: "Added to every clip (from the plan, yours to edit)" }), holds);
  const go = button("▶ Generate video", "Queue the workflow", () => {
    if (!wanted().script) return say("Write the video prompt first.");
    runDefault();
    app.queuePrompt(0);
  }, BUTTON + ";background:#2a5d9a;border-color:#78c9ff;font:600 14px sans-serif;padding:9px 18px");
  const line = (...items) => { const result = element("div", "display:flex;gap:10px;align-items:center;flex-wrap:wrap;flex:none"); result.append(...items); return result; };
  writing.append(line(element("b", "font-size:14px;margin-right:auto", { textContent: "The video, in your words" }), button("Preview", "The monitor", () => { state.centre = "watch"; refresh(); })),
    script, holdsBox,
    line(element("span", "opacity:.85", { textContent: "Ask me about:" }), ...asks),
    line(element("span", "opacity:.85", { textContent: "Planning:" }), planMode), storeRow, line(go, replan, planState));
  function paintWriting() {
    const want = wanted(), done = planned(), count = equalClips(want).length;
    if (document.activeElement !== script) script.value = auto().script || "";
    if (document.activeElement !== length) length.value = want.seconds;
    if (document.activeElement !== slice) slice.value = want.slice;
    if (document.activeElement !== seedField) seedField.value = text("seed") || 0;
    cutInto.textContent = `→ ${count} clip${count === 1 ? "" : "s"} of ${(want.seconds / count).toFixed(1)} s`;
    for (const holder of asks) holder.paint();
    planMode.paint();
    planState.textContent = done ? "Planned: the clips are on the timeline and can be edited there." : "Not planned yet: the next run splits the prompt into clips.";
    replan.style.display = done ? "" : "none";
    holdsBox.style.display = done ? "flex" : "none";
    if (document.activeElement !== holds) holds.value = auto().plan_story || "";
  }
  const track = timeline(actions);

  const runName = element("input", FIELD + ";width:280px", { placeholder: "run name: empty keeps no takes", title: spec("run", "run_name")?.tip || "" });
  const review = element("input", "", { type: "checkbox" });
  const reviewLabel = element("label", "display:flex;gap:4px;align-items:center;cursor:pointer", { title: spec("run", "review")?.tip || "" });
  reviewLabel.append(review, "ask me after each part");
  runName.addEventListener("input", () => set("run", "run_name", runName.value));
  review.addEventListener("change", () => set("run", "review", review.checked));
  const footer = element("div", "display:flex;gap:8px;align-items:center;flex:none;flex-wrap:wrap");
  footer.append(element("span", "opacity:.75", { textContent: "Run" }), runName,
    button("New run name", "Start a fresh set of takes", () => {
      const now = new Date(), two = (value) => String(value).padStart(2, "0");
      runName.value = `video ${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())} ${two(now.getHours())}${two(now.getMinutes())}${two(now.getSeconds())}`;
      set("run", "run_name", runName.value);
    }), reviewLabel,
    element("span", "opacity:.55;margin-left:auto", { textContent: "Space play · S split · Del delete · Ctrl+Z undo · drag edges to trim · Alt drags without snapping" }));
  root.append(toolbar, upper, timelineBar, track.root, settingsFull, footer);

  // inside the node Ctrl+S saves the workflow; without this the browser offers to save the page
  root.addEventListener("keydown", (event) => {
    if (!(event.ctrlKey || event.metaKey) || event.key.toLowerCase() !== "s") return;
    event.preventDefault();
    event.stopPropagation();
    const command = app.extensionManager?.command;
    if (event.shiftKey) command?.execute?.("Comfy.SaveWorkflowAs");
    else if (command?.execute) command.execute("Comfy.SaveWorkflow");
    else app.saveWorkflow?.();
  }, true);
  root.addEventListener("keydown", (event) => {
    if (event.target !== keys && event.target.closest("input, textarea, select")) return;
    const key = event.key.toLowerCase(), command = event.ctrlKey || event.metaKey;
    if (key === " ") toggle();
    else if (key === "delete" || key === "backspace") remove();
    else if (key === "s" && !command) split();
    else if (command && key === "d") duplicate();
    else if (command && key === "z") step(event.shiftKey ? future : past, event.shiftKey ? past : future);
    else if (command && key === "y") step(future, past);
    else if (key === "arrowleft" || key === "arrowright") actions.seek(state.playhead + (key === "arrowleft" ? -1 : 1) * (event.shiftKey ? 1 : 1 / FPS));
    else return;
    event.preventDefault();
  });
  // seen on the way down: clips and edges keep their own pointer events to themselves
  root.addEventListener("pointerdown", (event) => { if (!event.target.closest("input, textarea, select")) setTimeout(() => keys.focus({ preventScroll: true })); }, true);

  // ---- assets ----
  function assetCard(item, model, number) {
    const selected = state.selected?.type === "asset" && state.selected.id === item.id;
    const card = element("div", `display:flex;gap:7px;align-items:center;padding:4px;border-radius:6px;cursor:grab;border:2px solid ${selected ? "#ffd45e" : "#ffffff1c"};background:#0003`, { draggable: true });
    const thumb = element("div", "width:62px;height:46px;flex:none;border-radius:4px;overflow:hidden;background:#0d1013;display:flex;align-items:center;justify-content:center;font:20px sans-serif");
    if (item.kind === "image") thumb.append(element("img", "width:100%;height:100%;object-fit:cover", { src: viewUrl(item.file), draggable: false }));
    else if (item.kind === "video") thumb.append(element("video", "width:100%;height:100%;object-fit:cover", { src: `${viewUrl(item.file)}#t=0.1`, muted: true, preload: "metadata" }));
    else thumb.textContent = "♪";
    const words = element("div", "min-width:0;flex:1");
    const uses = model.clips.filter((clip) => clip.asset === item.id).length;
    const tags = [item.ref !== false ? `<${KINDS[item.kind][0] === "Voice" ? "Audio" : KINDS[item.kind][0]} ${number}>` : "", uses ? `${uses} on timeline` : ""].filter(Boolean).join(" · ");
    words.append(element("div", "font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis", { textContent: item.name }),
      element("div", "opacity:.65;font-size:11px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis", { textContent: item.description || "no description" }),
      element("div", "color:#8fd0ff;font-size:10px", { textContent: tags || "not used" }));
    card.append(thumb, words);
    if (item.enabled === false) card.style.opacity = ".45";
    card.addEventListener("dragstart", (event) => event.dataTransfer.setData(ASSET, item.id));
    card.addEventListener("click", () => select({ type: "asset", id: item.id }));
    return card;
  }
  function drawLibrary(model) {
    const bar = element("div", "display:flex;gap:4px;align-items:center;padding:7px;flex:none;flex-wrap:wrap");
    bar.append(element("b", "margin-right:auto", { textContent: "Assets" }),
      ...Object.entries(KINDS).map(([kind, [label]]) => button(`+ ${label}`, `Add a ${label.toLowerCase()} as a reference`, () => pick(kind, null))));
    const list = element("div", "flex:1;min-height:0;overflow:auto;display:flex;flex-direction:column;gap:5px;padding:0 7px 7px");
    const numbers = {};
    const group = (title, hint, items, ref) => {
      list.append(element("div", "font:600 11px sans-serif;margin-top:4px;opacity:.9", { textContent: title }));
      for (const item of items) {
        if (ref && item.enabled !== false) numbers[item.kind] = (numbers[item.kind] || 0) + 1;
        list.append(assetCard(item, model, numbers[item.kind]));
      }
      if (!items.length) list.append(element("div", "opacity:.45;font-size:11px;border:1px dashed #fff3;border-radius:6px;padding:9px;line-height:1.4", { textContent: hint }));
    };
    group("References: apply to the whole video", "Characters, places, styles and voices. Add them here, name them and describe them. Any reference switches the render to the reference model.",
      model.assets.filter((item) => item.ref !== false), true);
    group("Timeline media: only where it is placed", "Files dropped on a track appear here.", model.assets.filter((item) => item.ref === false), false);
    list.append(element("div", "opacity:.5;font-size:11px;line-height:1.4", { textContent: "Drag a card onto a track to pin it to a moment. Drop files here to add references." }));
    library.replaceChildren(bar, list);
  }
  library.addEventListener("dragover", (event) => { if (event.dataTransfer.types.includes("Files")) event.preventDefault(); });
  library.addEventListener("drop", (event) => {
    if (!event.dataTransfer.files.length) return;
    event.preventDefault();
    event.stopPropagation();
    addFiles([...event.dataTransfer.files], true);
  });

  // ---- monitor ----
  const screen = element("div", "position:relative;flex:1;min-height:0;background:#07090b;display:flex;align-items:center;justify-content:center;overflow:hidden");
  const still = element("img", "max-width:100%;max-height:100%;object-fit:contain");
  const motion = element("video", "width:100%;height:100%;object-fit:contain", { muted: true, preload: "auto", playsInline: true });
  const result = element("video", "width:100%;height:100%;object-fit:contain", { preload: "auto", playsInline: true });
  const caption = element("div", "position:absolute;left:8px;right:8px;bottom:8px;max-height:45%;overflow:hidden;padding:6px 9px;border-radius:6px;background:#000b;font:12px/1.4 sans-serif;white-space:pre-wrap;pointer-events:none");
  const blank = element("div", "opacity:.5;text-align:center;padding:20px;line-height:1.6");
  const liveClips = element("div", "position:absolute;inset:0;display:none;gap:8px;padding:10px;overflow:auto;flex-wrap:wrap;align-content:flex-start");
  // a live preview of the sampling in progress, from the Live Preview node upstream
  const liveVideo = element("video", "width:100%;height:100%;object-fit:contain", { muted: true, playsInline: true, loop: true });
  // a finished part, at its saved resolution and with its sound
  const clipVideo = element("video", "width:100%;height:100%;object-fit:contain", { preload: "auto", playsInline: true, controls: true });
  clipVideo.style.display = "none";
  const liveImage = element("img", "width:100%;height:100%;object-fit:contain", { style: "display:none", alt: "Live sampling preview" });
  const liveStrip = element("div", "position:absolute;left:6px;right:6px;top:6px;display:none;padding:2px 8px;border-radius:4px;background:#000a;font:12px sans-serif;pointer-events:none");
  screen.append(blank, still, motion, result, liveVideo, liveImage, clipVideo, liveClips, liveStrip, caption);
  // the preview tab: plan text, the clips already rendered, and the sampling in progress
  const previewTabs = element("div", "display:none;gap:4px;padding:5px;flex:none;flex-wrap:wrap;align-items:center");
  const previewPane = (name) => {
    if (name === "clips" && state.previewPane === "clips" && state.clip) { state.clip = null; clipVideo.pause(); clipVideo.removeAttribute("src"); clipVideo.style.display = "none"; }
    state.previewPane = name;
    paintPreviewTabs(); refresh();
  };
  const previewTabBar = ["plan", "clips", "current"].map((name) => {
    const control = button(name[0].toUpperCase() + name.slice(1),
      name === "plan" ? "The plan and every part's prompt" : name === "clips" ? "The parts already rendered" : "The sampling in progress",
      () => previewPane(name));
    return [name, control];
  });
  const paintPreviewTabs = () => {
    for (const [name, control] of previewTabBar) control.style.cssText = BUTTON + (state.previewPane === name ? ON : "");
  };
  previewTabs.append(...previewTabBar.map(([, control]) => control));
  const play = button("▶ Play", "Play from the playhead (Space)", () => toggle());
  const time = element("span", "font:13px monospace");
  const planTab = button("Plan", "What the timeline holds at the playhead", () => { stop(); state.view = "plan"; refresh(); });
  const liveTab = button("Preview", "The live sampling preview only", () => { stop(); state.view = "live"; refresh(); });
  const resultTab = button("Result", "The video the last run saved", () => { stop(); state.view = "result"; refresh(); });
  const transport = element("div", "display:flex;gap:6px;align-items:center;padding:6px;flex:none");
  const writeTab = button("Video prompt", "Back to the prompt", () => { stop(); state.view = "plan"; state.centre = "write"; refresh(); });
  transport.append(button("⏮", "Back to the start", () => actions.seek(0)), play, time, element("span", "margin-left:auto"), writeTab, planTab, liveTab, resultTab);
  monitor.append(previewTabs, screen, transport);
  const sounds = new Map();

  function show(model) {
    const watching = state.view === "result" && state.result;
    const previewing = state.view === "live";
    const total = model.spans.reduce((sum, span) => sum + span.frames, 0) / FPS;
    time.textContent = `${clock(state.playhead)} / ${clock(total)}`;
    planTab.style.cssText = BUTTON + (!watching && !previewing ? ON : "");
    liveTab.style.cssText = BUTTON + (previewing ? ON : "");
    resultTab.style.cssText = BUTTON + (watching ? ON : "");
    resultTab.disabled = !state.result;
    resultTab.style.opacity = state.result ? "1" : ".45";
    const index = partAt(model.spans, Math.round(state.playhead * FPS)), span = model.spans[index];
    const asset = (clip) => model.assets.find((item) => item.id === clip.asset && item.enabled !== false);
    const inside = (clip) => asset(clip) && state.playhead >= clip.start && state.playhead < clip.start + clip.length;
    const moving = model.clips.find((clip) => clip.track === "video" && clip.use !== "continue" && inside(clip));
    const picture = model.clips.filter((clip) => clip.track === "picture" && asset(clip) && clip.start <= state.playhead + 0.01 && clip.start * FPS >= span.start - 1)
      .sort((a, b) => b.start - a.start)[0];
    const reference = model.assets.find((item) => item.kind === "image" && item.ref !== false && item.enabled !== false);
    const shown = moving ? null : picture ? asset(picture) : reference;
    result.style.display = watching ? "" : "none";
    previewTabs.style.display = previewing ? "flex" : "none";
    const clipOpen = previewing && state.previewPane === "clips" && state.clip;
    liveClips.style.display = previewing && state.previewPane === "clips" && !clipOpen ? "flex" : "none";
    clipVideo.style.display = clipOpen ? "" : "none";
    if (previewing) {
      // the Preview tab: the plan, the clips already rendered, or the sampling in progress
      const wantVideo = state.previewPane === "current" && liveVideo.src;
      liveVideo.style.display = wantVideo ? "" : "none";
      // the sampling preview is the animated WebP the store keeps (37 frames), refreshed only when a new step lands;
      // data-URL mp4 is blocked by --disable-api-nodes and stalls on its first frame in the node
      const wantStream = state.previewPane === "current" && !liveVideo.src;
      if (wantStream && liveImage.dataset.live !== "1") {
        liveImage.dataset.live = "1";
        const tick = async () => {
          if (liveImage.dataset.live !== "1") return;
          if (liveStoreReady) await liveStoreReady;
          try {
            const reply = await api.fetchApi(`/promptforge/live.webp?t=${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
              { cache: "no-store", headers: { "Cache-Control": "no-cache", "Pragma": "no-cache" } });
            if (reply.status === 204) { reply.body?.cancel?.(); }
            else {
              const stamp = reply.headers.get("X-Preview-Time") || "";
              if (stamp !== liveImage.dataset.stamp) {
                liveImage.dataset.stamp = stamp;
                liveImage.src = URL.createObjectURL(await reply.blob());
              } else {
                reply.body?.cancel?.();
              }
            }
          } catch { /* restarting */ }
          setTimeout(tick, 1000);
        };
        tick();
      }
      if (!wantStream && liveImage.dataset.live === "1") { liveImage.dataset.live = ""; liveImage.removeAttribute("src"); }
      liveImage.style.display = wantStream ? "" : "none";
      liveImage.style.display = wantStream ? "" : "none";
      motion.style.display = "none";
      still.style.display = "none";
      caption.style.display = "none";
      if (state.previewPane === "plan") {
        const holds = auto().plan_story || "No plan yet.";
        const parts = (model.parts || []).map((part, index) => "Part " + (index + 1) + ": " + (part.text || "(no prompt yet)")).join("\n\n");
        blank.style.display = "";
        blank.style.textAlign = "left";
        blank.textContent = holds + "\n\n" + parts;
      } else if (state.previewPane === "clips") {
        liveClips.replaceChildren();
        let any = false;
        (state.live || []).forEach((url, index) => {
          if (!url) return;
          any = true;
          const card = element("div", "display:flex;flex-direction:column;gap:3px;cursor:pointer");
          const thumb = element("img", "width:180px;height:110px;object-fit:cover;border:1px solid #4a86b8;border-radius:4px", { src: url });
          const label = element("span", "font:11px sans-serif;opacity:.8", { textContent: "Part " + (index + 1) });
          card.append(thumb, label);
          card.addEventListener("click", () => {
            state.playhead = (model.spans[index]?.start || 0) / FPS;
            state.clip = url;
            clipVideo.src = url;
            clipVideo.play().catch(() => {});
            refresh();
          });
          liveClips.append(card);
        });
        if (!any) {
          blank.style.display = "";
          blank.style.textAlign = "center";
          blank.textContent = "No finished parts yet: the clips appear as each part decodes.";
        }
      } else {
        blank.style.display = liveVideo.src || liveImage.src ? "none" : "";
        blank.style.textAlign = "center";
        blank.textContent = "No live preview yet. It shows here while the first part samples.";
      }
      liveStrip.style.display = "block";
    } else {
      if (liveStrip.style.display === "none") { liveVideo.style.display = "none"; liveImage.style.display = "none"; }
      motion.style.display = !watching && moving ? "" : "none";
      still.style.display = !watching && shown ? "" : "none";
      blank.style.display = !watching && !shown && !moving ? "" : "none";
      caption.style.display = watching ? "none" : "";
    }
    if (!previewing || state.previewPane === "current") blank.textContent = "Nothing is pinned here: this moment comes from the prompt.";
    if (shown) {
      const url = viewUrl(shown.file);
      if (still.dataset.url !== url) { still.dataset.url = url; still.src = url; }
      still.style.opacity = picture ? "1" : ".35";
    }
    if (moving) follow(motion, viewUrl(asset(moving).file), (moving.trim || 0) + state.playhead - moving.start);
    if (watching) follow(result, state.result, model.lead / FPS + state.playhead);
    const part = model.parts[index];
    caption.textContent = `Part ${index + 1} · ${partMode(model, index)}\n${part.text || "no prompt yet"}`;
    for (const clip of model.clips) {
      if (clip.track !== "audio" || !asset(clip)) continue;
      let sound = sounds.get(clip.id);
      if (!sound) sounds.set(clip.id, sound = new Audio(viewUrl(asset(clip).file)));
      if (state.playing && !watching && inside(clip)) follow(sound, null, (clip.trim || 0) + state.playhead - clip.start);
      else sound.pause();
    }
  }
  // keeps a player at a time: nudged only when it has drifted, so playback does not stutter
  function follow(player, url, at) {
    if (url && player.dataset.url !== url) { player.dataset.url = url; player.src = url; }
    if (Math.abs(player.currentTime - at) > (state.playing ? 0.25 : 0.02)) player.currentTime = Math.max(0, at);
    if (state.playing && player.paused) player.play().catch(() => {});
    if (!state.playing && !player.paused) player.pause();
  }
  function seek(seconds) {
    const model = read(), total = model.spans.reduce((sum, span) => sum + span.frames, 0) / FPS;
    state.playhead = Math.max(0, Math.min(total, seconds));
    track.cursor(state.playhead);
    show({ ...model, playhead: state.playhead });
  }
  function stop() {
    if (!state.playing) return;
    cancelAnimationFrame(state.playing);
    state.playing = 0;
    play.textContent = "▶ Play";
    for (const player of [motion, result, ...sounds.values()]) player.pause();
  }
  function toggle() {
    if (state.playing) return stop();
    const total = read().spans.reduce((sum, span) => sum + span.frames, 0) / FPS;
    if (state.playhead >= total - 0.05) state.playhead = 0;
    const from = performance.now() - state.playhead * 1000;
    const tick = () => {
      const at = (performance.now() - from) / 1000;
      state.playing = requestAnimationFrame(tick);
      seek(at);
      if (at >= total) stop();
    };
    play.textContent = "⏸ Pause";
    state.playing = requestAnimationFrame(tick);
  }

  // ---- inspector ----
  const painters = [];
  const extraOptions = {};
  const afterSet = {};
  function control(key, name) {
    const info = spec(key, name);
    if (!info) return null;
    const id = `${key}.${name}`;
    let input;
    const choices = CHOICES[id];
    if (choices) {
      input = element("select", FIELD);
      for (const [value, label] of choices) input.append(new Option(label, value));
    } else if (info.options) {
      input = element("select", FIELD);
      for (const option of extraOptions[id] || info.options) input.append(new Option(option, option));
    } else if (info.type === "BOOLEAN") input = element("input", "justify-self:start", { type: "checkbox" });
    else if (info.type === "INT" || info.type === "FLOAT") input = element("input", FIELD, { type: "number", min: info.settings.min, max: info.settings.max, step: info.settings.step ?? "any" });
    else if (info.settings.multiline) input = element("textarea", FIELD + ";height:52px;resize:vertical");
    else input = element("input", FIELD);
    const boolean = info.type === "BOOLEAN";
    input.addEventListener(choices || info.options || boolean ? "change" : "input", () => {
      if ((info.type === "INT" || info.type === "FLOAT") && input.value === "") return;
      set(key, name, boolean ? input.checked : info.type === "INT" || info.type === "FLOAT" ? Number(input.value) : input.value);
      afterSet[id]?.();
      paint();
      redrawTimeline();
    });
    const label = element("label", "opacity:.85", { textContent: LABELS[id] || name.replaceAll("_", " "), title: info.tip || "" });
    input.title = info.tip || "";
    painters.push(() => {
      const value = get(key, name);
      if (info.options && !choices && extraOptions[id] && [...input.options].map((option) => option.value).join("\0") !== extraOptions[id].join("\0")) {
        input.replaceChildren(...extraOptions[id].map((option) => new Option(option, option)));
      }
      // a saved pick this machine does not list is shown as it is, not blanked
      if (info.options && ![...input.options].some((option) => option.value === String(value))) input.append(new Option(value, value));
      // a number between two choices counts as the one below
      if (choices) input.value = choices.reduce((best, [entry]) => (entry <= value ? entry : best), choices[0][0]);
      else if (boolean) input.checked = Boolean(value);
      else if (document.activeElement !== input) input.value = value;
      const shown = SHOWN[id]?.(get) ?? true;
      label.style.display = input.style.display = shown ? "" : "none";
    });
    return [label, input];
  }
  const paint = () => { for (const painter of painters) painter(); };

  // saved external endpoint profiles: the same store the writer node uses
  const MASK = "*****";
  let apiProfiles = {};
  async function loadApiProfiles(notify) {
    try {
      const response = await api.fetchApi("/promptforge/v2/api-profiles");
      apiProfiles = response.ok ? (await response.json()).profiles || {} : {};
    } catch { apiProfiles = {}; }
    extraOptions["writer.api_profile"] = ["", ...Object.keys(apiProfiles)];
    paint();
    notify?.("");
    return apiProfiles;
  }
  async function applyApiProfile(name) {
    if (!name) return;
    const profiles = Object.keys(apiProfiles).length ? apiProfiles : await loadApiProfiles();
    const profile = profiles[name];
    if (!profile) return;
    set("writer", "llm_backend", "api");
    set("writer", "api_url", profile.url || "");
    set("writer", "api_key", profile.key ? MASK : "");
    set("writer", "api_type", profile.type || "auto");
    set("writer", "api_sampling", profile.sampling || "node");
    set("writer", "api_model_custom", profile.model || "");
    paint();
  }
  async function saveApiProfile(notify) {
    const pick = String(get("writer", "api_profile") || "");
    const name = window.prompt("Name for this connection", pick || (String(get("writer", "api_url") || "").replace(/^https?:\/\//, "").split("/")[0]));
    if (!name?.trim()) return;
    let key = String(get("writer", "api_key") || "");
    if (pick && (!key || !key.replace(/\*/g, ""))) {
      const profiles = Object.keys(apiProfiles).length ? apiProfiles : await loadApiProfiles();
      key = profiles[pick]?.key || "";
    }
    const body = { name: name.trim(), url: String(get("writer", "api_url") || "").trim(), key,
      type: String(get("writer", "api_type") || "auto"),
      model: String(get("writer", "api_model_custom") || "").trim() || String(get("writer", "api_model") || ""),
      sampling: String(get("writer", "api_sampling") || "node") };
    const response = await api.fetchApi("/promptforge/v2/api-profiles", { method: "POST", body: JSON.stringify(body) });
    const answer = await response.json().catch(() => ({}));
    if (!response.ok) return notify?.(answer.error || "Could not save the profile.");
    set("writer", "api_profile", answer.saved);
    set("writer", "api_key", MASK);
    await loadApiProfiles(notify);
    notify?.(`Saved "${answer.saved}": key encrypted in the profile, mask in the workflow.`);
  }
  async function deleteApiProfile(notify) {
    const name = String(get("writer", "api_profile") || "");
    if (!name) return notify?.("Pick a saved profile first.");
    const response = await api.fetchApi(`/promptforge/v2/api-profiles?name=${encodeURIComponent(name)}`, { method: "DELETE" });
    if (!response.ok) return notify?.("Could not delete the profile.");
    set("writer", "api_profile", "");
    await loadApiProfiles(notify);
    notify?.("Deleted.");
  }
  async function fillApiFromEnv(notify) {
    const response = await api.fetchApi("/promptforge/v2/api-profiles/env");
    const env = response.ok ? await response.json() : {};
    if (!env.key) return notify?.(`No key found in ${env.file || "the env file"}.`);
    if (env.url) set("writer", "api_url", env.url);
    set("writer", "api_key", env.key);
    set("writer", "llm_backend", "api");
    paint();
    notify?.("Address and key filled from the env file; save it as a profile to keep them.");
  }

  const settingsPage = element("div", "display:flex;flex-direction:column;gap:8px");
  const writerSettings = {
    widgets: WRITER.filter((name) => spec("writer", name)).map((name) => ({
      name, options: { values: spec("writer", name).options },
      get value() { return get("writer", name); }, set value(next) { set("writer", name, next); }, callback: () => refresh(),
    })),
  };
  function videoLists() {
    const grid = element("div", "display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:6px");
    const ratioList = element("div", "display:flex;flex-direction:column;height:120px;overflow:auto;border:1px solid #46545f;border-radius:5px");
    const passList = element("div", "display:flex;flex-direction:column;height:120px;overflow:auto;border:1px solid #46545f;border-radius:5px");
    const rowStyle = "cursor:pointer;flex:none;text-align:left;border:0;padding:4px 8px;font:12px sans-serif;color:#eef5fa;background:transparent";
    const ratioRows = RATIOS.map(([aspect, orientation]) => {
      const row = button(`${aspect} ${orientation === "portrait" ? "portrait" : "landscape"}`, "", () => {
        set("format", "aspect", aspect); set("format", "orientation", orientation); refresh();
      });
      painters.push(() => {
        const picked = get("format", "aspect") === aspect && get("format", "orientation") === orientation;
        row.style.cssText = `cursor:pointer;flex:none;text-align:left;border:0;padding:4px 8px;font:12px sans-serif;color:#eef5fa;background:${picked ? "#24445a" : "transparent"}`;
      });
      ratioList.append(row); return row;
    });
    const passRows = PASSPAIRS.map((name) => {
      const row = button(name, "", () => {
        set("format", "sizing", "presets"); set("format", "preset", name); refresh();
      });
      painters.push(() => {
        const picked = get("format", "sizing") === "presets" && get("format", "preset") === name;
        row.style.cssText = `cursor:pointer;flex:none;text-align:left;border:0;padding:4px 8px;font:12px sans-serif;color:#eef5fa;background:${picked ? "#24445a" : "transparent"}`;
      });
      passList.append(row); return row;
    });
    grid.append(row("shape", ratioList), row("first -> second pass", passList));
    return grid;
  }
  function sizeList() {
    const list = element("div", "display:flex;flex-direction:column;height:132px;overflow:auto;flex:none;border:1px solid #46545f;border-radius:5px;margin-top:6px");
    for (const [name, aspect, orientation, megapixels] of SIZES) {
      const picture = { aspect, orientation, megapixels, width: 0, height: 0, seconds: 5, divisible_by: "32" };
      const size = h3Size({ widgets: Object.entries(picture).map(([key, value]) => ({ name: key, value })), inputs: [] }).split("\n")[0].replace("Generates ", "");
      const row = button(`${name}  ·  ${size}`, "", () => {
        for (const [key, value] of Object.entries({ aspect, orientation, megapixels })) set("format", key, value);
        refresh();
      });
      painters.push(() => {
        const picked = get("format", "aspect") === aspect && get("format", "orientation") === orientation && Number(get("format", "megapixels")) === megapixels;
        row.style.cssText = `cursor:pointer;flex:none;text-align:left;border:0;padding:4px 8px;font:12px sans-serif;color:#eef5fa;background:${picked ? "#24445a" : "transparent"}`;
      });
      list.append(row);
    }
    return list;
  }
  const groups = [...new Set(SECTIONS.map((part) => part.group))];
  let settingsGroup = groups[0];
  const settingsNavButtons = groups.map((group) => {
    const control = button(group, "", () => { settingsGroup = group; paint(); });
    control.style.cssText = BUTTON;
    settingsNav.append(control);
    return [group, control];
  });
  painters.push(() => {
    for (const [group, control] of settingsNavButtons) control.style.cssText = BUTTON + (settingsGroup === group ? ON : "");
    for (const box of settingsBody.querySelectorAll("[data-group]")) box.style.display = box.dataset.group === settingsGroup ? "" : "none";
  });
  for (const part of SECTIONS) {
    const box = element("div", "border:1px solid #fff2;border-radius:8px;padding:7px 8px;background:#ffffff08;flex:none");
    box.dataset.group = part.group;
    const body = element("div");
    const elsewhere = element("div", "opacity:.65;font-size:11px;margin-top:4px");
    const grid = element("div", GRID + ";margin-top:6px");
    box.append(element("div", "font:600 12px sans-serif", { textContent: part.title }), elsewhere, body);
    if (part.optional) {
      const on = element("input", "", { type: "checkbox" });
      const label = element("label", "display:flex;gap:5px;align-items:center;margin-top:6px;cursor:pointer");
      label.append(on, "use these");
      on.addEventListener("change", () => {
        const saved = json("settings");
        if (on.checked) saved[part.optional] ||= {}; else delete saved[part.optional];
        put("settings", JSON.stringify(saved));
        paint();
      });
      painters.push(() => { on.checked = Boolean(json("settings")[part.optional]); grid.style.display = on.checked ? "grid" : "none"; });
      body.append(label);
    }
    if (part.sizes) body.append(videoLists());
    if (part.presets) {
      const { bar, note } = writerPresetChooser(writerSettings);
      bar.style.marginTop = "6px";
      body.append(bar, note);
    }
    for (const [key, name] of part.fields) grid.append(...(control(key, name) || []));
    body.append(grid);
    if (part.apiModels) {
      const row = element("div", "display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:6px");
      const load = button("Connect and load models", "Read the model list from the endpoint", async () => {
        const url = String(get("writer", "api_url") || "").trim();
        if (!url) { alert("Set the API endpoint URL first."); return; }
        load.disabled = true;
        load.textContent = "Loading models...";
        try {
          const response = await api.fetchApi("/promptforge/api/models", {
            method: "POST", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ url, key: get("writer", "api_key") || "", type: get("writer", "api_type") || "auto" }),
          });
          const answer = await response.json().catch(() => ({}));
          if (!response.ok) throw new Error(answer.error || `the endpoint returned ${response.status}`);
          const models = answer.models || [];
          extraOptions["writer.api_model"] = models.length ? models : ["auto"];
          if (!extraOptions["writer.api_model"].includes(get("writer", "api_model"))) set("writer", "api_model", extraOptions["writer.api_model"][0]);
          say(models.length ? `Loaded ${models.length} models.` : "The endpoint listed no models.");
          paint();
        } catch (error) {
          say(error.message || String(error));
        } finally {
          load.disabled = false;
          load.textContent = "Connect and load models";
        }
      });
      const message = element("div", "opacity:.65;font-size:11px");
      const say = (text) => { message.textContent = text; };
      row.append(load, message);
      painters.push(() => { row.style.display = get("writer", "llm_backend") === "api" ? "flex" : "none"; });
      body.append(row);
    }
    if (part.apiProfiles) {
      const row = element("div", "display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-top:6px");
      const message = element("div", "opacity:.65;font-size:11px;flex:1 1 100%");
      const notify = (text) => { message.textContent = text; };
      row.append(button("Save API profile", "Save the address, key, kind, model and sampling under a name", () => saveApiProfile(notify)),
        button("Delete API profile", "Remove the picked saved profile", () => deleteApiProfile(notify)),
        button("API key from .env", "Fill the address and key from the pack's env file", () => fillApiFromEnv(notify)),
        message);
      painters.push(() => { row.style.display = get("writer", "llm_backend") === "api" ? "flex" : "none"; });
      body.append(row);
    }
    if (part.more) {
      const rest = element("div", GRID + ";margin-top:5px");
      for (const [key, name] of part.more) rest.append(...(control(key, name) || []));
      rest.style.display = "none";
      const toggle = button("More", "Settings that rarely need changing", () => {
        const open = rest.style.display === "none";
        rest.style.display = open ? "grid" : "none";
        toggle.textContent = open ? "Less" : "More";
      });
      toggle.style.marginTop = "6px";
      body.append(toggle, rest);
    }
    if (part.from) painters.push(() => {
      const holder = part.from.map((key) => upstream(key)).find(Boolean);
      elsewhere.textContent = holder ? `Set on the "${holder.title}" node before the Director.` : "";
      body.style.display = holder ? "none" : "";
    });
    settingsPage.append(box);
  }
  afterSet["writer.api_profile"] = () => applyApiProfile(get("writer", "api_profile"));
  void loadApiProfiles();

  settingsFull.append(element("div", "font:600 14px sans-serif", { textContent: "Director settings" }), settingsNav, settingsBody);

  const heading = (words) => element("div", "font:600 12px sans-serif;margin-top:4px", { textContent: words });
  const note = (words) => element("div", "opacity:.6;font-size:11px;line-height:1.4", { textContent: words });
  function area(value, placeholder, height, change, field = "") {
    const input = element("textarea", FIELD + `;height:${height}px;min-height:${Math.min(height, 44)}px;resize:vertical;flex:none;line-height:1.45`, { value: value || "", placeholder });
    if (field) input.dataset.field = field;
    input.addEventListener("input", () => { change(input.value); redrawTimeline(); });
    return input;
  }
  function row(label, input) {
    const grid = element("div", GRID);
    grid.append(element("label", "opacity:.85", { textContent: label }), input);
    return grid;
  }
  function choice(value, options, change) {
    const input = element("select", FIELD);
    for (const [key, label] of options) input.append(new Option(label, key));
    input.value = value;
    input.addEventListener("change", () => { change(input.value); refresh(); });
    return input;
  }
  function number(value, step, change, placeholder = "") {
    const input = element("input", FIELD, { type: "number", min: 0, step, value, placeholder });
    input.addEventListener("change", () => { change(input.value === "" ? null : Number(input.value)); refresh(); });
    return input;
  }
  function tick(label, checked, change) {
    const holder = element("label", "display:flex;gap:6px;align-items:center;cursor:pointer");
    const input = element("input", "", { type: "checkbox", checked });
    input.addEventListener("change", () => { change(input.checked); refresh(); });
    holder.append(input, label);
    return holder;
  }

  function partPage(model, index) {
    const part = model.parts[index], span = model.spans[index];
    if (model.pending) return [heading(`Clip ${index + 1} of ${model.parts.length}`), note("Its text is written when the video is planned: queue the run, or switch to By hand and write it yourself.")];
    const update = (changes, key = "") => {
      const parts = read().parts;
      for (const [name, value] of Object.entries(changes)) {
        if (value === "" || value === null || value === false || value === undefined) delete parts[index][name];
        else parts[index][name] = value;
      }
      if (!("text" in parts[index])) parts[index].text = "";
      commit({ parts }, key);
    };
    const writer = (part.source || get("notes", "source")) !== "raw";
    const page = [heading(`Part ${index + 1} of ${model.parts.length}`),
      note(`${clock(span.start / FPS)} to ${clock((span.start + span.frames) / FPS)} · ${partMode(model, index)}${span.overlap ? ` · replays ${(span.overlap / FPS).toFixed(1)} s of what came before` : ""}`),
      area(part.text, writer ? "Say what happens in this part; the writer words the prompt." : "What happens in this part, as the model reads it.", 150,
        (value) => update({ text: value }, `text${index}`), "text"),
      row("text is", choice(part.source || "", [["", "as the whole video"], ["raw", "the prompt itself"], ["idea", "an idea for the writer"], ["action", "an action for the writer"]], (value) => update({ source: value }))),
      row("length (s)", number(part.seconds ?? model.fallback, 0.5, (value) => reshape((parts) => { parts[index].seconds = value || 5; return parts; })))];
    if (index) page.push(tick("Cut to a new scene here", Boolean(part.new_scene), (value) => reshape((parts) => { if (value) parts[index].new_scene = true; else delete parts[index].new_scene; return parts; })));
    if (writer) page.push(row("camera", element("input", FIELD, { value: part.camera || "", placeholder: "e.g. slow push in", oninput: (event) => update({ camera: event.target.value }, `camera${index}`) })));
    page.push(heading("Sound of this part"),
      area(part.sound, "Empty: the whole video's soundscape.", 52, (value) => update({ sound: value }, `sound${index}`), "sound"),
      area(part.music, "Music. Empty: carries on.", 34, (value) => update({ music: value }, `music${index}`)));
    const references = model.assets.filter((item) => item.ref !== false && item.enabled !== false);
    if (references.length) {
      page.push(heading("References in this part"));
      const all = references.map((item) => item.name);
      for (const item of references) {
        page.push(tick(item.name, (part.refs || all).includes(item.name), (value) => {
          const names = all.filter((name) => (name === item.name ? value : (part.refs || all).includes(name)));
          update({ refs: names.length === all.length ? null : names });
        }));
      }
    }
    const used = state.prompts[index];
    if (used) {
      const box = element("details", "");
      box.append(element("summary", "cursor:pointer", { textContent: "Prompt used in the last run" }),
        element("textarea", FIELD + ";height:180px;margin:6px 0", { value: used, readOnly: true }),
        button("Edit it as this part's prompt", "Copies it into the part as the prompt itself", () => { update({ text: used, source: "raw" }); refresh(); }));
      page.push(box);
    }
    return page;
  }

  function clipPage(model, clip) {
    const item = model.assets.find((entry) => entry.id === clip.asset);
    const update = (changes) => commit({ clips: read().clips.map((entry) => (entry.id === clip.id ? { ...entry, ...changes } : entry)) });
    const page = [heading(`${KINDS[item.kind][0]} on the timeline: ${item.name}`)];
    if (clip.use !== "continue") page.push(row("starts at (s)", number(Number(clip.start.toFixed(3)), 0.1, (value) => update({ start: value || 0 }))));
    if (clip.track === "picture") {
      const total = model.spans.reduce((sum, span) => sum + span.frames, 0) / FPS;
      const index = partAt(model.spans, Math.round(clip.start * FPS)), span = model.spans[index];
      const buttons = element("div", "display:flex;gap:5px;flex-wrap:wrap");
      buttons.append(button("Start of part", "", () => actions.changeClip(clip.id, { start: span.start / FPS })),
        button("End of part", "", () => actions.changeClip(clip.id, { start: (span.start + span.frames - 1) / FPS })),
        button("End of video", "", () => actions.changeClip(clip.id, { start: total - 1 / FPS })));
      page.push(buttons, note("The video shows this picture at this moment. At the start or end of a part it is that part's first or last frame."));
    } else {
      page.push(row("length (s)", number(Number(clip.length.toFixed(3)), 0.1, (value) => update({ length: Math.max(0.25, value || 0.25) }))),
        row("skips (s) of file", number(Number((clip.trim || 0).toFixed(3)), 0.1, (value) => update({ trim: value || 0 }))));
      if (clip.track === "video") {
        page.push(row("use", choice(clip.use || "guide", [["guide", "follow it at this moment"], ["continue", "go on from it (starts the video)"]],
          (value) => update(value === "continue" ? { use: value, start: 0 } : { use: value }))));
        if (clip.use !== "continue") page.push(tick("Its sound too", clip.sound !== false, (value) => update({ sound: value })));
        page.push(note(clip.use === "continue" ? "Part 1 continues from the end of this stretch." : "The video follows these frames here. Short stretches (1 to 2 s) work best."));
      } else {
        page.push(row("use", choice(clip.use || "guide", [["guide", "the model performs to it"], ["exact", "play it as it is"]], (value) => update({ use: value }))),
          note("Both let the model hear it here. “Play it as it is” also puts the file's own sound over the finished video."));
      }
    }
    page.push(row("description", element("input", FIELD, { value: item.description || "", placeholder: "what it holds, for the writer", onchange: (event) => {
      const assets = read().assets;
      assets.find((entry) => entry.id === item.id).description = event.target.value;
      commit({ assets });
      refresh();
    } })), button("Remove from the timeline", "", remove));
    return page;
  }

  function assetPage(model, item) {
    const index = model.assets.findIndex((entry) => entry.id === item.id);
    const update = (changes, key = "") => {
      const { assets, parts } = read();
      const old = assets[index].name;
      Object.assign(assets[index], changes);
      // parts that picked references by name follow a rename
      if ("name" in changes) for (const part of parts) if (part.refs) part.refs = part.refs.map((name) => (name === old ? changes.name : name));
      commit({ assets, parts }, key);
      drawLibrary(read());
    };
    const name = element("input", FIELD, { value: item.name, oninput: (event) => update({ name: event.target.value }, `name${item.id}`) });
    const preview = element(item.kind === "image" ? "img" : item.kind, "width:100%;max-height:150px;object-fit:contain;flex:none", { src: viewUrl(item.file), controls: item.kind !== "image" });
    const page = [heading(`${KINDS[item.kind][0]} asset`), preview, row("name", name), heading("Description"),
      area(item.description, "What it shows or sounds like: who this is, what to keep. The prompt and the writer use it.", 80, (value) => update({ description: value }, `about${item.id}`)),
      tick("Reference for the whole video", item.ref !== false, (value) => update({ ref: value })),
      tick("Enabled", item.enabled !== false, (value) => update({ enabled: value })),
      button("Put on the timeline at the playhead", "", () => actions.place(item.id, state.playhead))];
    if (item.kind === "image") page.push(focusControls(node, item, index, () => refresh()));
    page.push(element("div", "font:10px monospace;opacity:.5;word-break:break-all", { textContent: item.file }), button("Delete asset", "Removes it and its clips", remove));
    return page;
  }

  function videoPage() {
    const notes = (name, placeholder, height) => area(get("notes", name) === "N/A" ? "" : get("notes", name), placeholder, height, (value) => set("notes", name, value || (name === "music" ? "N/A" : "")));
    return [heading("Story: holds for every part"),
      area(text("story"), "Who is who, the look, the place. Call references by their names.", 130, (value) => { remember("story"); put("story", value); }),
      row("parts are", control("notes", "source")?.[1] || ""),
      heading("Soundscape"), notes("soundscape", "The sounds of the place, under every part.", 52),
      heading("Music"), notes("music", "Empty: no score.", 40),
      heading("Negative prompt"), notes("negative", "", 52),
      row("negative goes to", control("notes", "negative_goes_to")?.[1] || "")];
  }

  // Live Preview settings: an upstream node's widgets when one is chained, else the
  // Director's own saved preview section (the preview itself is built in).
  const previewNode = () => app.graph?._nodes?.find((n) => n.type === "PROMPTFORGE_V2_PREVIEW_SETTINGS"
    && upstreamNodes(node).includes(n));
  const readPreview = (name) => {
    const target = previewNode();
    if (target) return target.widgets?.find((w) => w.name === name)?.value;
    return get("preview", name);
  };
  const writePreview = (name, value) => {
    const target = previewNode();
    if (target) {
      const live = target.widgets?.find((w) => w.name === name);
      if (live) { live.value = value; live.callback?.(value); }
    } else set("preview", name, value);
  };
  const previewField = (name, min, max, step) => {
    const input = element("input", FIELD + ";width:90px", { type: "number", min, max, step });
    input.value = readPreview(name) ?? "";
    input.addEventListener("change", () => {
      writePreview(name, Math.min(max, Math.max(min, Number(input.value) || min)));
    });
    return input;
  };
  const previewPage = () => {
    const check = element("input", "", { type: "checkbox" });
    check.checked = readPreview("enabled") ?? true;
    check.addEventListener("change", () => writePreview("enabled", check.checked));
    const override = element("input", "", { type: "checkbox" });
    override.checked = readPreview("override_default_preview") ?? true;
    override.addEventListener("change", () => writePreview("override_default_preview", override.checked));
    return [heading("Live preview settings"), row("enabled", check), row("override default preview", override),
      row("max resolution", previewField("max_resolution", 64, 2048, 16)),
      row("frames (0 all)", previewField("preview_frames", 0, 4096, 1)),
      row("fps", previewField("preview_fps", 1, 60, 1)),
      row("quality", previewField("preview_quality", 10, 100, 1))];
  };

  const infoPage = () => {
    const out = [heading("Plan"), note((typeof auto().plan_story === 'string' ? auto().plan_story : '') || 'No plan yet.'),
      heading("Settings"), note(JSON.stringify({ seed: text('seed'), auto: { seconds: auto().seconds, slice: auto().slice, plan_mode: auto().plan_mode || 'each run' }, run: section('run') }, null, 1))];
    const parts = json('parts_json', []);
    if (Array.isArray(parts)) {
      out.push(heading('Written prompts'));
      parts.forEach((part, index) => out.push(note(`Part ${index + 1}: ${part.text || '(empty)'}`)));
    }
    return out;
  };

  const tabs = element("div", "display:flex;gap:4px;padding:7px;flex:none");
  const page = element("div", "flex:1;min-height:0;overflow:auto;display:flex;flex-direction:column;gap:6px;padding:0 8px 8px");
  inspector.append(tabs, page);
  function drawInspector(model) {
    tabs.replaceChildren(...[["inspect", "Selected"], ["video", "Story and sound"], ["preview", "Preview settings"], ["settings", "Settings"], ["info", "Prompts & plan"]].map(([id, label]) =>
      button(label, "", () => { state.tab = id; typing = ""; refresh(); }, BUTTON + (state.tab === id ? ON : ""))));
    const kept = page.dataset.shows;
    const selected = state.selected;
    const shows = state.tab + JSON.stringify(selected);
    const top = kept === shows ? page.scrollTop : 0;
    // the setting controls are kept, the other pages are built for what is selected
    const settingControls = painters.length;
    let content;
    if (state.tab === "settings") content = [settingsPage];
    else if (state.tab === "video") content = videoPage();
    else if (state.tab === "preview") content = previewPage();
    else if (state.tab === "info") content = infoPage();
    else if (selected?.type === "part" && model.parts[selected.index]) content = partPage(model, selected.index);
    else if (selected?.type === "clip" && model.clips.some((clip) => clip.id === selected.id)) content = clipPage(model, model.clips.find((clip) => clip.id === selected.id));
    else if (selected?.type === "asset" && model.assets.some((item) => item.id === selected.id)) content = assetPage(model, model.assets.find((item) => item.id === selected.id));
    else content = [note("Click a part, a clip or an asset to edit it.")];
    page.replaceChildren(...content);
    paint();
    painters.length = settingControls;
    page.dataset.shows = shows;
    page.scrollTop = top;
  }

  function describe(model) {
    const values = ["width", "height", "seconds", "aspect", "megapixels", "orientation", "divisible_by"].map((name) => ({ name, value: get("format", name) }));
    const size = h3Size(upstream("format") || { widgets: values, inputs: [] }).split("\n")[0];
    const total = model.spans.reduce((sum, span) => sum + span.frames, 0) / FPS;
    const referenced = model.assets.some((item) => item.ref !== false && item.enabled !== false);
    summary.textContent = `${model.parts.length} part${model.parts.length === 1 ? "" : "s"} · ${total.toFixed(1)} s · ${referenced ? "reference model" : "video model"} · ${size}${(upstream("upscale")?.widgets.find((entry) => entry.name === "enabled")?.value ?? get("upscale", "enabled")) ? " + second pass" : ""}`;
  }
  function redrawTimeline() {
    const model = read();
    track.render(model);
    show(model);
    describe(model);
  }
  function refresh() {
    const model = read();
    state.playhead = Math.min(state.playhead, model.spans.reduce((sum, span) => sum + span.frames, 0) / FPS);
    for (const item of model.assets) measure(item, state.durations, lengthKnown);
    const one = automatic();
    autoTab.style.cssText = BUTTON + (one && state.view !== "live" ? ON : "");
    handTab.style.cssText = BUTTON + (!one && state.view !== "live" ? ON : "");
    previewModeTab.style.cssText = BUTTON + (state.view === "live" ? ON : "");
    const settingsOpen = state.centre === "settings";
    // each tab takes the whole node width: the live view is only the monitor, and the assets, the inspector
    // and the writing pane belong to the two authoring tabs
    const liveOnly = !settingsOpen && state.view === "live";
    library.style.display = liveOnly ? "none" : "";
    writing.style.display = one && state.centre === "write" && !liveOnly ? "flex" : "none";
    inspector.style.display = liveOnly ? "none" : "flex";
    upper.style.gridTemplateColumns = liveOnly ? "minmax(0,1fr)" : "minmax(230px,300px) minmax(0,1fr) minmax(340px,480px)";
    monitor.style.gridColumn = liveOnly ? "1" : "";
    if (settingsOpen && settingsBody.firstChild !== settingsPage) settingsBody.replaceChildren(settingsPage);
    settingsModeTab.style.cssText = BUTTON + (settingsOpen ? ON : "");
    upper.style.display = settingsOpen ? "none" : "grid";
    timelineBar.style.display = settingsOpen ? "none" : "flex";
    track.root.style.display = settingsOpen ? "none" : "";
    settingsFull.style.display = settingsOpen ? "flex" : "none";
    writing.style.flex = "1";
    monitor.style.display = one && state.centre === "write" && !liveOnly ? "none" : "flex";
    monitor.style.flex = "1";
    writeTab.style.display = one ? "" : "none";
    paintWriting();
    if (document.activeElement !== runName) runName.value = get("run", "run_name") || "";
    review.checked = section("run").review ?? one;
    reviewLabel.style.display = one ? "none" : "flex";
    drawLibrary(model);
    drawInspector(model);
    redrawTimeline();
  }

  // model profiles write the sampling settings as if they sat on a node of their own
  node.promptforgeSampling = {
    comfyClass: SOURCE.sampling, inputs: [],
    widgets: SAMPLING.map((name) => ({
      name, type: spec("sampling", name)?.options ? "combo" : "number", options: { values: spec("sampling", name)?.options },
      get value() { return get("sampling", name); }, set value(next) { set("sampling", name, next); }, callback: () => refresh(),
    })),
  };

  for (const name of STORED) {
    const stored = widget(node, name);
    if (!stored) continue;
    stored.hidden = true;
    stored.computeSize = () => [0, -4];
    stored.options = { ...(stored.options || {}), hidden: true };
    if (stored.element) stored.element.style.display = "none";
  }
  // ComfyUI's run text adds a status widget under the panel, which leaves a big empty strip; the Director
  // has its own status line, so keep that widget zero-height if the frontend ever adds it
  const addWidget = node.addWidget?.bind(node);
  if (addWidget) node.addWidget = function (type, name, ...rest) {
    const made = addWidget(type, name, ...rest);
    if (made && (type === "progressText" || name === "progress_text" || name === "$$node-text-preview")) {
      made.hidden = true;
      made.computeSize = () => [0, -4];
      if (made.element) made.element.style.display = "none";
    }
    return made;
  };
  for (const existing of node.widgets || []) {
    if (existing.type === "progressText" || existing.name === "progress_text" || existing.name === "$$node-text-preview") {
      existing.hidden = true;
      existing.computeSize = () => [0, -4];
      if (existing.element) existing.element.style.display = "none";
    }
  }
  node.addDOMWidget("director", "promptforge_v2", frame, { serialize: false, getMinHeight: () => 980 });
  // the timeline is fitted to its width, which is only known once the node is on screen
  const sized = new ResizeObserver(() => { if (node.graph && !state.zoom && track.width()) redrawTimeline(); });
  sized.observe(root);
  const self = {
    node,
    load() {
      past.length = future.length = 0;
      state.selected = { type: "part", index: 0 };
      state.playhead = 0;
      // text from a plan that no longer stands is not kept in the workflow
      if (!planned()) for (const name of ["plan_story", "plan_about"]) if (auto()[name]) set("auto", name, "");
      refresh();
    },
    prompts(list) { state.prompts = list; refresh(); },
    result(url) { state.result = url; refresh(); },
    clearLive() {
      liveVideo.pause();
      liveVideo.removeAttribute("src");
      liveStrip.style.display = "none";
      liveImage.dataset.live = "";
      liveImage.dataset.stamp = "";
      liveImage.removeAttribute("src");
      liveImage.style.display = "none";
      state.clip = null;
      clipVideo.pause();
      clipVideo.removeAttribute("src");
      clipVideo.style.display = "none";
      state.live = [];
    },
    // a finished part: its card in the clips pane, and played at once while the
    // next part is being written and sampled
    clip(detail) {
      const video = detail.video;
      const url = api.apiURL(`/view?${new URLSearchParams({ filename: video.filename, subfolder: video.subfolder, type: video.type })}`);
      (state.live = state.live || [])[detail.index] = url;
      refresh();
    },
    // the live sampling preview comes from the Live Preview node upstream, at its
    // resolution / quality / fps settings: a short mp4 (or still) per sampling step
    live(detail) {
      if (!detail.image) return;
      // sampling frames land in the live store, which the Current pane reads as one animated WebP;
      // a finished clip's video is put away so it does not cover the new sampling
      liveVideo.pause();
      liveVideo.removeAttribute("src");
      liveVideo.style.display = "none";
      liveStrip.textContent = `${detail.label || "live preview"} · step ${detail.step}/${detail.total}`;
      liveStrip.style.display = "block";
      refresh();
    },
    // the plan as it was accepted, to keep and edit
    planned(detail) {
      put("parts_json", JSON.stringify(detail.parts));
      set("auto", "plan_story", detail.plan_story);
      set("auto", "plan_about", detail.plan_about);
      set("auto", "filled", detail.filled);
      for (const [name, words] of Object.entries(detail.filled?.notes || {})) set("notes", name, words);
      const assets = json("items", []);
      for (const item of assets) item.description = detail.filled?.assets?.[item.id] ?? item.description;
      put("items", JSON.stringify(assets));
      set("auto", "planned", true);
      state.selected = { type: "part", index: 0 };
      refresh();
    },
  };
  directors.add(self);
  const connected = node.onConnectionsChange;
  node.onConnectionsChange = function () { const result = connected?.apply(this, arguments); requestAnimationFrame(refresh); return result; };
  const removed = node.onRemoved;
  node.onRemoved = function () { stop(); sized.disconnect(); overlay?.remove(); directors.delete(self); return removed?.apply(this, arguments); };
  refresh();
  return self;
}

// the live store outlives a page refresh; clear it before the pane reads it again
let liveStoreReady = null;
function resetLiveStore() {
  liveStoreReady = api.fetchApi("/promptforge/live/clear", { method: "POST" }).catch(() => {});
  return liveStoreReady;
}

app.registerExtension({
  name: "PromptForge.V2Director",
  setup() {
    // a finished, failed or stopped run leaves no preview behind: the pane is emptied
    const clearFrame = () => {
      if (liveImage.src) { liveImage.dataset.live = ""; liveImage.removeAttribute("src"); liveImage.style.display = "none"; }
      liveImage.dataset.stamp = "";
      resetLiveStore();
      // the preview encoder finishes its last job after the run reports success
      setTimeout(resetLiveStore, 1500);
    };
    api.addEventListener("execution_success", clearFrame);
    api.addEventListener("execution_error", clearFrame);
    api.addEventListener("execution_interrupted", clearFrame);
    // a refreshed page must not replay the previous run's sampling
    api.fetchApi("/queue").then((response) => response.json()).then((queue) => {
      if (!(queue.queue_running && queue.queue_running.length)) resetLiveStore();
      else liveStoreReady = Promise.resolve();
    }).catch(() => resetLiveStore());
    api.addEventListener("promptforge.v2.plan", ({ detail }) => {
      for (const entry of directors) if (String(entry.node.id) === detail.node) entry.planned(detail);
    });
    api.addEventListener("promptforge.v2.clip", ({ detail }) => {
      for (const entry of directors) if (String(entry.node.id) === detail.node) entry.clip(detail);
    });
    api.addEventListener("promptforge.preview", ({ detail }) => {
      const source = app.graph.getNodeById(Number(detail.node));
      if (!source) return;
      // the preview is built into the Director: its own events drive the monitor.
      // A Live Preview node upstream still works for older workflows.
      const own = [...directors].some((entry) => entry.node === source);
      if (!own && source.type !== "PROMPTFORGE_V2_PREVIEW_SETTINGS") return;
      for (const entry of directors) {
        if (source === entry.node || upstreamNodes(entry.node).some((node) => node === source)) entry.live(detail);
      }
    });
    api.addEventListener("execution_start", () => {
      resetLiveStore();
      for (const entry of directors) {
        entry.node.promptforgeDirector?.clearLive?.();
      }
    });
    api.addEventListener("executed", ({ detail }) => {
      const source = app.graph.getNodeById(Number(detail.node));
      for (const entry of directors) {
        if (detail.output?.promptforge_prompts && source === entry.node) entry.prompts(detail.output.promptforge_prompts);
        const saved = source?.comfyClass === SAVE && detail.output?.images?.[0];
        if (saved) entry.result(api.apiURL(`/view?${new URLSearchParams({ filename: saved.filename, subfolder: saved.subfolder, type: saved.type })}`));
      }
    });
  },
  beforeRegisterNodeDef(nodeType, nodeData) {
    definitions[nodeData.name] = nodeData;
    if (nodeData.name !== NODE) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = created?.apply(this, arguments);
      this.promptforgeDirector = director(this);
      this.setSize([Math.max(this.size[0], 1720), Math.max(this.size[1], 1160)]);
      return result;
    };
    const configure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = configure?.apply(this, arguments);
      requestAnimationFrame(() => this.promptforgeDirector?.load());
      return result;
    };
  },
});

window.__pfDirectorLoaded = true;
