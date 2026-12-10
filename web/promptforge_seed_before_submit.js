import { app } from "../../scripts/app.js";

// ComfyUI's seed control advances the widget after a run, so the random seed
// shown in the workflow is the one used by the *next* run. PromptForge wants the
// opposite: draw the new seed just before the graph is submitted, so the run
// that is about to start uses the seed the user sees.
const CONTROL = "control_after_generate";

// Rename the misleading core label without changing the widget name, so saved
// workflows still deserialize. The behaviour is now "before submit".
function relabel(node) {
  const control = node.widgets?.find((w) => w.name === CONTROL);
  if (!control || control.promptforgeRelabelled) return;
  control.promptforgeRelabelled = true;
  control.label = "seed behavior";
  control.tooltip = "randomize: a new seed is drawn when you click Generate, before the run starts.";
  if (control.element) control.element.title = control.tooltip;
}

function randomizeSeeds() {
  for (const node of app.graph?._nodes || []) {
    if (!node.type?.startsWith("PROMPTFORGE")) continue;
    const control = node.widgets?.find((w) => w.name === CONTROL);
    if (!control || control.value !== "randomize") continue;
    const seed = node.widgets.find((w) => w.name === "seed");
    if (!seed) continue;
    const max = seed.options?.max ?? 0xffffffff;
    const min = seed.options?.min ?? 0;
    seed.value = Math.floor(Math.random() * (max - min + 1)) + min;
    seed.callback?.(seed.value);
  }
}

app.registerExtension({
  name: "PromptForge.SeedBeforeSubmit",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (!nodeData.name.startsWith("PROMPTFORGE")) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = created?.apply(this, arguments);
      relabel(this);
      return result;
    };
  },
  async setup() {
    const original = app.graphToPrompt;
    app.graphToPrompt = async function (...args) {
      randomizeSeeds();
      return original.apply(this, args);
    };
  },
});
