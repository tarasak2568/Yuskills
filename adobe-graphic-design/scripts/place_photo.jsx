// Coordinates are measured from the top-left, in Illustrator points or Photoshop pixels.
function placePhoto(doc, path, x, y, width) {
    var file = new File(path);
    if (!file.exists || !(width > 0)) throw new Error("Image file or placement width is invalid");
    if (app.name.indexOf("Illustrator") >= 0) {
        var index = doc.artboards.getActiveArtboardIndex();
        var artboard = doc.artboards[index].artboardRect;
        var placed = doc.activeLayer.placedItems.add();
        placed.file = file;
        var percent = width / placed.width * 100;
        placed.resize(percent, percent);
        placed.position = [artboard[0] + x, artboard[1] - y];
        placed.embed();
    } else {
        app.activeDocument = doc;
        var desc = new ActionDescriptor();
        desc.putPath(charIDToTypeID("null"), file);
        executeAction(charIDToTypeID("Plc "), desc, DialogModes.NO);
        var layer = doc.activeLayer;
        var bounds = layer.bounds;
        var scale = 100 * width / (bounds[2].as("px") - bounds[0].as("px"));
        layer.resize(scale, scale, AnchorPosition.TOPLEFT);
        bounds = layer.bounds;
        layer.translate(UnitValue(x - bounds[0].as("px"), "px"), UnitValue(y - bounds[1].as("px"), "px"));
    }
}
