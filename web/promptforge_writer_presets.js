import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

// Prompt Writer presets: the model and how it writes. The chooser sits in the panel under the settings, so the node keeps its height.
const NODES = ["PROMPTFORGE_V2_IMAGE_PROMPT_WRITER", "PROMPTFORGE_V2_H3_PROMPT_WRITER"];
const FIELDS = ["temperature", "top_p", "top_k", "repetition_penalty", "presence_penalty", "thinking", "thinking_tokens", "max_tokens", "retries", "checks",
  "agentic", "revisions", "length_words", "llm_quantization", "llm_context_size"];
const TAGS = /^(\s*\[[^\]]+\])+\s*/;
const SIZE = /\s*\[[^\]]*\]\s*$/;
const BOX = "background:var(--comfy-input-bg,#1b2026);color:var(--input-text,#e7eef5);border:1px solid #46545f;border-radius:4px;font:11px system-ui,sans-serif;padding:2px 4px";

const widget = (node, name) => node.widgets?.find((entry) => entry.name === name);
const element = (tag, props = {}, css = "") => Object.assign(document.createElement(tag), props, css ? { style: css } : {});

async function fetchPresets() {
  const response = await api.fetchApi("/promptforge/v2/writer-presets");
  return response.ok ? response.json() : {};
}

function setValue(node, name, value) {
  const target = widget(node, name);
  if (!target || value === undefined) return;
  const options = target.options?.values;
  const next = typeof target.value === "boolean" ? Boolean(value) : typeof target.value === "number" ? Number(value) : String(value);
  if (Array.isArray(options) && !options.includes(next)) return;
  target.value = next;
  target.callback?.(next);
}

// the writer list puts models on disk first, so the first match is the one that is ready
function pickModel(node, parts) {
  const target = widget(node, "writer_llm");
  const listed = (target?.options?.values || []).filter((entry) => typeof entry === "string" && !entry.startsWith("──"));
  for (const part of parts || []) {
    const found = listed.find((entry) => entry.toLowerCase().includes(String(part).toLowerCase()));
    if (found) return found;
  }
  return null;
}

function apply(node, preset) {
  const model = pickModel(node, preset.model);
  if (model) setValue(node, "writer_llm", model);
  for (const name of FIELDS) setValue(node, name, preset.settings?.[name]);
  node.setDirtyCanvas?.(true, true);
  return model ? "" : " (its model is not in the list: the current model stays)";
}

// the preset row and its message line, over any node-like object holding the writer settings as widgets
export function writerPresetChooser(node) {
  const bar = element("div", { className: "pfwp" }, "display:flex;gap:4px;align-items:center;flex:0 0 auto");
  const pick = element("select", { ariaLabel: "Writer preset", title: "Model and sampling for the writer" }, `${BOX};flex:1;min-width:0`);
  const save = element("button", { textContent: "Save", type: "button", title: "Save the model and sampling as a preset" }, `${BOX};cursor:pointer`);
  const remove = element("button", { textContent: "Delete", title: "Delete this preset (your own only)" }, `${BOX};cursor:pointer`);
  const note = element("div", {}, "font:11px system-ui,sans-serif;color:#9fc7e4;flex:0 0 auto");
  note.hidden = true;
  bar.append(pick, save, remove);
  let presets = {};
  const say = (message) => { note.textContent = message; note.hidden = !message; };
  const fill = (selected = "") => {
    pick.replaceChildren(element("option", { value: "", textContent: "Writer preset..." }));
    for (const [title, mine] of [["Built in", false], ["Yours", true]]) {
      const entries = Object.entries(presets).filter(([, preset]) => !!preset.user === mine);
      if (!entries.length) continue;
      const group = element("optgroup", { label: title });
      for (const [key, preset] of entries) group.append(element("option", { value: key, textContent: preset.label || key, title: preset.source || "" }));
      pick.append(group);
    }
    pick.value = selected;
    remove.disabled = !presets[selected]?.user;
  };
  const load = async (selected) => { presets = await fetchPresets(); fill(selected); };
  pick.addEventListener("change", () => {
    const preset = presets[pick.value];
    remove.disabled = !preset?.user;
    if (preset) say(`${preset.label}: ${preset.source || "applied"}${apply(node, preset)}`);
    else say("");
  });
  save.addEventListener("click", async () => {
    const name = window.prompt("Name for this writer preset", presets[pick.value]?.user ? presets[pick.value].label : "");
    if (!name?.trim()) return;
    const core = String(widget(node, "writer_llm")?.value || "").replace(TAGS, "").replace(SIZE, "").trim();
    const settings = {};
    for (const field of FIELDS) if (widget(node, field)) settings[field] = widget(node, field).value;
    const response = await api.fetchApi("/promptforge/v2/writer-presets", { method: "POST", body: JSON.stringify({ name: name.trim(), settings, model: core ? [core] : [] }) });
    const answer = await response.json();
    if (!response.ok) return say(answer.error || "Could not save the preset.");
    presets = answer.presets;
    fill(answer.key);
    say(`Saved "${name.trim()}".`);
  });
  remove.addEventListener("click", async () => {
    if (!presets[pick.value]?.user) return;
    const response = await api.fetchApi(`/promptforge/v2/writer-presets?key=${encodeURIComponent(pick.value)}`, { method: "DELETE" });
    if (response.ok) { presets = (await response.json()).presets; fill(""); say("Deleted."); }
  });
  load("");
  return { bar, note };
}

function addChooser(node) {
  const text = node.promptforgeV2Output;
  const host = text?.parentElement;
  if (!host || host.querySelector(".pfwp")) return !!host;
  const { bar, note } = writerPresetChooser(node);
  host.insertBefore(note, text);
  host.insertBefore(bar, note);
  return true;
}

app.registerExtension({
  name: "PromptForge.WriterPresets",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (!NODES.includes(nodeData.name)) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = created?.apply(this, arguments);
      // the text panel is built a moment after the node
      let tries = 0;
      const timer = setInterval(() => { if (addChooser(this) || ++tries > 60) clearInterval(timer); }, 250);
      return result;
    };
  },
});
