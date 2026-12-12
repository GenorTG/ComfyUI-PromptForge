// The Image References node: the same reference cards as the Reference Manager, pictures only.
import { app } from "../../scripts/app.js";
import { referenceBoard } from "./samuraiforge_refs.js";

const NODE = "SAMURAI_V2_IMAGE_REFERENCES";

app.registerExtension({
  name: "Samurai Forge.V2.ImageReferences",
  beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== NODE) return;
    const created = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = created?.apply(this, arguments);
      this.size = [980, 900];
      const board = referenceBoard(this, { kinds: ["image"] });
      this.addDOMWidget("image_reference_lanes", "samuraiforge_refs", board.root, { serialize: false, hideOnZoom: false, getMinHeight: () => 620 });
      this.samuraiforgeRefsRedraw = board.redraw;
      return result;
    };
    const configure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = configure?.apply(this, arguments);
      requestAnimationFrame(() => this.samuraiforgeRefsRedraw?.());
      return result;
    };
  },
});
