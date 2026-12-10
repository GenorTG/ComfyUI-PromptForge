import { app } from "../../scripts/app.js";

// ComfyUI hides a DOM widget in its low-quality (zoomed out) draw mode when its options ask for it, and the default is
// to hide. Our panels carry the whole UI of a node, so every PromptForge DOM widget stays on screen at every zoom.
// The side panel also draws a selected node's widgets and stores its own width on the shared widget object; the canvas
// then sizes the DOM panel from that value (about half the node), so these widgets always follow the node.
app.registerExtension({
  name: "PromptForge.DomWidgetWidth",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (!nodeData.name.startsWith("PROMPTFORGE")) return;
    const add = nodeType.prototype.addDOMWidget;
    nodeType.prototype.addDOMWidget = function () {
      const options = arguments[3] || (arguments[3] = {});
      if (options.hideOnZoom !== true) options.hideOnZoom = false;
      const widget = add.apply(this, arguments);
      if (widget.options) widget.options.hideOnZoom = false;
      widget.hideOnZoom = false;
      Object.defineProperty(widget, "width", { configurable: true, enumerable: true, get: () => undefined, set: () => {} });
      return widget;
    };
  },
});
