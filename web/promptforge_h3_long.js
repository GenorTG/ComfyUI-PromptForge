// Long H3 videos: part cards on the Parts node, a run name button on Sequence, and the review of each part.
import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const PARTS = "PROMPTFORGE_V2_H3_PARTS";
const SEQUENCE = "PROMPTFORGE_V2_H3_SEQUENCE";
const FIELD = "background:var(--comfy-input-bg,#333);color:var(--input-text,#ddd);border:1px solid var(--border-color,#555);border-radius:4px;font:12px sans-serif;box-sizing:border-box";
const BUTTON = FIELD + ";cursor:pointer;padding:3px 9px";

const widget = (node, name) => node.widgets?.find((entry) => entry.name === name);
function element(tag, style = "", props = {}) {
  const result = Object.assign(document.createElement(tag), props);
  result.style.cssText = style;
  return result;
}
function button(label, title, action, style = BUTTON) {
  const result = element("button", style, { textContent: label, title, type: "button" });
  result.addEventListener("click", action);
  return result;
}
const newSeed = () => String(Math.floor(Math.random() * 2 ** 48));

// seeds are kept as text: a 64-bit seed does not survive a browser number
function readParts(text) {
  const parts = JSON.parse(text.replace(/("seed"\s*:\s*)(\d+)/g, '$1"$2"'));
  if (!Array.isArray(parts) || parts.some((part) => !part || typeof part !== "object" || Array.isArray(part))) throw new Error("not a list of parts");
  return parts;
}

export function partCards(node, inherit = "as the Prompt node", empty = "What happens in this part. Empty uses the Prompt node's text.") {
  const store = widget(node, "parts_json");
  const story = widget(node, "story");
  if (story?.element) story.element.placeholder = "Story: what holds for every part (who is who, the look, the place)";
  const frame = element("div", "position:relative;width:100%;height:100%;min-width:0;overflow:hidden;contain:layout paint");
  const root = element("div", "position:absolute;inset:0;display:flex;flex-direction:column;gap:6px;overflow:auto;color:var(--input-text,#ddd);font:12px sans-serif");
  frame.append(root);
  frame.addEventListener("pointerdown", (event) => event.stopPropagation());
  frame.addEventListener("wheel", (event) => event.stopPropagation());
  let parts = [];
  let raw = false;
  const showRaw = (shown) => {
    raw = shown;
    store.hidden = !shown;
    store.options = { ...(store.options || {}), hidden: !shown };
    store.computeSize = shown ? undefined : () => [0, -4];
    if (store.element) store.element.style.display = shown ? "" : "none";
    node.setDirtyCanvas?.(true, true);
  };
  const save = () => {
    node.graph?.beforeChange();
    store.value = JSON.stringify(parts);
    node.graph?.afterChange();
  };
  const total = element("span", "opacity:.7;margin-left:auto");
  const count = () => {
    const seconds = parts.reduce((sum, part) => sum + (Number(part.seconds ?? 5) || 0), 0);
    total.textContent = `${parts.length} part${parts.length === 1 ? "" : "s"}, ${Math.round(seconds * 10) / 10} s`;
  };
  const edit = (action) => { action(); save(); render(); };

  function card(part, index) {
    const box = element("div", "display:flex;flex-direction:column;gap:4px;padding:6px;border:1px solid var(--border-color,#555);border-radius:6px;flex:none");
    const top = element("div", "display:flex;gap:4px;align-items:center;flex-wrap:wrap");
    const seconds = element("input", FIELD + ";width:58px", { type: "number", min: 0.5, step: 0.5, value: part.seconds ?? "", placeholder: "5", title: "How long this part is" });
    seconds.addEventListener("input", () => { if (seconds.value === "") delete part.seconds; else part.seconds = Number(seconds.value); save(); count(); });
    const source = element("select", FIELD, { title: "Raw: your text is the prompt. Idea or action: the Writer Model writes it." });
    for (const [value, label] of [["", inherit], ["raw", "raw text"], ["idea", "idea (writer)"], ["action", "action (writer)"]]) source.append(new Option(label, value));
    source.value = part.source || "";
    source.addEventListener("change", () => { if (source.value) part.source = source.value; else delete part.source; save(); });
    const seed = element("input", FIELD + ";width:118px", { value: part.seed ?? "", placeholder: "seed: automatic", title: "Empty: from Sampling Settings. A number fixes this part's seed." });
    seed.addEventListener("input", () => {
      seed.value = seed.value.replace(/\D/g, "");
      if (seed.value) part.seed = seed.value; else delete part.seed;
      save();
    });
    const move = (by) => edit(() => parts.splice(index + by, 0, ...parts.splice(index, 1)));
    const up = button("↑", "Move earlier", () => move(-1));
    const down = button("↓", "Move later", () => move(1));
    up.disabled = index === 0;
    down.disabled = index === parts.length - 1;
    const remove = button("✕", "Remove this part", () => edit(() => parts.splice(index, 1)));
    remove.disabled = parts.length === 1;
    // one block, so a narrow node wraps these four together
    const order = element("span", "display:flex;gap:4px;margin-left:auto");
    order.append(up, down, button("⧉", "Duplicate", () => edit(() => parts.splice(index + 1, 0, { ...part }))), remove);
    const scene = element("label", "display:flex;gap:3px;align-items:center;cursor:pointer", {
      title: "Off: this part carries straight on from the one before, as one shot. On: it cuts to a new scene and takes no frames from it." });
    const cut = element("input", "", { type: "checkbox", checked: Boolean(part.new_scene) });
    cut.addEventListener("change", () => { if (cut.checked) part.new_scene = true; else delete part.new_scene; save(); });
    scene.append(cut, "new scene");
    if (index === 0) scene.style.display = "none";
    top.append(element("b", "", { textContent: `Part ${index + 1}` }), seconds, element("span", "opacity:.7", { textContent: "s" }), source, seed, scene,
      button("New take", "Give this part a new seed. With a run_name, this part and the ones continuing from it render again.", () => edit(() => { part.seed = newSeed(); })),
      order);
    const text = element("textarea", FIELD + ";width:100%;height:72px;resize:vertical;padding:5px", { value: part.text || "",
      placeholder: empty });
    text.addEventListener("input", () => { part.text = text.value; save(); });
    box.append(top, text);
    return box;
  }

  function render() {
    const keep = root.scrollTop;
    const bar = element("div", "display:flex;gap:6px;align-items:center;flex:none");
    bar.append(
      button("+ Add part", "Add a part at the end. Parts already saved under the run_name are kept.", () => { edit(() => parts.push({ text: "", seconds: parts.at(-1)?.seconds ?? 5 })); root.scrollTop = root.scrollHeight; }),
      button(raw ? "Back to cards" : "Edit as JSON", "The same list as text", () => { if (raw) load(); else { showRaw(true); render(); } }),
      total);
    try {
      count();
      root.replaceChildren(bar, ...(raw ? [element("div", "opacity:.7", { textContent: "Edit parts_json above, then go back to the cards." })] : parts.map(card)));
    } catch (error) { root.replaceChildren(bar, element("div", "", { textContent: error.message })); }
    root.scrollTop = keep;
  }

  function load() {
    try {
      parts = readParts(store.value);
      showRaw(false);
      render();
    } catch (error) {
      parts = [];
      showRaw(true);
      raw = true;
      root.replaceChildren(element("div", "color:#e88", { textContent: `parts_json cannot be read (${error.message}). Fix it above.` }),
        button("Show cards", "Read parts_json again", load));
    }
  }
  const callback = store.callback;
  store.callback = function () { const result = callback?.apply(this, arguments); if (!raw) load(); return result; };
  node.promptforgeLoadParts = load;
  load();
  return frame;
}

let panel = null;
function closeReview() { panel?.remove(); panel = null; }

function chime() {
  try {
    const context = new AudioContext();
    const tone = context.createOscillator(), gain = context.createGain();
    gain.gain.value = 0.06;
    tone.frequency.value = 660;
    tone.connect(gain).connect(context.destination);
    tone.start();
    tone.stop(context.currentTime + 0.18);
    tone.onended = () => context.close();
  } catch { /* a browser that blocks sound still shows the panel */ }
}

function showReview(detail) {
  closeReview();
  panel = element("div", "position:fixed;right:16px;bottom:16px;width:min(660px,94vw);max-height:94vh;overflow:auto;z-index:10010;display:flex;flex-direction:column;gap:8px;padding:12px;box-sizing:border-box;background:var(--comfy-menu-bg,#222);color:var(--input-text,#ddd);border:2px solid #4a90e2;border-radius:8px;box-shadow:0 6px 24px #000a;font:13px sans-serif");
  panel.addEventListener("pointerdown", (event) => event.stopPropagation());
  panel.addEventListener("keydown", (event) => event.stopPropagation());
  const own = panel;
  const status = element("div", "color:#e88", { textContent: detail.notice });
  const video = element("video", "width:100%;max-height:44vh;background:#000;border-radius:6px", { controls: true, loop: true, autoplay: true,
    src: api.apiURL(`/view?${new URLSearchParams({ filename: detail.video.filename, subfolder: detail.video.subfolder, type: detail.video.type })}`) });
  const text = element("textarea", FIELD + ";width:100%;height:150px;min-height:70px;resize:vertical;padding:6px;flex:none", { value: detail.text });
  const seed = element("input", FIELD + ";width:180px;padding:4px", { value: detail.seed });
  seed.addEventListener("input", () => { seed.value = seed.value.replace(/\D/g, ""); });
  const send = async (action, values = {}) => {
    const reply = await api.fetchApi("/promptforge/v2/review", { method: "POST",
      body: JSON.stringify({ node: detail.node, token: detail.token, action, ...values }) });
    if (!reply.ok) { status.textContent = "The run is no longer waiting for this review."; return; }
    if (panel === own) closeReview();
  };
  const render = (value) => {
    if (!seed.value) { status.textContent = "Enter a seed."; return; }
    send("render", { text: text.value, seed: value });
  };
  const accent = BUTTON + ";background:#2a5d9a;color:#fff;padding:6px 14px";
  const keep = element("div", "display:flex;gap:6px;flex-wrap:wrap");
  const last = detail.index + 1 === detail.total;
  keep.append(button(last ? "Approve" : "Approve, make the next", "Keep this take and go on", () => send("approve"), accent));
  if (!last) keep.append(button("Approve all remaining", "Keep this take and run the rest without asking", () => send("approve_all")),
    button("Approve and stop here", "Keep this take and finish the video with the parts so far. Queue again to go on.", () => send("stop")));
  const redo = element("div", "display:flex;gap:6px;flex-wrap:wrap;align-items:center");
  redo.append(button("Try another seed", "Same prompt, new seed", () => render(newSeed())),
    button("Render my changes", "Render the prompt and seed as they are written here", () => render(seed.value)));
  if (detail.can_rewrite) redo.append(button("Write a new prompt", "The Writer Model writes this part again", () => send("rewrite")));
  redo.append(element("span", "opacity:.7;margin-left:auto", { textContent: "seed" }), seed);
  panel.append(element("b", "", { textContent: `Part ${detail.index + 1} of ${detail.total}` }),
    ...(detail.index ? [element("div", "opacity:.7;font-size:12px", { textContent: "The video starts with the end of the previous part, so you can judge the join." })] : []),
    video, status, keep, text, redo);
  document.body.append(panel);
}

app.registerExtension({
  name: "PromptForge.H3Long",
  async setup() {
    api.addEventListener("promptforge.v2.review", (event) => { showReview(event.detail); chime(); });
    for (const name of ["execution_success", "execution_error", "execution_interrupted"]) api.addEventListener(name, closeReview);
    // a reloaded page picks up the part that is still waiting
    const reply = await api.fetchApi("/promptforge/v2/review");
    if (reply.ok) { const [waiting] = await reply.json(); if (waiting) showReview(waiting); }
  },
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== PARTS && nodeData.name !== SEQUENCE) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = created?.apply(this, arguments);
      if (nodeData.name === PARTS) {
        this.addDOMWidget("part_cards", "promptforge_v2", partCards(this), { serialize: false, getMinHeight: () => 320 });
        this.setSize([Math.max(this.size[0], 660), Math.max(this.size[1], 660)]);
      } else {
        const name = widget(this, "run_name");
        const fresh = this.addWidget("button", "New run name", null, () => {
          const now = new Date(), two = (value) => String(value).padStart(2, "0");
          name.value = `video ${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())} ${two(now.getHours())}${two(now.getMinutes())}${two(now.getSeconds())}`;
          name.callback?.(name.value);
          this.setDirtyCanvas(true, true);
        }, { serialize: false });
        fresh.serialize = false;
      }
      return result;
    };
    if (nodeData.name !== PARTS) return;
    const configure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = configure?.apply(this, arguments);
      this.promptforgeLoadParts?.();
      return result;
    };
  },
});
