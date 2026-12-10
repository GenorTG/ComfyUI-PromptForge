import { app } from "../../scripts/app.js";

// Only the Save node is the workflow's formal result. Compare and Inspect still
// draw their previews on the node itself; their run-result entries are dropped
// so the results panel shows one thing, even in preview-only mode.
const FORMAL = new Set([
  "PROMPTFORGE_V2_IMAGE_SAVE",
  "PROMPTFORGE_V2_H3_PREVIEW_SAVE",
]);

function filterResults() {
  const nodes = app._nodeOutputs || app.nodeOutputsData;
  if (!nodes) return;
  for (const id of Object.keys(nodes)) {
    const node = app.graph?.getNodeById(+id);
    if (!node) continue;
    if (!FORMAL.has(node.type) && node.type.startsWith("PROMPTFORGE")) {
      delete nodes[id];
    }
  }
}

app.registerExtension({
  name: "PromptForge.FinalResult",
  async setup() {
    const { api } = await import("../../scripts/api.js");
    api.addEventListener("executed", () => {
      requestAnimationFrame(() => requestAnimationFrame(filterResults));
    });
    api.addEventListener("execution_success", () => requestAnimationFrame(filterResults));
  },
});
