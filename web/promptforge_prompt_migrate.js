// The prompt node lost its `action` and `use_action` widgets. Saved workflows store widget values by position,
// so an old array has to be re-mapped by name or every value after `action` slides into the wrong field.
import { app } from "../../scripts/app.js";

const NODES = ["PROMPTFORGE_V2_IMAGE_PROMPT", "PROMPTFORGE_V2_H3_PROMPT"];
// the order the node used while the action widgets existed
const OLD = ["source", "text", "negative", "action", "subject_1", "subject_2", "subject_3", "camera", "shot", "angle",
             "notes", "soundscape", "music", "generation", "negative_goes_to", "idea_advanced", "style", "prompt_controls"];

function migrate(node, info) {
  const values = info?.widgets_values;
  if (!Array.isArray(values) || values.length !== OLD.length) return;
  const byName = Object.fromEntries(OLD.map((name, index) => [name, values[index]]));
  const widgets = node.widgets || [];
  // any widget whose name is not in the old list is new: take its current default
  info.widgets_values = widgets.map((widget, index) => (widget.name in byName ? byName[widget.name] : values[index]));
  if (info.widgets_values_named) {
    const named = { ...info.widgets_values_named };
    delete named.action;
    delete named.use_action;
    info.widgets_values_named = named;
  }
}

app.registerExtension({
  name: "PromptForge.PromptActionMigration",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (!NODES.includes(nodeData.name)) return;
    const configure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function (info) {
      migrate(this, info);
      return configure?.apply(this, arguments);
    };
  },
});
