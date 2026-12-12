// The edit picks belong inside the Prompt node's own panel: native widgets would sit under it and overlap.
import { app } from "../../scripts/app.js";

const PROMPT_NODES = ["PROMPTFORGE_V2_IMAGE_PROMPT", "PROMPTFORGE_V2_H3_PROMPT"];
const MODEL_NODES = ["PROMPTFORGE_V2_IMAGE_MODEL", "PROMPTFORGE_V2_H3_MODEL"];
const MODES = {
  krea2: ["off", "in-place", "add object", "remove object", "swap background", "restyle", "person into scene", "two people", "two references"],
  moss_image: ["off", "in-place"],
  minimax_image: ["off", "in-place", "combine references", "character swap", "place or prop"],
};
// the stored value stays stable; the menu says what the mode really does
const MODE_LABELS = { "two people": "two people into new scene" };
const FIELD = "flex:1 1 110px;min-width:0;background:var(--comfy-input-bg,#0f1419);color:var(--input-text,#e7eef5);border:1px solid #3b4a56;border-radius:4px;padding:3px 5px;font:11px sans-serif";

const widget = (node, name) => node.widgets?.find((entry) => entry.name === name);
const element = (tag, props = {}, css = "") => Object.assign(document.createElement(tag), props, css ? { style: css } : {});
// the graph keeps links in a Map now; older builds expose a plain object
const linkTo = (id) => app.graph?.getLink?.(id) ?? app.graph?.links?.get?.(id) ?? app.graph?.links?.[id];

function hideNative(item) {
  if (!item) return;
  item.hidden = true;
  item.computeSize = () => [0, -4];
  for (const holder of [item.element, item.inputEl]) if (holder) holder.style.display = "none";
}

function upstreamModel(node) {
  const seen = new Set();
  let current = node;
  for (let depth = 0; depth < 40 && current; depth += 1) {
    if (MODEL_NODES.includes(current.type)) return current;
    const input = current.inputs?.find((entry) => entry.name === "pipe" && entry.link != null);
    if (!input || seen.has(input.link)) break;
    seen.add(input.link);
    current = app.graph?.getNodeById?.(linkTo(input.link)?.origin_id);
  }
  return null;
}

function sync(node) {
  const model = upstreamModel(node);
  if (!model) return;
  for (const name of ["edit_mode", "edit_frame", "edit_lora"]) {
    const from = widget(node, name);
    const to = widget(model, name);
    if (!from || !to) continue;
    to.value = from.value;
    to.callback?.(from.value);
  }
  model.setDirtyCanvas?.(true, true);
}

const REFERENCE_NODE = "PROMPTFORGE_V2_IMAGE_REFERENCES";

function upstreamReferences(node) {
  const seen = new Set();
  let current = node;
  for (let depth = 0; depth < 40 && current; depth += 1) {
    if (current.type === REFERENCE_NODE) return current;
    const input = current.inputs?.find((entry) => entry.name === "pipe" && entry.link != null);
    if (!input || seen.has(input.link)) break;
    seen.add(input.link);
    current = app.graph?.getNodeById?.(linkTo(input.link)?.origin_id);
  }
  return null;
}

function attachReferences(node, row) {
  const box = element("div", {}, "display:none;flex-direction:column;gap:3px;padding:2px 0");
  const title = element("span", { textContent: "What each picture is for" }, "font-size:11px;opacity:.7");
  box.append(title);
  const lines = element("div", {}, "display:flex;flex-direction:column;gap:3px");
  box.append(lines);
  row.after(box);

  const paint = () => {
    const refs = upstreamReferences(node);
    const items = (() => {
      try { return JSON.parse(widget(refs, "items")?.value || "[]"); } catch { return []; }
    })();
    const images = items.filter((item) => item.kind === "image" && item.enabled !== false && String(item.slot || "") !== "none");
    const family = widget(upstreamModel(node), "family")?.value || "";
    box.style.display = node.promptforgeEditVisible && images.length ? "flex" : "none";
    const wanted = images.map((item) => `${item.file}:${item.name || ""}:${item.slot || ""}`).join("|");
    if (box.dataset.files === wanted && box.dataset.count === String(images.length)) return;
    box.dataset.files = wanted;
    box.dataset.count = String(images.length);
    lines.replaceChildren();
    images.forEach((item, index) => {
      const line = element("label", {}, "display:flex;gap:5px;align-items:flex-start;font-size:11px");
      const slot = String(item.slot || "").toLowerCase();
      const tag = family === "krea2"
        ? (slot === "b" ? "Picture B" : slot === "a" ? "Picture A" : index === 0 ? "Picture A" : "Picture B")
        : (item.name || `Picture ${index + 1}`);
      const number = element("span", { textContent: tag }, "opacity:.65;flex:0 0 auto");
      const input = element("textarea", { rows: 1, value: item.description || "", placeholder: "what this picture gives the edit" },
        `${FIELD};resize:none;min-height:26px;max-height:96px;line-height:1.35;overflow:hidden`);
      // start one line tall and grow to the text, so a long instruction is readable without dragging
      const grow = () => {
        const cap = 96;
        input.style.height = "auto";
        const needed = Math.max(26, input.scrollHeight + 2);
        input.style.height = `${Math.min(cap, needed)}px`;
        input.style.overflowY = needed > cap ? "auto" : "hidden";
      };
      setTimeout(grow, 0);
      input.addEventListener("input", grow);
      input.addEventListener("change", () => {
        const target = widget(upstreamReferences(node), "items");
        if (!target) return;
        let list;
        try { list = JSON.parse(target.value || "[]"); } catch { return; }
        const hit = list.filter((entry) => entry.kind === "image" && entry.enabled !== false)[index];
        if (!hit) return;
        hit.description = input.value;
        target.value = JSON.stringify(list);
        target.callback?.(target.value);
        node.setDirtyCanvas?.(true, true);
      });
      line.append(number, input);
      lines.append(line);
    });
    node.promptforgeRefit?.();
  };
  node.promptforgeReferencePaint = paint;
  setInterval(paint, 1500);
  if (!window.promptforgeReferenceHook) {
    window.promptforgeReferenceHook = true;
    window.addEventListener("promptforge:references", () => {
      for (const entry of app.graph?._nodes || []) {
        entry.promptforgeReferencePaint?.();
        entry.promptforgeRefit?.();
      }
    });
  }
  return paint;
}

function attachPrompt(node) {
  if (node.promptforgeEditPanel) return;
  const host = widget(node, "prompt_controls");
  if (!host?.element) return;
  // the panel's own column, not its scrolling frame: rows must take part in the same layout as the prompt boxes
  const column = host.element.querySelector("div") || host.element;
  node.promptforgeEditPanel = true;
  const row = element("div", {}, "display:flex;gap:5px;align-items:center;flex-wrap:wrap;padding:2px 0");
  const label = element("span", { textContent: "Edit" }, "font-size:11px;opacity:.7;flex:0 0 auto");
  const mode = element("select", { title: "What this edit does" }, FIELD);
  const lora = element("select", { title: "Krea: auto picks by the mode" }, FIELD);
  const frame = element("select", { title: "Output frame" }, FIELD);
  for (const [value, text] of [["auto", "auto LoRA"], ["identity edit", "identity edit"], ["general edit", "general edit"]]) lora.append(new Option(text, value));
  for (const [value, text] of [["fit base reference", "fit reference"], ["custom size", "custom size"]]) frame.append(new Option(text, value));
  row.append(label, mode, lora, frame);
  column.prepend(row);

  const referencePaint = attachReferences(node, row);
  node.promptforgeEditPaint = () => {
    const model = upstreamModel(node);
    const edit = widget(model, "edit_model")?.value === true;
    node.promptforgeEditVisible = edit;
    referencePaint();
    row.style.display = edit ? "flex" : "none";
    if (!edit) return;
    // the hidden Model widgets are what Edit Prepare and the LoRA stack read; a workflow loaded
    // before this panel attached would keep its stale mirror, so push the panel's values down here
    sync(node);
    const family = widget(model, "family")?.value || "";
    const allowed = MODES[family] || [...new Set(Object.values(MODES).flat())];
    if (mode.options.length !== allowed.length) mode.replaceChildren(...allowed.map((value) => new Option(MODE_LABELS[value] || value, value)));
    mode.value = widget(node, "edit_mode")?.value || "off";
    lora.value = widget(node, "edit_lora")?.value || "auto";
    frame.value = widget(node, "edit_frame")?.value || "fit base reference";
    lora.style.display = family === "krea2" ? "" : "none";
    node.promptforgeRefit?.();
  };
  const write = (name, value) => {
    const target = widget(node, name);
    if (!target) return;
    target.value = value;
    target.callback?.(value);
    sync(node);
    node.promptforgeEditPaint?.();
    node.setDirtyCanvas?.(true, true);
  };
  mode.addEventListener("change", () => write("edit_mode", mode.value));
  lora.addEventListener("change", () => write("edit_lora", lora.value));
  frame.addEventListener("change", () => write("edit_frame", frame.value));

  for (const name of ("edit_mode", "edit_lora", "edit_frame")) hideNative(widget(node, name));
  const configured = node.onConfigure;
  node.onConfigure = function (info) {
    const result = configured?.apply(this, arguments);
    setTimeout(() => { node.promptforgeEditPaint?.(); sync(node); }, 80);
    return result;
  };
  setTimeout(() => node.promptforgeEditPaint?.(), 300);
  setInterval(() => node.promptforgeEditPaint?.(), 1500);
}

app.registerExtension({
  name: "PromptForge.EditModeRow",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (PROMPT_NODES.includes(nodeData.name)) {
      const created = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const result = created?.apply(this, arguments);
        let tries = 0;
        const timer = setInterval(() => { if (attachPrompt(this) || ++tries > 80) clearInterval(timer); }, 200);
        return result;
      };
      return;
    }
    if (MODEL_NODES.includes(nodeData.name)) {
      const created = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const result = created?.apply(this, arguments);
        hideNative(widget(this, "edit_mode"));
        hideNative(widget(this, "edit_frame"));
        hideNative(widget(this, "edit_lora"));
        return result;
      };
    }
  },
  setup() {
    const walk = () => {
      for (const node of app.graph?._nodes || []) {
        if (PROMPT_NODES.includes(node.type)) attachPrompt(node);
      }
    };
    walk();
    const timer = setInterval(walk, 2000);
    setTimeout(() => clearInterval(timer), 30000);
    const original = app.graphToPrompt;
    app.graphToPrompt = async function (...args) {
      for (const node of app.graph?._nodes || []) if (PROMPT_NODES.includes(node.type)) sync(node);
      return original.apply(this, args);
    };
  },
});
