import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";

const NODE = "SAMURAI_V2_IMAGE_COMPARE";
const IMAGE = { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "contain" };

const url = ([file]) => api.apiURL(`/view?filename=${encodeURIComponent(file.filename)}&type=${file.type}&subfolder=${encodeURIComponent(file.subfolder)}&rand=${Math.random()}`);

// Before / after viewer: the first pass is the picture by default, and the mouse reveals the refined pass under it.
function addCompare(node) {
  const frame = document.createElement("div");
  Object.assign(frame.style, { position: "relative", width: "100%", height: "100%", overflow: "hidden", borderRadius: "4px", cursor: "col-resize", touchAction: "none" });
  const refined = Object.assign(document.createElement("img"), { draggable: false });
  const first = Object.assign(document.createElement("img"), { draggable: false });
  Object.assign(first.style, IMAGE);
  Object.assign(refined.style, IMAGE, { clipPath: "inset(0 0 0 100%)" });
  const line = document.createElement("div");
  Object.assign(line.style, { position: "absolute", top: "0", bottom: "0", left: "50%", width: "2px", marginLeft: "-1px", background: "#fff", boxShadow: "0 0 3px #000", display: "none", pointerEvents: "none", zIndex: "2" });
  frame.append(first, refined, line);
  frame.addEventListener("pointerdown", (event) => event.stopPropagation());
  let hasFirst = false;
  // percentages, not pixels: the page scales the node with the canvas zoom, which a pixel clip and a pixel line do not follow
  const reveal = (share) => {
    // left of the mouse stays the first pass; the right side cuts over to the refined pass
    refined.style.clipPath = `inset(0 0 0 ${share * 100}%)`;
    line.style.left = `${share * 100}%`;
  };
  frame.addEventListener("pointermove", (event) => {
    if (!hasFirst) return;
    const box = frame.getBoundingClientRect();
    const share = Math.min(Math.max((event.clientX - box.left) / box.width, 0), 1);
    reveal(share);
    // the picture is letterboxed inside the node: the line stays on the picture, and over the bars either side nothing is cut
    const ratio = refined.naturalWidth && refined.naturalHeight ? refined.naturalWidth / refined.naturalHeight : box.width / box.height;
    const shown = Math.min(1, (box.height * ratio) / box.width), edge = (1 - shown) / 2;
    line.style.display = share >= edge && share <= edge + shown ? "" : "none";
  });
  frame.addEventListener("pointerleave", () => {
    if (hasFirst) reveal(1);
    else refined.style.clipPath = "none";
    line.style.display = "none";
  });
  const widget = node.addDOMWidget("compare", "samuraiforge_image_compare", frame, { serialize: false, hideOnZoom: false, getMinHeight: () => 300 });
  Object.defineProperty(widget, "width", { get: () => node.size[0], set: () => {}, configurable: true });
  node.samuraiforgeCompare = (message) => {
    if (message.refined) refined.src = url(message.refined);
    hasFirst = Boolean(message.first_pass);
    first.style.display = hasFirst ? "" : "none";
    refined.style.clipPath = hasFirst ? "inset(0 0 0 100%)" : "none";
    line.style.display = "none";
    if (hasFirst) first.src = url(message.first_pass);
  };
}

app.registerExtension({
  name: "Samurai Forge.ImageCompare",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== NODE) return;
    const onCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      onCreated?.apply(this, arguments);
      addCompare(this);
      this.setSize([560, 560]);
    };
    const onExecuted = nodeType.prototype.onExecuted;
    nodeType.prototype.onExecuted = function (message) {
      onExecuted?.apply(this, arguments);
      // keep the last preview on the node: zooming out re-runs onExecuted with an
      // empty message, which used to blank the comparison until zooming back in
      if (message?.refined || message?.first_pass) this.samuraiforgeLastCompare = message;
      this.samuraiforgeCompare?.(message?.refined || message?.first_pass ? message : (this.samuraiforgeLastCompare || {}));
    };
  },
});
