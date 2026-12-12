import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import { parseLoras, serializeLoras } from "./samuraiforge_v2_presets.js";

const NODE = "SAMURAI_V2_LORA_STACK";
const PIPE = "SAMURAI_V2_PIPE";
const MAX_ROWS = 200;

const FAMILIES = { krea2: "Krea 2", moss_image: "MOSS Image", anima: "Anima", minimax_image: "MiniMax H3 Image", minimax_h3: "MiniMax H3" };

const CSS = `
.pflora-panel{display:flex;flex-direction:column;gap:5px;color:var(--input-text,#e7eef5);font:12px system-ui,sans-serif}
.pflora-bar{display:flex;gap:5px;align-items:center;flex-wrap:wrap}
.pflora-stack{height:100%;min-height:0}
.pflora-stack>*{flex:0 0 auto}
.pflora-chip{align-self:flex-start;padding:4px 9px;border-radius:5px;background:#22303c;border:1px solid #35506a;color:#cfe6fa;font-weight:600}
.pflora-btn{cursor:pointer;padding:3px 8px;border-radius:4px;border:1px solid #46545f;background:#28323a;color:#e7eef5}
.pflora-btn:hover{background:#33414c}
.pflora-btn:disabled{opacity:.45;cursor:default}
.pflora-list{flex:1 1 auto;min-height:40px;max-height:360px;overflow-y:auto;overflow-x:hidden;border:1px solid #33414c;border-radius:5px;background:#13191e}
.pflora-stack>.pflora-list{flex:1 1 0;max-height:none}
.pflora-searchbox{flex:0 0 auto;width:100%;box-sizing:border-box;background:#0b1014;color:#e7eef5;border:1px solid #46545f;border-radius:4px;padding:3px 6px}
.pflora-scope[aria-pressed="true"]{border-color:#4a86b8;background:#2e5f86;color:#fff}
.pflora-row{display:flex;flex-wrap:wrap;gap:5px;align-items:center;padding:4px 5px;border-bottom:1px solid #26323b;background:#1b232a}
.pflora-row.pflora-off .pflora-name{opacity:.5}
.pflora-row.pflora-dragging{opacity:.55}
.pflora-row.pflora-drop-before{box-shadow:inset 0 2px 0 #58a6ff}
.pflora-row.pflora-drop-after{box-shadow:inset 0 -2px 0 #58a6ff}
.pflora-handle{cursor:grab;color:#7d8b98;padding:0 2px;user-select:none}
.pflora-name{flex:1 1 150px;min-width:110px;overflow-wrap:anywhere;cursor:pointer}
.pflora-passes{flex:0 0 auto;cursor:pointer;padding:0 5px;border-radius:3px;border:1px solid #3b4a56;background:#0f1419;color:#9fb4c4;font-size:11px}
.pflora-passes[aria-expanded="true"]{border-color:#4a86b8;background:#2e5f86;color:#fff}
.pflora-second{flex:1 0 100%;display:flex;gap:5px;align-items:center;padding-left:38px;font-size:11px;opacity:.9}
.pflora-num{width:62px;flex:0 0 auto;background:#0f1419;color:#e7eef5;border:1px solid #3b4a56;border-radius:3px;padding:2px 4px;box-sizing:border-box}
.pflora-range-num{width:52px}
.pflora-range{width:80px;text-align:center;cursor:default;opacity:.9}
.pflora-dice{flex:0 0 auto;display:flex;align-items:center;gap:2px;cursor:pointer;opacity:.45;user-select:none}
.pflora-dice input{margin:0}
.pflora-dice-on{opacity:1}
.pflora-part{flex:0 0 auto;background:#0f1419;color:#e7eef5;border:1px solid #3b4a56;border-radius:3px}
.pflora-info-btn{flex:0 0 auto;cursor:pointer;width:19px;height:19px;border-radius:50%;border:1px solid #4b5c69;background:#22303c;color:#bfe0f7;font-style:italic;font-weight:700;line-height:1}
.pflora-remove{flex:0 0 auto;cursor:pointer;border:0;background:none;color:#e88;font-size:13px}
.pflora-status{font-size:11px;opacity:.75;min-height:14px}
.pflora-empty{padding:14px;opacity:.7;text-align:center}
.pflora-pop{position:fixed;z-index:10002;display:flex;flex-direction:column;gap:6px;padding:10px;box-sizing:border-box;background:#11171c;border:1px solid #4a5b69;border-radius:8px;box-shadow:0 12px 34px #000b;color:#e7eef5;font:12px system-ui,sans-serif}
.pflora-pop .pflora-search{flex:0 0 auto;background:#0b1014;color:#e7eef5;border:1px solid #46545f;border-radius:4px;padding:5px 7px}
.pflora-pop .pflora-list{background:#0c1115}
.pflora-pop-row{display:flex;gap:6px;align-items:center;padding:4px 5px;border-bottom:1px solid #212c34;background:#141b21;cursor:pointer}
.pflora-pop-row:hover{background:#1d2833}
.pflora-pop-row .pflora-name{font-weight:600}
.pflora-tag{font-size:10px;padding:1px 5px;border-radius:8px;background:#2c3a45;color:#b9d3e4;white-space:nowrap}
.pflora-overlay{position:fixed;inset:0;z-index:10003;display:flex;align-items:center;justify-content:center;padding:12px;box-sizing:border-box;background:#000b}
.pflora-info{width:880px;max-width:100%;max-height:min(760px,100%);display:flex;flex-direction:column;overflow:hidden;background:#141a20;border:1px solid #4a5b69;border-radius:10px;box-shadow:0 18px 50px #000b;color:#e7eef5;font:13px/1.45 system-ui,sans-serif}
.pflora-info a{color:#8cc9fa}
.pflora-info-head{display:flex;gap:12px;align-items:flex-start;padding:14px 16px;border-bottom:1px solid #2b3742;background:#18212a}
.pflora-info-heading{flex:1;min-width:0;display:flex;flex-direction:column;gap:6px}
.pflora-info-title{font-size:17px;font-weight:700;line-height:1.3;overflow-wrap:anywhere}
.pflora-badges{display:flex;flex-wrap:wrap;gap:5px}
.pflora-badge{padding:1px 9px;border-radius:9px;background:#2c3a45;color:#cfe0ec;font-size:11px;font-weight:600}
.pflora-badge-base{background:#2e5f86;color:#fff}
.pflora-link{flex:0 0 auto;padding:5px 12px;border-radius:5px;background:#2e5f86;border:1px solid #4a86b8;text-decoration:none;font-weight:600;white-space:nowrap}
.pflora-info .pflora-link{color:#fff}
.pflora-link:hover{background:#3a729f}
.pflora-close{flex:0 0 auto;cursor:pointer;width:30px;height:30px;border-radius:5px;border:1px solid #46545f;background:#28323a;color:#e7eef5;font-size:17px;line-height:1}
.pflora-info-body{flex:1;min-height:0;overflow-y:auto;overscroll-behavior:contain;display:flex;flex-wrap:wrap;gap:16px;align-items:flex-start;padding:16px}
.pflora-side{flex:1 1 260px;max-width:320px;min-width:0;display:flex;flex-direction:column;gap:12px}
.pflora-main{flex:999 1 340px;min-width:0;display:flex;flex-direction:column;gap:14px}
.pflora-preview{width:100%;max-height:380px;object-fit:contain;background:#0c1115;border:1px solid #2b3742;border-radius:7px}
.pflora-noshot{display:flex;align-items:center;justify-content:center;height:150px;border:1px dashed #33414c;border-radius:7px;opacity:.55}
.pflora-facts{display:grid;grid-template-columns:auto 1fr;gap:4px 10px;margin:0;font-size:12px}
.pflora-facts dt{opacity:.6}
.pflora-facts dd{margin:0;overflow-wrap:anywhere}
.pflora-hash{cursor:pointer;font-family:ui-monospace,monospace;font-size:11px}
.pflora-section{display:flex;flex-direction:column;gap:6px}
.pflora-section h4{margin:0;font-size:11px;font-weight:600;letter-spacing:.05em;text-transform:uppercase;opacity:.6}
.pflora-words{display:flex;flex-wrap:wrap;gap:5px}
.pflora-word{padding:2px 9px;border-radius:5px;border:1px solid transparent;background:#26343f;color:#e7eef5;font:inherit;font-size:12px;text-align:left;overflow-wrap:anywhere}
button.pflora-word{cursor:pointer}
.pflora-word[aria-pressed="true"]{border-color:#58a6ff;background:#2f5d80}
.pflora-text{white-space:pre-wrap;overflow-wrap:anywhere;max-height:220px;overflow-y:auto;padding:8px 10px;background:#0e1318;border:1px solid #26323b;border-radius:6px}
.pflora-hint{opacity:.65;font-style:italic}
`;

function el(tag, props = {}, style = {}) {
  const element = Object.assign(document.createElement(tag), props);
  Object.assign(element.style, style);
  return element;
}
function button(label, action, title) {
  const control = el("button", { type: "button", textContent: label, title: title || label }, {});
  control.className = "pflora-btn";
  control.addEventListener("click", action);
  return control;
}
function style() {
  if (document.getElementById("pflora-css")) return;
  document.head.append(el("style", { id: "pflora-css", textContent: CSS }));
}
const widget = (node, name) => node.widgets?.find((entry) => entry.name === name);
const numeric = (value, fallback) => value == null || value === "" || !Number.isFinite(Number(value)) ? fallback : Number(value);

const STRENGTH = [-10, 10];
const bounded = (value) => Math.max(STRENGTH[0], Math.min(STRENGTH[1], value));

// the list scrolls on the wheel too: for a moment after the wheel changed a number it must not, or a fast spin carries on into the list
let lastNumberWheel = 0;

function numberInput(value, onChange, placeholder, clamp, title) {
  const input = el("input", { type: "number", step: 0.05, value: value ?? "", placeholder: placeholder || "", title: title || placeholder || "" }, {});
  input.className = "pflora-num";
  const commit = (raw) => {
    let next = raw === "" || raw == null ? null : Number(raw);
    if (next !== null && !Number.isFinite(next)) next = null;
    if (next !== null && clamp) next = Math.max(clamp[0], Math.min(clamp[1], next));
    if (next !== null) input.value = next;
    onChange(next);
  };
  input.addEventListener("change", () => commit(input.value));
  input.addEventListener("wheel", (event) => {
    event.preventDefault();
    event.stopPropagation();
    lastNumberWheel = performance.now();
    commit(Math.round(((Number(input.value) || 0) + (event.deltaY < 0 ? 0.05 : -0.05)) * 100) / 100);
  }, { passive: false });
  return input;
}

function normalize(row) {
  return {
    ...row,
    enabled: row.enabled ?? row.on ?? true,
    model_strength: row.model_strength ?? row.model ?? 1,
    clip_strength: row.clip_strength ?? row.clip ?? null,
    random: row.random === true,
    min: numeric(row.min, 0.6),
    max: numeric(row.max, 1),
    part: row.part || "all",
    layers: row.layers === "mlp" ? "mlp" : "all",
    rank: Math.max(0, Math.round(numeric(row.rank, 0))),
    ...(row.refine ? { refine: { enabled: row.refine.enabled !== false, model_strength: numeric(row.refine.model_strength, null) } } : {}),
  };
}
function canonical(row) {
  const { on, model, clip, random, min, max, ...rest } = row;
  const strength = (value, fallback) => bounded(Number.isFinite(Number(value)) ? Number(value) : fallback);
  const edge = (value, fallback) => bounded(numeric(value, fallback));
  const low = edge(min, 0.6);
  const high = edge(max, 1);
  return {
    ...rest,
    name: row.name,
    enabled: row.enabled !== false,
    model_strength: strength(row.model_strength, 1),
    clip_strength: row.clip_strength == null || row.clip_strength === "" ? null : strength(row.clip_strength, 1),
    random: row.random === true,
    min: Math.min(low, high),
    max: Math.max(low, high),
    part: row.part || "all",
    layers: row.layers === "mlp" ? "mlp" : "all",
    rank: Math.max(0, Math.round(numeric(row.rank, 0))),
  };
}
const blankRow = (name) => ({ name, enabled: true, model_strength: 1, clip_strength: null, random: false, min: 0.6, max: 1, part: "all", layers: "all", rank: 0 });

function readState(node) {
  try {
    const data = JSON.parse(widget(node, "loras")?.value || "{}");
    return (Array.isArray(data) ? data : parseLoras(data)).map(normalize);
  } catch {
    return [];
  }
}

function edit(node, action, refresh = true) {
  const state = widget(node, "loras");
  const rows = readState(node);
  action(rows);
  node.graph?.beforeChange();
  try { state.value = serializeLoras(state.value, rows.map(canonical)); }
  finally { node.graph?.afterChange(); }
  state.callback?.(state.value);
  node.setDirtyCanvas?.(true, true);
  if (refresh) node.samuraiforgeV2Refresh?.();
}

function upstreamFamily(node) {
  const graph = node.graph;
  if (!graph) return null;
  const seen = new Set([node.id]);
  const queue = [node];
  while (queue.length) {
    const current = queue.shift();
    for (const input of current.inputs || []) {
      if (input.type !== PIPE || input.link == null) continue;
      const link = graph.links instanceof Map ? graph.links.get(input.link) : graph.links?.[input.link];
      if (!link || seen.has(link.origin_id)) continue;
      seen.add(link.origin_id);
      const parent = graph.getNodeById(link.origin_id);
      if (!parent) continue;
      const type = parent.comfyClass || parent.type;
      if (type === "Reroute" || type === "Reroute (rgthree)") { queue.push(parent); continue; }
      if (type === "SAMURAI_V2_H3_MODEL") return "minimax_h3";
      if (type === "SAMURAI_V2_IMAGE_MODEL") {
        return parent.widgets?.find((entry) => entry.name === "family")?.value || "";
      }
      const family = parent.widgets?.find((entry) => entry.name === "family")?.value;
      if (family) return family;
      queue.push(parent);
    }
  }
  return null;
}

let activePicker = null;
let activeInfo = null;

function closePicker() { activePicker?.remove(); activePicker = null; }
function closeInfo() { activeInfo?.remove(); activeInfo = null; }

/* ---------------------------------------------------------------- info window */

function section(title, ...content) {
  const box = el("div", { className: "pflora-section" });
  box.append(el("h4", { textContent: title }), ...content);
  return box;
}

const textBlock = (value) => el("div", { className: "pflora-text", textContent: value });

async function copy(value, control) {
  const label = control.textContent;
  await navigator.clipboard.writeText(value);
  control.textContent = "Copied";
  setTimeout(() => { control.textContent = label; }, 1200);
}

function addToPrompt(target, words) {
  const prompt = widget(target, "text");
  const before = String(prompt.value || "").replace(/[\s,]+$/, "");
  target.graph?.beforeChange();
  try { prompt.value = before ? `${before}, ${words}` : words; }
  finally { target.graph?.afterChange(); }
  prompt.callback?.(prompt.value);
  target.samuraiforgeV2Prompt();
  target.setDirtyCanvas?.(true, true);
}

// chips pick single words; with none picked the buttons take them all
function wordSection(node, title, words) {
  const chips = el("div", { className: "pflora-words" });
  for (const word of words) {
    const chip = el("button", { type: "button", className: "pflora-word", textContent: word, title: "Click to pick" });
    chip.setAttribute("aria-pressed", "false");
    chip.addEventListener("click", () => chip.setAttribute("aria-pressed", String(chip.getAttribute("aria-pressed") !== "true")));
    chips.append(chip);
  }
  const chosen = () => {
    const picked = [...chips.querySelectorAll('[aria-pressed="true"]')].map((chip) => chip.textContent);
    return (picked.length ? picked : words).join(", ");
  };
  const target = node.graph?._nodes?.find((entry) => entry.samuraiforgeV2Prompt);
  const copyButton = button("Copy", () => copy(chosen(), copyButton), "Copy the picked words, or all of them");
  const insert = button("Add to prompt", () => {
    addToPrompt(target, chosen());
    insert.textContent = "Added";
    setTimeout(() => { insert.textContent = "Add to prompt"; }, 1200);
  }, target ? `Append the picked words, or all of them, to ${target.title}` : "This workflow has no Samurai Forge prompt node");
  insert.disabled = !target;
  const bar = el("div", { className: "pflora-bar" });
  bar.append(copyButton, insert);
  return section(title, chips, bar);
}

// LoRA Manager stores its usage tips as a JSON object in a string
function recommended(tips) {
  if (!tips || tips === "{}") return [];
  let values;
  try { values = typeof tips === "string" ? JSON.parse(tips) : tips; }
  catch { return [tips]; }
  const labels = { strength: "Strength", strength_min: "Min strength", strength_max: "Max strength", strength_range: "Strength range", clip_strength: "CLIP strength", clip_skip: "CLIP skip" };
  return Object.entries(values).map(([key, value]) => `${labels[key] || key}: ${value}`);
}

function infoContent(node, name, entry, info) {
  const side = el("div", { className: "pflora-side" });
  const main = el("div", { className: "pflora-main" });

  if (info.preview) {
    const src = api.apiURL(`/samuraiforge/lora_preview?name=${encodeURIComponent(name)}`);
    side.append(info.preview === "video"
      ? el("video", { className: "pflora-preview", src, autoplay: true, loop: true, muted: true, controls: true })
      : el("img", { className: "pflora-preview", src, alt: "Preview" }));
  } else side.append(el("div", { className: "pflora-noshot", textContent: "No preview file" }));

  const facts = el("dl", { className: "pflora-facts" });
  const fact = (label, value) => {
    if (!value) return;
    const cell = el("dd");
    cell.append(value);
    facts.append(el("dt", { textContent: label }), cell);
  };
  const slash = name.lastIndexOf("/");
  fact("File", name.slice(slash + 1));
  fact("Folder", slash < 0 ? "(root)" : name.slice(0, slash));
  fact("Size", info.size && `${(info.size / 1024 ** 2).toFixed(0)} MB`);
  for (const [label, value] of info.training || []) fact(label, value);
  if (info.sha256) {
    const hash = el("span", { className: "pflora-hash", textContent: `${info.sha256.slice(0, 12)}…`, title: "Copy the full sha256" });
    hash.addEventListener("click", () => copy(info.sha256, hash));
    fact("sha256", hash);
  }
  side.append(facts);

  if (!info.sha256 && !info.url) main.append(el("div", { className: "pflora-hint", textContent: "No metadata file beside this LoRA: only what the file says about itself is shown." }));
  if (info.words?.length) main.append(wordSection(node, "Trigger words", info.words));
  const tips = recommended(info.tips);
  if (tips.length) main.append(section("Recommended settings", textBlock(tips.join("\n"))));
  if (info.notes) main.append(section("Notes", textBlock(info.notes)));
  if (info.description) main.append(section("Description", textBlock(info.description)));
  if (info.version_notes && info.version_notes !== info.description) main.append(section("Version notes", textBlock(info.version_notes)));
  if (info.tags?.length) {
    const tags = el("div", { className: "pflora-words" });
    tags.append(...info.tags.map((tag) => el("span", { className: "pflora-word", textContent: tag })));
    main.append(section("Tags", tags));
  }
  if (info.training_tags?.length) main.append(wordSection(node, "Common training tags", info.training_tags));
  if (!main.children.length) main.append(el("div", { className: "pflora-hint", textContent: "No description, trigger words or tags stored for this file." }));
  return [side, main];
}

async function openInfo(node, name, entry) {
  closeInfo();
  closePicker();
  const backdrop = el("div", { className: "pflora-overlay" });
  const card = el("div", { className: "pflora-info", role: "dialog", ariaLabel: "LoRA information" });
  const head = el("div", { className: "pflora-info-head" });
  const heading = el("div", { className: "pflora-info-heading" });
  const title = el("div", { className: "pflora-info-title", textContent: name });
  const badges = el("div", { className: "pflora-badges" });
  heading.append(title, badges);
  const close = el("button", { type: "button", className: "pflora-close", textContent: "×", title: "Close (Esc)" });
  close.addEventListener("click", closeInfo);
  head.append(heading, close);
  const body = el("div", { className: "pflora-info-body" });
  body.append(el("div", { className: "pflora-hint", textContent: "Loading…" }));
  card.append(head, body);
  backdrop.append(card);
  document.body.append(backdrop);
  activeInfo = backdrop;
  backdrop.addEventListener("pointerdown", (event) => event.stopPropagation());
  backdrop.addEventListener("click", (event) => { if (event.target === backdrop) closeInfo(); });
  const escape = (event) => {
    if (!backdrop.isConnected) return document.removeEventListener("keydown", escape, true);
    if (event.key !== "Escape") return;
    event.stopPropagation();
    closeInfo();
  };
  document.addEventListener("keydown", escape, true);

  let info;
  try {
    const response = await api.fetchApi(`/samuraiforge/lora_info?name=${encodeURIComponent(name)}`);
    if (!response.ok) throw new Error(response.status === 404 ? "This file is not in the loras folders." : `LoRA information unavailable (${response.status})`);
    info = await response.json();
  } catch (error) {
    body.replaceChildren(el("div", { className: "pflora-hint", textContent: error.message }));
    return;
  }
  title.textContent = info.title;
  const base = info.base_model || FAMILIES[entry?.family] || entry?.family;
  for (const [value, kind] of [[base, " pflora-badge-base"], [info.type, ""], [info.version, ""], [info.creator && `by ${info.creator}`, ""]]) {
    if (value) badges.append(el("span", { className: `pflora-badge${kind}`, textContent: value }));
  }
  for (const [href, label] of [[info.url, "Open on Civitai ↗"], [info.source_url, "Source page ↗"]]) {
    if (href) head.insertBefore(el("a", { className: "pflora-link", href, target: "_blank", rel: "noopener", textContent: label }), close);
  }
  body.replaceChildren(...infoContent(node, name, entry, info));
}

/* -------------------------------------------------------------- picker popup */

function openPicker(node, anchor, entriesOf, reload) {
  closePicker();
  closeInfo();
  const popup = el("div", {}, {});
  popup.className = "pflora-pop";
  const search = el("input", { type: "search", placeholder: "Search LoRAs…", value: "" }, {});
  search.className = "pflora-search";
  const list = el("div", {}, {});
  list.className = "pflora-list";
  const bar = el("div", {}, {});
  bar.className = "pflora-bar";
  const count = el("span", {}, { flex: "1", opacity: ".7" });
  let scope = upstreamFamily(node) ? "family" : "all";
  const scopeButton = (label, value, title) => {
    const control = button(label, () => { scope = value; render(); }, title);
    control.className = "pflora-btn pflora-scope";
    return control;
  };
  const allView = scopeButton("View all", "all", "Show every LoRA on disk");
  const familyView = scopeButton("View this family", "family", "Show only LoRAs for the connected model family");
  bar.append(allView, familyView, count, button("Rescan", () => reload(true)));
  popup.append(search, bar, list);
  document.body.append(popup);
  activePicker = popup;

  const place = () => {
    const rect = anchor.getBoundingClientRect();
    const width = Math.min(430, innerWidth - 16);
    const height = Math.min(440, innerHeight - 24);
    popup.style.width = `${width}px`;
    popup.style.height = `${height}px`;
    popup.style.left = `${Math.min(Math.max(8, rect.left), innerWidth - width - 8)}px`;
    const below = rect.bottom + 6;
    popup.style.top = `${below + height > innerHeight - 8 ? Math.max(8, rect.top - height - 6) : below}px`;
  };
  place();
  addEventListener("resize", place);

  const cleanup = () => {
    removeEventListener("resize", place);
    document.removeEventListener("pointerdown", outside, true);
    document.removeEventListener("keydown", escape, true);
  };
  const outside = (event) => {
    if (!popup.isConnected) return cleanup();
    if (popup.contains(event.target) || anchor.contains(event.target)) return;
    cleanup();
    closePicker();
  };
  const escape = (event) => {
    if (event.key !== "Escape" || !popup.isConnected) return;
    cleanup();
    closePicker();
  };
  setTimeout(() => popup.isConnected && document.addEventListener("pointerdown", outside, true), 0);
  document.addEventListener("keydown", escape, true);
  search.focus();

  const render = () => {
    const query = search.value.toLowerCase().split(/\s+/).filter(Boolean);
    const rows = readState(node);
    const known = new Set(rows.map((row) => row.name));
    const family = upstreamFamily(node);
    if (!family) scope = "all";
    for (const [control, value] of [[allView, "all"], [familyView, "family"]]) {
      control.setAttribute("aria-pressed", String(scope === value));
      control.disabled = value === "family" && !family;
    }
    const entries = entriesOf();
    const matches = entries.filter((entry) => {
      if (scope === "family" && entry.family !== family) return false;
      const haystack = `${entry.name} ${(entry.words || []).join(" ")}`.toLowerCase();
      return query.every((word) => haystack.includes(word));
    }).sort((a, b) => Number(b.family === family) - Number(a.family === family));
    list.replaceChildren();
    if (!matches.length) {
      const empty = el("div", { textContent: "No LoRA matches." });
      empty.className = "pflora-empty";
      list.append(empty);
    }
    for (const entry of matches.slice(0, MAX_ROWS)) {
      const row = el("div", {}, {});
      row.className = "pflora-pop-row";
      const tick = el("input", { type: "checkbox", checked: known.has(entry.name) }, {});
      const name = el("span", { textContent: entry.name, title: entry.words?.length ? `Trigger: ${entry.words.join(", ")}` : entry.name }, {});
      name.className = "pflora-name";
      row.append(tick, name);
      if (entry.family) {
        const tag = el("span", { textContent: FAMILIES[entry.family] || entry.family }, {});
        tag.className = "pflora-tag";
        row.append(tag);
      }
      row.addEventListener("click", (event) => {
        if (event.target.closest("input")) return;
        const present = readState(node).some((item) => item.name === entry.name);
        edit(node, (items) => {
          if (present) items.splice(items.findIndex((item) => item.name === entry.name), 1);
          else items.push(blankRow(entry.name));
        });
        render();
      });
      tick.addEventListener("change", () => {
        edit(node, (items) => {
          const at = items.findIndex((item) => item.name === entry.name);
          if (tick.checked && at < 0) items.push(blankRow(entry.name));
          if (!tick.checked && at >= 0) items.splice(at, 1);
        });
        render();
      });
      list.append(row);
    }
    count.textContent = `${matches.length} show · ${known.size} in stack${scope === "family" && family ? ` · ${FAMILIES[family] || family} only` : ""}`;
  };
  search.addEventListener("input", render);
  popup.addEventListener("pflora-refresh", render);
  render();
}

/* ------------------------------------------------------------------ node UI */

function buildUI(node) {
  if (node.samuraiforgeLoraBound) return;
  node.samuraiforgeLoraBound = true;
  style();
  const state = widget(node, "loras");
  if (!state) return;
  const seed = widget(node, "seed");
  if (seed) seed.tooltip = "Seeds the random strengths and the random group picks.";
  state.hidden = true;
  state.computeSize = () => [0, -4];
  if (state.inputEl) state.inputEl.style.display = "none";

  const frame = el("div", {}, {});
  frame.style.cssText = "position:relative;width:100%;height:calc(100% - 12px);min-width:0;overflow:hidden;contain:layout paint";
  const panel = el("div", {}, { padding: "4px", boxSizing: "border-box" });
  panel.className = "pflora-panel pflora-stack";
  frame.append(panel);
  frame.addEventListener("pointerdown", (event) => event.stopPropagation());
  frame.addEventListener("wheel", (event) => event.stopPropagation());

  const family = el("div", { textContent: "Family: …" }, {});
  family.className = "pflora-chip";
  const bar = el("div", {}, {});
  bar.className = "pflora-bar";
  const mode = widget(node, "layer_controls");
  if (mode) {
    mode.hidden = true;
    mode.computeSize = () => [0, -4];
    if (mode.inputEl) mode.inputEl.style.display = "none";
  }
  const modeSelect = el("select", { ariaLabel: "LoRA target layer controls" }, {});
  modeSelect.className = "pflora-part";
  for (const [value, label] of [["auto", "Auto from model"], ["standard", "Standard model"], ["minimax audiovisual", "MiniMax video + audio"]]) {
    modeSelect.append(new Option(label, value));
  }
  modeSelect.value = mode?.value || "auto";
  const resolvedMode = () => {
    const manual = mode?.value || "auto";
    if (manual !== "auto") return manual;
    return upstreamFamily(node) === "minimax_h3" ? "minimax audiovisual" : "standard";
  };
  modeSelect.addEventListener("change", () => {
    if (!mode) return;
    mode.value = modeSelect.value;
    mode.callback?.(mode.value);
    render();
  });
  // the clip strength is the odd one out: hidden until asked for, or until a row already has its own
  const showClip = () => node.properties?.pfShowClip ?? readState(node).some((item) => item.clip_strength != null);
  const clipToggle = button("CLIP", () => {
    node.properties = { ...node.properties, pfShowClip: !showClip() };
    render();
  }, "Show a separate strength for the text encoder (CLIP). Off: it follows the strength.");
  const add = button("Add LoRA…", () => openPicker(node, add, () => entries, reload), "Open the LoRA picker");
  const refresh = button("Refresh", () => reload(true), "Rescan the loras folders");
  const byName = (a, b) => String(a.name || "").localeCompare(String(b.name || ""), undefined, { sensitivity: "base" });
  const sort = button("Sort A–Z", () => {
    edit(node, (rows) => rows.sort(byName));
    status.textContent = "LoRAs sorted by name.";
  }, "Sort the stack alphabetically by LoRA name");
  // enabled LoRAs first (alphabetical inside each group), then the rest alphabetical
  const sortEnabled = button("Enabled first", () => {
    edit(node, (rows) => rows.sort((a, b) => Number(b.enabled !== false) - Number(a.enabled !== false) || byName(a, b)));
    status.textContent = "Enabled LoRAs first, each group alphabetical.";
  }, "Move the enabled LoRAs to the top, alphabetical, then the disabled ones alphabetical");
  const silence = () => {
    const silenced = node.properties?.pfSilenced === true;
    if (silenced) {
      const saved = node.properties.pfSilencedState || [];
      edit(node, (rows) => rows.forEach((row, i) => { if (i in saved) row.enabled = saved[i]; }));
      node.properties = { ...node.properties, pfSilenced: false };
      delete node.properties.pfSilencedState;
      status.textContent = "LoRAs restored.";
    } else {
      const rows = readState(node);
      node.properties = { ...node.properties, pfSilenced: true, pfSilencedState: rows.map((row) => row.enabled !== false) };
      edit(node, (all) => all.forEach((row) => { row.enabled = false; }));
      status.textContent = "All LoRAs silenced — none will be applied. Click again to restore.";
    }
    silence.textContent = node.properties?.pfSilenced ? "Unsilence" : "Silence all";
  };
  const silenceBtn = button(node.properties?.pfSilenced ? "Unsilence" : "Silence all", silence,
    "Temporarily disable every LoRA without losing which ones were enabled; click again to restore");
  bar.append(modeSelect, add, refresh, clipToggle, sort, sortEnabled, silenceBtn);
  const search = el("input", { type: "search", placeholder: "Search the stack…" }, {});
  search.className = "pflora-searchbox";
  let query = "";
  search.addEventListener("input", () => { query = search.value; render(); });
  const list = el("div", {}, {});
  list.className = "pflora-list";
  list.addEventListener("wheel", (event) => { if (performance.now() - lastNumberWheel < 500) event.preventDefault(); }, { passive: false, capture: true });
  const status = el("div", {}, {});
  status.className = "pflora-status";
  panel.append(family, bar, search, list, status);
  const MAX_HEIGHT = 640;
  const MIN_HEIGHT = 320;
  const WIDTH = 470;
  let panelHeight = 300;
  let targetHeight = MIN_HEIGHT;

  // own grip: the canvas corner sits under a DOM widget, so drag from here instead
  const grip = el("div");
  grip.title = "Drag to resize";
  grip.style.cssText = "position:absolute;right:1px;bottom:1px;width:16px;height:16px;cursor:nwse-resize;z-index:3;"
    + "background:linear-gradient(135deg,transparent 46%,var(--border-color,#888) 46%,var(--border-color,#888) 54%,transparent 54%,transparent 64%,var(--border-color,#888) 64%,var(--border-color,#888) 72%,transparent 72%)";
  frame.append(grip);
  let drag = null;
  grip.addEventListener("pointerdown", (event) => {
    event.stopPropagation();
    event.preventDefault();
    drag = { x: event.clientX, y: event.clientY, w: node.size[0], h: node.size[1] };
    try { grip.setPointerCapture(event.pointerId); } catch { /* synthetic events */ }
  });
  grip.addEventListener("pointermove", (event) => {
    if (!drag) return;
    event.stopPropagation();
    node.setSize([Math.max(320, drag.w + event.clientX - drag.x), Math.max(220, drag.h + event.clientY - drag.y)]);
  });
  // the grip swallows the mouse events ComfyUI watches, so it records the new size itself or a page reload loses it
  const release = () => { if (drag) app.extensionManager?.workflow?.activeWorkflow?.changeTracker?.captureCanvasState?.(); drag = null; };
  grip.addEventListener("pointerup", release);
  grip.addEventListener("pointercancel", release);
  const frameWidget = node.addDOMWidget("lora_stack_editor", "samuraiforge_v2", frame, {
    serialize: false, getMinHeight: () => 200 });
  let sizedOnce = false;
  const fit = (grow = false) => {
    const now = node.size?.[1] || 0;
    if (sizedOnce && !grow && now >= MIN_HEIGHT) { panelHeight = Math.max(120, now - 200); return; }
    // the controls plus every row of the list, which is the only part that scrolls
    const measured = panel.scrollHeight - list.offsetHeight + Math.min(list.scrollHeight, 360);
    const natural = Number.isFinite(measured) && measured > 0 ? measured + 8 : 300;
    panelHeight = Math.max(120, Math.min(natural, MAX_HEIGHT - 160));
    const full = node.computeSize?.()[1] || panelHeight + 240;
    const overflow = Math.max(0, full - MAX_HEIGHT);
    if (overflow) panelHeight = Math.max(100, panelHeight - overflow);
    targetHeight = Math.max(MIN_HEIGHT, full - overflow);
    const current = node.size?.[1] || 0;
    if (current > targetHeight) targetHeight = current;
    panelHeight = Math.max(120, targetHeight - 200);
    sizedOnce = true;
    const width = Math.max(node.size?.[0] || 0, WIDTH);
    if (node.size && Math.abs(node.size[0] - width) < 1 && Math.abs(node.size[1] - targetHeight) < 1) return;
    node.setSize?.([width, targetHeight]);
  };

  let entries = [];

  const refreshFamily = () => {
    const found = upstreamFamily(node);
    const manual = mode?.value !== "auto" ? mode?.value : "";
    if (found === null) family.textContent = "Family: no model upstream";
    else if (found === "") family.textContent = "Family: model without family";
    else family.textContent = `Family: ${FAMILIES[found] || found}${manual ? ` · ${manual}` : ""}`;
  };

  let dragFrom = -1;
  let dragTo = -1;
  const clearDrop = () => {
    for (const row of list.children) row.classList.remove("pflora-drop-before", "pflora-drop-after", "pflora-dragging");
  };

  function row(item, index) {
    const line = el("div", {}, {});
    line.className = item.enabled === false && !item.refine?.enabled ? "pflora-row pflora-off" : "pflora-row";
    const handle = el("span", { textContent: "⠿", title: "Drag to reorder", draggable: true }, {});
    handle.className = "pflora-handle";
    handle.addEventListener("dragstart", (event) => {
      dragFrom = index;
      line.classList.add("pflora-dragging");
      event.dataTransfer.effectAllowed = "move";
      event.dataTransfer.setData("text/plain", String(index));
    });
    handle.addEventListener("dragend", () => { dragFrom = -1; clearDrop(); });
    line.addEventListener("dragover", (event) => {
      if (dragFrom < 0 || dragFrom === index) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = "move";
      const box = line.getBoundingClientRect();
      const after = event.clientY > box.top + box.height / 2;
      dragTo = index + (after ? 1 : 0);
      if (dragFrom < dragTo) dragTo -= 1;
      clearDrop();
      line.classList.add(after ? "pflora-drop-after" : "pflora-drop-before");
    });
    line.addEventListener("drop", (event) => {
      event.preventDefault();
      const from = dragFrom;
      const to = dragTo;
      dragFrom = -1;
      clearDrop();
      if (from < 0 || to < 0 || from === to) return;
      edit(node, (items) => { const [moved] = items.splice(from, 1); items.splice(to, 0, moved); });
    });

    const pass = item.refine ? "First pass: " : "";
    const tick = el("input", { type: "checkbox", checked: item.enabled !== false, title: pass + (item.enabled === false ? "Disabled" : "Enabled") }, {});
    tick.addEventListener("change", () => edit(node, (items) => { items[index].enabled = tick.checked; }));
    const passes = el("button", { type: "button", textContent: item.refine ? "▾2" : "▸2",
      title: item.refine ? "Back to one setting for both passes" : "Give the second pass (Refine) its own switch and strength" }, {});
    passes.className = "pflora-passes";
    passes.setAttribute("aria-expanded", String(Boolean(item.refine)));
    passes.addEventListener("click", () => edit(node, (items) => {
      if (items[index].refine) delete items[index].refine;
      else items[index].refine = { enabled: items[index].enabled !== false, model_strength: null };
    }));
    const dice = el("label", { title: "Random strength between min and max" }, {});
    dice.className = item.random ? "pflora-dice pflora-dice-on" : "pflora-dice";
    dice.setAttribute("aria-pressed", String(item.random));
    dice.addEventListener("click", (event) => {
      event.preventDefault();
      edit(node, (items) => { items[index].random = !items[index].random; });
    });
    dice.append(el("input", { type: "checkbox", checked: item.random }), el("span", { textContent: "🎲" }));
    const name = el("span", { textContent: item.name, title: item.name }, {});
    name.className = "pflora-name";
    name.addEventListener("click", () => edit(node, (items) => { items[index].enabled = items[index].enabled === false; }));
    line.append(handle, tick, passes, dice, name);

    if (item.part && resolvedMode() !== "standard") {
      const part = el("select", { title: "Target layers (audiovisual models)" }, {});
      part.className = "pflora-part";
      for (const value of ["all", "video", "audio"]) part.append(new Option(value, value));
      part.value = item.part;
      part.addEventListener("change", () => edit(node, (items) => { items[index].part = part.value; }));
      line.append(part);
    }

    if (item.random) {
      const values = { min: item.min, max: item.max };
      const range = el("input", { type: "text", readOnly: true, value: `${values.min} – ${values.max}`,
        title: "Strength is drawn from this range for every run; clip follows the model" }, {});
      range.className = "pflora-num pflora-range";
      const sync = () => { range.value = `${values.min} – ${values.max}`; };
      const set = (key) => (value) => {
        values[key] = bounded(value ?? (key === "min" ? 0.6 : 1));
        edit(node, (items) => { items[index][key] = values[key]; }, false);
        sync();
      };
      const low = numberInput(values.min, set("min"), "min", STRENGTH);
      const high = numberInput(values.max, set("max"), "max", STRENGTH);
      low.className = "pflora-num pflora-range-num";
      high.className = "pflora-num pflora-range-num";
      const order = () => {
        if (values.min <= values.max) return;
        [values.min, values.max] = [values.max, values.min];
        low.value = values.min;
        high.value = values.max;
        edit(node, (items) => { items[index].min = values.min; items[index].max = values.max; }, false);
        sync();
      };
      low.addEventListener("blur", order);
      high.addEventListener("blur", order);
      line.append(low, high, range);
    } else {
      line.append(
        // no redraw of the list for a strength: the input under the mouse has to stay the same element while the wheel spins
        numberInput(item.model_strength, (value) => edit(node, (items) => { items[index].model_strength = value ?? 1; }, false), "str", STRENGTH, "Strength of this LoRA"),
      );
      if (showClip()) {
        line.append(numberInput(item.clip_strength, (value) => edit(node, (items) => { items[index].clip_strength = value; }, false), "clip", STRENGTH,
          "Separate strength for the text encoder (CLIP). Empty: it follows the strength."));
      }
    }
    const layers = el("select", { title: "Layers of this LoRA to use. Feed-forward only is the soft patch for a LoRA trained on another base model: it keeps the motion and concept and leaves the attention alone." }, {});
    layers.className = "pflora-part";
    layers.append(new Option("all layers", "all"), new Option("ff only", "mlp"));
    layers.value = item.layers;
    layers.addEventListener("change", () => edit(node, (items) => { items[index].layers = layers.value; }));
    const rank = numberInput(item.rank || "", (value) => edit(node, (items) => { items[index].rank = Math.max(0, Math.round(value ?? 0)); }), "rank", [0, 512]);
    rank.title = "Cut every layer of this LoRA to this many strongest directions. Empty or 0 keeps the LoRA's own rank.";
    line.append(layers, rank);
    const info = el("button", { type: "button", textContent: "i", title: "LoRA information" }, {});
    info.className = "pflora-info-btn";
    info.addEventListener("click", () => openInfo(node, item.name, entries.find((candidate) => candidate.name === item.name)));
    line.append(info);
    const remove = el("button", { type: "button", textContent: "×", title: "Remove from the stack" }, {});
    remove.className = "pflora-remove";
    remove.addEventListener("click", () => edit(node, (items) => { items.splice(index, 1); }));
    line.append(remove);
    if (item.refine) {
      const second = el("div", {}, {});
      second.className = "pflora-second";
      const on = el("input", { type: "checkbox", checked: item.refine.enabled, title: "Use this LoRA in the second pass" }, {});
      on.addEventListener("change", () => edit(node, (items) => { items[index].refine.enabled = on.checked; }));
      const strength = numberInput(item.refine.model_strength, (value) => edit(node, (items) => { items[index].refine.model_strength = value; }, false), "same", STRENGTH,
        "Strength in the second pass. Empty: the same as the first pass.");
      second.append(on, el("span", { textContent: "second pass" }), strength);
      line.append(second);
    }
    return line;
  }

  function render() {
    const scroll = list.scrollTop;
    const all = readState(node);
    const words = query.toLowerCase().split(/\s+/).filter(Boolean);
    const rows = all
      .map((item, index) => [item, index])
      .filter(([item]) => words.every((word) => item.name.toLowerCase().includes(word)));
    list.replaceChildren();
    if (!all.length) {
      const empty = el("div", { textContent: "No LoRAs in the stack. Use Add LoRA… to pick one." });
      empty.className = "pflora-empty";
      list.append(empty);
    } else if (!rows.length) {
      const empty = el("div", { textContent: `No stack entry matches “${query}”.` });
      empty.className = "pflora-empty";
      list.append(empty);
    }
    for (const [item, index] of rows) list.append(row(item, index));
    list.scrollTop = scroll;
    clipToggle.style.outline = showClip() ? "1px solid #6aa8d8" : "";
    clipToggle.setAttribute("aria-pressed", String(showClip()));
    const on = all.filter((item) => item.enabled !== false).length;
    status.textContent = `${on} enabled · ${all.length} in stack${query ? ` · ${rows.length} shown` : ""} · layer: ${resolvedMode()}`;
    refreshFamily();
    fit(!sizedOnce);
  }

  async function reload(rescan = false) {
    try {
      const response = await api.fetchApi(rescan ? "/samuraiforge/v2/loras?refresh=1" : "/samuraiforge/v2/loras");
      if (!response.ok) throw new Error(`LoRA list unavailable (${response.status})`);
      // the edit LoRAs belong to the edit modes, not to the general picker: the mode turns them on
      entries = ((await response.json()).loras || []).filter((entry) => !/identity[ _-]?edit|general[ _-]?edit|moss_image_edit/i.test(entry.name || ""));
      status.textContent = `${entries.length} LoRAs on disk`;
      render();
      if (activePicker && activePicker.isConnected) {
        activePicker.dispatchEvent(new CustomEvent("pflora-refresh"));
      }
    } catch (error) {
      status.textContent = error.message;
    }
  }

  node.samuraiforgeV2Refresh = render;
  node.samuraiforgeFamilyLabel = refreshFamily;

  if (mode) {
    const modeCallback = mode.callback;
    mode.callback = function () {
      const result = modeCallback?.apply(this, arguments);
      modeSelect.value = mode.value;
      render();
      return result;
    };
  }

  const previousConnections = node.onConnectionsChange;
  node.onConnectionsChange = function () {
    const result = previousConnections?.apply(this, arguments);
    render();
    return result;
  };
  const previousRemoved = node.onRemoved;
  node.onRemoved = function () {
    closePicker();
    closeInfo();
    return previousRemoved?.apply(this, arguments);
  };

  let familyTick = 0;
  const previousDraw = node.onDrawForeground;
  node.onDrawForeground = function () {
    const result = previousDraw?.apply(this, arguments);
    const now = performance.now();
    if (now - familyTick > 400) { familyTick = now; refreshFamily(); }
    return result;
  };

  node.resizable = true;
  node.flags = node.flags || {};
  node.flags.resizable = true;
  const previousResize = node.onResize;
  node.onResize = function (size) {
    size[0] = Math.max(size[0], WIDTH);
    size[1] = Math.max(size[1], MIN_HEIGHT);
    return previousResize?.apply(this, arguments);
  };
  render();
  requestAnimationFrame(fit);
  if (globalThis.ResizeObserver) {
    const observer = new ResizeObserver(() => fit());
    observer.observe(panel);
    const stop = node.onRemoved;
    node.onRemoved = function () { observer.disconnect(); return stop?.apply(this, arguments); };
  }
  reload();
  // While samuraiforge_v2.js still carries the old editor, drop its duplicate panel.
  requestAnimationFrame(() => {
    const dupes = (node.widgets || []).filter((entry) => entry !== frameWidget && entry.name?.startsWith("lora_stack_editor"));
    for (const entry of dupes) {
      entry.element?.remove();
      const at = node.widgets.indexOf(entry);
      if (at >= 0) node.widgets.splice(at, 1);
    }
    if (!dupes.length) return;
    frameWidget.name = "lora_stack_editor";
    node.samuraiforgeV2Refresh = render;
    node.setDirtyCanvas?.(true, true);
  });
}

app.registerExtension({
  name: "Samurai Forge.V2LoraStack",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name === "SAMURAI_V2_IMAGE_MODEL") {
      const created = nodeType.prototype.onNodeCreated;
      nodeType.prototype.onNodeCreated = function () {
        const result = created?.apply(this, arguments);
        const node = this;
        const family = this.widgets?.find((entry) => entry.name === "family");
        if (family) {
          const callback = family.callback;
          family.callback = function () {
            const value = callback?.apply(this, arguments);
            node.graph?._nodes?.forEach((entry) => entry.samuraiforgeFamilyLabel?.());
            return value;
          };
        }
        return result;
      };
      return;
    }
    if (nodeData.name !== NODE) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = created?.apply(this, arguments);
      buildUI(this);
      return result;
    };
    const configure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = configure?.apply(this, arguments);
      this.samuraiforgeV2Refresh?.();
      return result;
    };
  },
});
