// The H3 Director: one panel for the references, the story, the parts and every setting of a long video.
import { app } from "../../scripts/app.js";
import { referenceBoard } from "./promptforge_refs.js";
import { partCards } from "./promptforge_h3_long.js";
import { h3Size } from "./promptforge_format_v2.js";

const NODE = "PROMPTFORGE_V2_H3_DIRECTOR";
const SOURCE = {
  format: "PROMPTFORGE_V2_H3_FORMAT", references: "PROMPTFORGE_V2_H3_REFERENCES", sampling: "PROMPTFORGE_V2_H3_SAMPLING_SETTINGS",
  upscale: "PROMPTFORGE_V2_H3_UPSCALE_SETTINGS", continuity: "PROMPTFORGE_V2_H3_CONTINUITY", run: "PROMPTFORGE_V2_H3_SEQUENCE",
  parts: "PROMPTFORGE_V2_H3_PARTS", writer: "PROMPTFORGE_V2_H3_PROMPT_WRITER", notes: "PROMPTFORGE_V2_H3_PROMPT",
  performance: "PROMPTFORGE_V2_PERFORMANCE", speedup: "PROMPTFORGE_V2_H3_SPEEDUP",
};
const STORED = ["parts_json", "story", "settings", "notes", "items", "sam3_checkpoint"];
const SAMPLING = ["steps", "cfg", "sampler_name", "scheduler", "shift_video", "shift_audio", "refine_steps", "refine_cfg", "refine_sampler", "refine_scheduler", "start_sigma"];
const fields = (section, ...names) => names.map((name) => [section, name]);
// title, fields, open at first; an optional section is applied only while its box is ticked
const SECTIONS = [
  { title: "Size and length", open: true, fields: fields("format", "aspect", "orientation", "megapixels", "width", "height", "seconds", "divisible_by") },
  { title: "First pass", open: true, fields: fields("sampling", "steps", "cfg", "sampler_name", "scheduler", "shift_video", "shift_audio") },
  { title: "Second pass", open: true, fields: [...fields("upscale", "enabled", "upscale_model", "mode", "percent", "megapixels"),
    ...fields("sampling", "refine_steps", "refine_cfg", "refine_sampler", "refine_scheduler", "start_sigma")] },
  { title: "How parts join", open: true, fields: fields("continuity", "mode", "carried_frames", "transition", "overlap_frames", "match_levels", "anchor_color") },
  { title: "Prompt and sound", fields: fields("notes", "source", "soundscape", "music", "negative", "negative_goes_to") },
  { title: "Writer (idea and action parts)", fields: fields("writer", "writer_llm", "llm_quantization", "llm_context_size", "llm_local_path", "llm_mmproj_path",
    "writer_preset", "style_prefix", "temperature", "top_p", "top_k", "repetition_penalty", "presence_penalty", "max_tokens", "length_words",
    "thinking", "thinking_tokens", "checks", "retries", "agentic", "revisions") },
  { title: "Saving and seeds", fields: [...fields("parts", "seed_policy"), ...fields("run", "max_parts", "save_first_pass")] },
  { title: "References", fields: [...fields("references", "ref_image_size", "frame_fit")] },
  { title: "Performance", optional: "performance", fields: fields("performance", "attention", "ffn_chunks", "sparse_attention", "keep_percent", "use_slg", "slg_layers", "slg_start", "slg_end") },
  { title: "Experimental speedup", optional: "speedup", fields: fields("speedup", "sol_attention", "sol_tau", "sol_start_percent", "sol_end_percent",
    "sol_extra_tokens", "attention_backend", "keep_models_for_first_pass") },
];
const LABELS = {
  "format.seconds": "part length (s)", "format.divisible_by": "divisible by", "writer.writer_llm": "writer model", "writer.llm_quantization": "quantization",
  "writer.llm_context_size": "context size", "writer.llm_local_path": "model path", "writer.llm_mmproj_path": "vision file", "upscale.enabled": "second pass",
  "upscale.megapixels": "second pass MP", "upscale.mode": "size second pass by", "continuity.mode": "next part starts from", "notes.source": "parts are", "notes.negative_goes_to": "negative goes to",
  "writer.writer_preset": "template", "writer.length_words": "longest (words)", "performance.use_slg": "skip layer guidance",
  "run.max_parts": "parts per run (0 all)", "speedup.sol_attention": "sol attention",
};
// settings that mean nothing with the others as they are
const SHOWN = {
  ...Object.fromEntries(["slg_layers", "slg_start", "slg_end"].map((name) => [`performance.${name}`, (get) => get("performance", "use_slg")])),
  "writer.thinking_tokens": (get) => get("writer", "thinking") === "on", "writer.revisions": (get) => get("writer", "agentic"),
  "format.orientation": (get) => get("format", "aspect") !== "custom", "format.megapixels": (get) => get("format", "aspect") !== "custom",
  "format.width": (get) => get("format", "aspect") === "custom", "format.height": (get) => get("format", "aspect") === "custom",
  "upscale.upscale_model": (get) => get("upscale", "enabled"), "upscale.mode": (get) => get("upscale", "enabled"),
  "upscale.percent": (get) => get("upscale", "enabled") && get("upscale", "mode") !== "megapixels",
  "upscale.megapixels": (get) => get("upscale", "enabled") && get("upscale", "mode") === "megapixels",
  ...Object.fromEntries(["refine_steps", "refine_cfg", "refine_sampler", "refine_scheduler", "start_sigma"].map((name) => [`sampling.${name}`, (get) => get("upscale", "enabled")])),
  ...Object.fromEntries(["carried_frames", "transition", "overlap_frames", "match_levels", "anchor_color"].map((name) => [`continuity.${name}`, (get) => get("continuity", "mode") !== "independent"])),
};
const SOCKETS = {
  t2v: "Text only: the story and each part's text make the video.", i2v: "The first picture here opens the video. A picture wired to first_frame wins.",
  l2v: "The first picture here is where the video ends. A picture wired to last_frame wins.",
  fl2v: "The first picture here opens the video and the second ends it. Pictures wired to first_frame and last_frame win.",
};
const FIELD = "background:var(--comfy-input-bg,#333);color:var(--input-text,#ddd);border:1px solid var(--border-color,#555);border-radius:4px;font:12px sans-serif;box-sizing:border-box;padding:3px 5px;min-width:0;width:100%";
const CHIP = "cursor:pointer;font:12px sans-serif;padding:4px 10px;border-radius:5px;color:#eef5fa;border:1px solid ";
const COLUMN = "display:flex;flex-direction:column;gap:6px;min-height:0;overflow:hidden";
const HEADING = "font:600 13px sans-serif;flex:none";

const definitions = {};
const widget = (node, name) => node.widgets?.find((entry) => entry.name === name);
function element(tag, style = "", props = {}) {
  const result = Object.assign(document.createElement(tag), props);
  result.style.cssText = style;
  return result;
}

// type, choices and default of a setting, read from the node that owns it
function spec(section, name) {
  if (section === "notes" && name === "source") return { options: ["raw", "idea", "action"], value: "raw", tip: "What a part's text is unless its card says otherwise." };
  const input = definitions[SOURCE[section]]?.input;
  const entry = input?.required?.[name] ?? input?.optional?.[name];
  if (!entry) return null;
  const [type, settings = {}] = entry;
  const options = Array.isArray(type) ? type : type === "COMBO" ? settings.options : null;
  return { type, options, settings, value: settings.default ?? options?.[0] ?? (type === "BOOLEAN" ? false : ""), tip: settings.tooltip };
}

function director(node) {
  const json = (name) => { try { return JSON.parse(widget(node, name).value || "{}"); } catch { return {}; } };
  const store = (name, value) => {
    node.graph?.beforeChange();
    widget(node, name).value = value;
    node.graph?.afterChange();
    node.setDirtyCanvas?.(true, true);
  };
  const section = (key) => (key === "notes" ? json("notes") : json("settings")[key] || {});
  const get = (key, name) => section(key)[name] ?? spec(key, name)?.value;
  function set(key, name, value) {
    if (key === "notes") return store("notes", JSON.stringify({ ...json("notes"), [name]: value }));
    const settings = json("settings");
    settings[key] = { ...settings[key], [name]: value };
    store("settings", JSON.stringify(settings));
  }

  const frame = element("div", "position:relative;width:100%;height:100%;min-width:0;overflow:hidden;contain:layout paint");
  const root = element("div", "position:absolute;inset:0;display:flex;flex-direction:column;gap:8px;color:var(--input-text,#ddd);font:12px sans-serif");
  frame.append(root);
  for (const name of ["pointerdown", "wheel", "keydown", "contextmenu"]) frame.addEventListener(name, (event) => event.stopPropagation());

  const modes = element("div", "display:flex;gap:4px;flex-wrap:wrap");
  const summary = element("div", "opacity:.85;flex:1;min-width:180px");
  const runName = element("input", FIELD + ";width:260px", { placeholder: "run name: empty keeps nothing", title: spec("run", "run_name")?.tip || "" });
  const newName = element("button", CHIP + "#65717c;background:#252b31", { type: "button", textContent: "New run name" });
  const review = element("input", "", { type: "checkbox" });
  const reviewLabel = element("label", "display:flex;gap:4px;align-items:center;cursor:pointer", { title: spec("run", "review")?.tip || "" });
  reviewLabel.append(review, "ask me after each part");
  runName.addEventListener("input", () => set("run", "run_name", runName.value));
  review.addEventListener("change", () => set("run", "review", review.checked));
  newName.addEventListener("click", () => {
    const now = new Date(), two = (value) => String(value).padStart(2, "0");
    runName.value = `video ${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())} ${two(now.getHours())}${two(now.getMinutes())}${two(now.getSeconds())}`;
    set("run", "run_name", runName.value);
  });
  const header = element("div", "display:flex;gap:10px;align-items:center;flex-wrap:wrap;flex:none");
  header.append(modes, summary, runName, newName, reviewLabel);

  const board = referenceBoard(node);
  const references = element("div", COLUMN);
  const hint = element("div", "opacity:.7;line-height:1.4;padding:8px;border:1px dashed #fff3;border-radius:6px");
  // two cards side by side in this column
  const holder = element("div", "flex:1;min-height:0;--pfr-card:220px");
  holder.append(board.root);
  references.append(element("div", HEADING, { textContent: "References" }), hint, holder);

  const story = element("textarea", FIELD + ";height:92px;resize:vertical;flex:none", {
    placeholder: "What holds for every part: who is who, the look, the place. With references, call them by their names." });
  story.addEventListener("input", () => store("story", story.value));
  const cards = element("div", "flex:1;min-height:0");
  cards.append(partCards(node, "default", "What happens in this part."));
  const parts = element("div", COLUMN);
  parts.append(element("div", HEADING, { textContent: "Story" }), story, element("div", HEADING, { textContent: "Parts" }), cards);

  const settings = element("div", "display:flex;flex-direction:column;gap:6px;min-height:0;overflow:auto;padding-right:4px");
  const painters = [];
  function control(key, name) {
    const info = spec(key, name);
    if (!info) return null;
    const id = `${key}.${name}`;
    let input;
    if (info.options) {
      input = element("select", FIELD);
      for (const option of info.options) input.append(new Option(option, option));
    } else if (info.type === "BOOLEAN") input = element("input", "justify-self:start", { type: "checkbox" });
    else if (info.type === "INT" || info.type === "FLOAT") input = element("input", FIELD, { type: "number", min: info.settings.min, max: info.settings.max, step: info.settings.step ?? "any" });
    else if (info.settings.multiline) input = element("textarea", FIELD + ";height:52px;resize:vertical");
    else input = element("input", FIELD);
    const boolean = info.type === "BOOLEAN";
    input.addEventListener(info.options || boolean ? "change" : "input", () => {
      if ((info.type === "INT" || info.type === "FLOAT") && input.value === "") return;
      set(key, name, boolean ? input.checked : info.type === "INT" || info.type === "FLOAT" ? Number(input.value) : input.value);
      refresh();
    });
    const label = element("label", "opacity:.85", { textContent: LABELS[id] || name.replaceAll("_", " "), title: info.tip || "" });
    input.title = info.tip || "";
    painters.push(() => {
      const value = get(key, name);
      // a saved pick this machine does not list is shown as it is, not blanked
      if (info.options && ![...input.options].some((option) => option.value === String(value))) input.append(new Option(value, value));
      if (boolean) input.checked = Boolean(value);
      else if (document.activeElement !== input) input.value = value;
      const shown = SHOWN[id]?.(get) ?? true;
      label.style.display = input.style.display = shown ? "" : "none";
    });
    return [label, input];
  }
  for (const part of SECTIONS) {
    const box = element("details", "border:1px solid #fff2;border-radius:8px;padding:6px 8px;background:#ffffff08;flex:none", { open: Boolean(part.open) });
    const title = element("summary", "cursor:pointer;font:600 12px sans-serif", { textContent: part.title });
    const grid = element("div", "display:grid;grid-template-columns:128px minmax(0,1fr);gap:4px 8px;align-items:center;margin-top:6px");
    box.append(title);
    if (part.optional) {
      const on = element("input", "", { type: "checkbox" });
      const label = element("label", "display:flex;gap:5px;align-items:center;margin-top:6px;cursor:pointer");
      label.append(on, "apply these here (leave off when a node of its own does it)");
      on.addEventListener("change", () => {
        const saved = json("settings");
        if (on.checked) saved[part.optional] ||= {}; else delete saved[part.optional];
        store("settings", JSON.stringify(saved));
        refresh();
      });
      painters.push(() => { on.checked = Boolean(json("settings")[part.optional]); grid.style.opacity = on.checked ? "1" : ".45"; grid.inert = !on.checked; });
      box.append(label);
    }
    for (const [key, name] of part.fields) grid.append(...(control(key, name) || []));
    box.append(grid);
    settings.append(box);
  }

  const body = element("div", "display:grid;gap:12px;flex:1;min-height:0;grid-template-rows:minmax(0,1fr)");
  body.append(references, parts, settings);
  root.append(header, body);

  function describe() {
    const values = ["width", "height", "seconds", "aspect", "megapixels", "orientation", "divisible_by"].map((name) => ({ name, value: get("format", name) }));
    const size = h3Size({ widgets: values, inputs: [] }).split("\n")[0];
    let list = [];
    try { list = JSON.parse(widget(node, "parts_json").value); } catch { /* the cards say what is wrong */ }
    const seconds = list.reduce((sum, part) => sum + (Number(part.seconds ?? get("format", "seconds")) || 0), 0);
    summary.textContent = `${list.length} part${list.length === 1 ? "" : "s"}, about ${Math.round(seconds * 10) / 10} s. ${size}${get("upscale", "enabled") ? ", then the second pass" : ""}`;
  }
  function refresh() {
    const mode = get("references", "mode");
    modes.replaceChildren(...(spec("references", "mode")?.options || []).map((name) => {
      const chip = element("button", CHIP + (name === mode ? "#78c9ff;background:#24445a" : "#65717c;background:#252b31"), { type: "button", textContent: name });
      chip.addEventListener("click", () => { set("references", "mode", name); refresh(); });
      return chip;
    }));
    const lanes = mode !== "t2v";
    body.style.gridTemplateColumns = `${lanes ? "minmax(0,1.1fr)" : "220px"} minmax(0,1.5fr) minmax(320px,.9fr)`;
    holder.style.display = lanes ? "" : "none";
    hint.textContent = SOCKETS[mode] || (mode === "continue" ? "Connect the video to go on from to source_video, or add it under Videos." : "");
    hint.style.display = hint.textContent ? "" : "none";
    if (document.activeElement !== runName) runName.value = get("run", "run_name") || "";
    review.checked = Boolean(get("run", "review"));
    if (document.activeElement !== story) story.value = widget(node, "story").value || "";
    for (const paint of painters) paint();
    describe();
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
  node.addDOMWidget("director", "promptforge_v2", frame, { serialize: false, getMinHeight: () => 900 });
  // the part cards change their own widget, so the totals are re-read on a short timer
  const timer = setInterval(() => { if (node.graph) describe(); }, 500);
  const removed = node.onRemoved;
  node.onRemoved = function () { clearInterval(timer); return removed?.apply(this, arguments); };
  refresh();
  return () => { board.redraw(); node.promptforgeLoadParts?.(); refresh(); };
}

app.registerExtension({
  name: "PromptForge.V2Director",
  beforeRegisterNodeDef(nodeType, nodeData) {
    definitions[nodeData.name] = nodeData;
    if (nodeData.name !== NODE) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = created?.apply(this, arguments);
      this.promptforgeDirector = director(this);
      this.setSize([Math.max(this.size[0], 1720), Math.max(this.size[1], 1080)]);
      return result;
    };
    const configure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = configure?.apply(this, arguments);
      requestAnimationFrame(() => this.promptforgeDirector?.());
      return result;
    };
  },
});
