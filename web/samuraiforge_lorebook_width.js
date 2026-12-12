import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const CAP = 300;
const NODE = "SAMURAI_V2_LOREBOOK";
const widget = (node, name) => node.widgets?.find((entry) => entry.name === name);
const element = (tag, props = {}) => Object.assign(document.createElement(tag), props);

let catalogue = null;
async function books() {
  if (catalogue) return catalogue;
  try { catalogue = await (await api.fetchApi("/samuraiforge/v2/lorebooks")).json(); }
  catch { catalogue = { books: [], skip: [] }; }
  return catalogue;
}

const read = (node, name, fallback) => {
  try { return JSON.parse(widget(node, name)?.value || fallback); } catch { return JSON.parse(fallback); }
};
function write(node, name, value) {
  const store = widget(node, name);
  if (!store) return;
  store.value = JSON.stringify(value);
  node.graph?.beforeChange?.();
  node.graph?.afterChange?.();
  node.setDirtyCanvas?.(true, true);
}

function panel(node) {
  const card = element("div");
  card.style.cssText = "display:flex;flex-direction:column;gap:4px;padding:4px;font:12px system-ui,sans-serif;color:inherit;min-height:0";
  const bar = element("div");
  bar.style.cssText = "display:flex;gap:5px;align-items:center;flex:none";
  const all = element("button", { type: "button", textContent: "All" });
  const picker = element("button", { type: "button", textContent: "Picker" });
  for (const button of [all, picker]) button.style.cssText = "padding:2px 8px;border:1px solid #fff3;border-radius:4px;background:#0004;color:inherit;cursor:pointer";
  const status = element("span");
  status.style.cssText = "opacity:.65;font-size:11px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap";
  bar.append(all, picker, status);
  const list = element("div");
  list.style.cssText = "display:flex;flex-direction:column;gap:1px;overflow:auto;min-height:0;flex:1;border-top:1px solid #fff2;padding-top:4px";
  card.append(bar, list);
  const openBooks = new Set();
  const openGroups = new Set();

  const draw = async () => {
    const data = await books();
    const chosen = new Set(read(node, "books", "[]"));
    const toggles = read(node, "entry_toggles", "{}");
    const bookWidget = widget(node, "book");
    status.textContent = chosen.size ? `${chosen.size} book${chosen.size === 1 ? "" : "s"} on` : `picker: ${bookWidget?.value || "(all books)"}`;
    const rows = [];
    for (const book of data.books) {
      const disabled = new Set(toggles[book.name] || []);
      const head = element("div");
      head.style.cssText = "display:flex;gap:5px;align-items:center;padding:1px 0";
      const box = element("input", { type: "checkbox", checked: chosen.has(book.name) });
      box.addEventListener("change", () => {
        const current = read(node, "books", "[]");
        write(node, "books", box.checked ? [...current, book.name] : current.filter((v) => v !== book.name));
        draw();
      });
      const caret = element("button", { type: "button", textContent: openBooks.has(book.name) ? "▾" : "▸" });
      caret.style.cssText = "width:18px;padding:0;border:0;background:none;color:inherit;cursor:pointer;opacity:.8";
      caret.addEventListener("click", () => { openBooks.has(book.name) ? openBooks.delete(book.name) : openBooks.add(book.name); draw(); });
      const label = element("span", { textContent: book.name });
      label.style.cssText = "flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;cursor:pointer";
      label.addEventListener("click", () => { openBooks.has(book.name) ? openBooks.delete(book.name) : openBooks.add(book.name); draw(); });
      head.append(box, caret, label);
      if (book.skip) head.style.opacity = ".65";
      rows.push(head);
      if (!openBooks.has(book.name)) continue;
      for (const group of book.groups) {
        const gid = `${book.name}\0${group.name}`;
        const grow = element("div");
        grow.style.cssText = "display:flex;gap:5px;align-items:center;padding-left:18px;opacity:.9";
        const gcaret = element("button", { type: "button", textContent: openGroups.has(gid) ? "▾" : "▸" });
        gcaret.style.cssText = "width:16px;padding:0;border:0;background:none;color:inherit;cursor:pointer";
        gcaret.addEventListener("click", () => { openGroups.has(gid) ? openGroups.delete(gid) : openGroups.add(gid); draw(); });
        const glabel = element("span", { textContent: `${group.name} (${group.entries.length})` });
        glabel.style.cssText = "cursor:pointer;font-size:11px;opacity:.85";
        glabel.addEventListener("click", () => { openGroups.has(gid) ? openGroups.delete(gid) : openGroups.add(gid); draw(); });
        grow.append(gcaret, glabel);
        rows.push(grow);
        if (!openGroups.has(gid)) continue;
        for (const entry of group.entries) {
          const row = element("div");
          row.style.cssText = "display:flex;flex-direction:column;padding-left:38px";
          const line = element("div");
          line.style.cssText = "display:flex;gap:5px;align-items:center";
          const ebox = element("input", { type: "checkbox", checked: !disabled.has(entry.index) });
          ebox.addEventListener("change", () => {
            const current = read(node, "entry_toggles", "{}");
            const off = new Set(current[book.name] || []);
            ebox.checked ? off.delete(entry.index) : off.add(entry.index);
            current[book.name] = [...off];
            write(node, "entry_toggles", current);
          });
          const text = element("span", { textContent: entry.comment || `entry ${entry.index}` });
          text.style.cssText = "cursor:pointer;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:11px";
          const content = element("div", { textContent: entry.content });
          content.style.cssText = "display:none;white-space:pre-wrap;font-size:11px;line-height:1.3;opacity:.8;padding:3px 0 5px 12px";
          text.addEventListener("click", () => { content.style.display = content.style.display === "none" ? "block" : "none"; });
          line.append(ebox, text);
          row.append(line, content);
          rows.push(row);
        }
      }
    }
    list.replaceChildren(...rows);
  };
  all.addEventListener("click", async () => {
    const data = await books();
    write(node, "books", data.books.filter((book) => !book.skip).map((book) => book.name));
    draw();
  });
  picker.addEventListener("click", () => { write(node, "books", []); draw(); });
  draw();
  return { card, draw };
}

app.registerExtension({
  name: "Samurai Forge.LorebookWidth",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== NODE) return;
    const measure = nodeType.prototype.computeSize;
    nodeType.prototype.computeSize = function () {
      const size = measure?.apply(this, arguments) || [0, 0];
      return [Math.min(size[0], CAP), size[1]];
    };
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      created?.apply(this, arguments);
      const board = panel(this);
      this.addDOMWidget("lorebook_toggle", "samuraiforge_lorebooks", board.card, { serialize: false, getMinHeight: () => 300 });
      this.samuraiforgeLorebookDraw = board.draw;
    };
    // older files stored the optional inputs second and third; the schema now orders them after the required
    // ones, so a saved array cannot be applied by index alone
    const LEGACY_ORDER = ["book", "books", "entry_toggles", "max_entries", "semantic", "threshold", "position_reference", "enabled", "book_file"];
    const configure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function (info) {
      const result = configure?.apply(this, arguments);
      const values = info?.widgets_values;
      if (Array.isArray(values)) {
        // a numeric max_entries at index 3 and a string at index 1 marks the old order
        const order = typeof values[1] === "string" && typeof values[3] === "number" ? LEGACY_ORDER : this.widgets.map((entry) => entry.name);
        order.forEach((name, index) => {
          const entry = widget(this, name);
          if (entry && values[index] !== undefined) entry.value = values[index];
        });
      }
      requestAnimationFrame(() => this.samuraiforgeLorebookDraw?.());
      return result;
    };
  },
});
