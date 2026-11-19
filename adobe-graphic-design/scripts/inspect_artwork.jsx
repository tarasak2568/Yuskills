// Inspect the objects themselves. Empty layers, groups and clipping masks
// do not make a flattened illustration editable.
function inspectArtwork(doc, vectorOnly) {
    var paths = 0, text = 0, images = 0, other = 0, occupied = [];
    function countLayer(layer) {
        for (var j = 0; j < occupied.length; j++) {
            if (occupied[j] === layer) return;
        }
        occupied.push(layer);
    }
    for (var i = 0; i < doc.pageItems.length; i++) {
        var item = doc.pageItems[i];
        switch (item.typename) {
        case "GroupItem":
        case "CompoundPathItem":
            continue;
        case "PathItem":
            if (item.guides || item.clipping || (!item.filled && !item.stroked)) continue;
            paths++;
            break;
        case "MeshItem":
            paths++;
            break;
        case "TextFrame":
            if (!item.contents.length) continue;
            text++;
            break;
        case "PlacedItem":
        case "RasterItem":
            images++;
            break;
        default:
            // Symbols, plug-ins and other opaque objects need inspection
            // before their contents can be described as native vectors.
            other++;
        }
        countLayer(item.layer);
    }
    if (vectorOnly && (images || other || !(paths || text))) {
        throw new Error("Vector-only output requires editable native paths or type. Expand or redraw embedded artwork.");
    }
    if (!occupied.length || (images && occupied.length < 2)) {
        throw new Error("Flat artwork: draw native vectors or separate the artwork onto independently populated layers.");
    }
    return occupied.length + " populated layers, " + paths + " vector paths/meshes, " +
        text + " text frames, " + images + " raster/placed objects, " + other + " other objects";
}
