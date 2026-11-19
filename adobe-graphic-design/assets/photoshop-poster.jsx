function build() {
    var doc = app.documents.add(UnitValue(900, "px"), UnitValue(1120, "px"), 72,
                                "Afterglow", NewDocumentMode.RGB, DocumentFill.TRANSPARENT);
    function color(hex) {
        var c = new SolidColor();
        c.rgb.hexValue = hex;
        return c;
    }
    function px(x, y) { return [UnitValue(x, "px"), UnitValue(y, "px")]; }
    function paint(name, coords, hex) {
        var layer = doc.artLayers.add(), points = [];
        layer.name = name;
        for (var i = 0; i < coords.length; i++) points.push(px(coords[i][0], coords[i][1]));
        doc.selection.select(points, SelectionType.REPLACE, 0, true);
        doc.selection.fill(color(hex));
        doc.selection.deselect();
    }
    doc.activeLayer.name = "Midnight sky";
    doc.selection.selectAll();
    doc.selection.fill(color("172D38"));
    doc.selection.deselect();
    var disc = [];
    for (var i = 0; i < 128; i++) {
        var a = 2 * Math.PI * i / 128;
        disc.push([537 + 225 * Math.cos(a), 419 + 225 * Math.sin(a)]);
    }
    paint("Setting sun", disc, "FF875B");
    paint("Distant ridge", [[0,603],[183,505],[235,529],[459,403],[574,479],[650,461],[900,602],[900,788],[0,788]], "6F9090");
    paint("Near ridge", [[0,672],[202,572],[295,621],[522,517],[679,601],[773,551],[900,618],[900,788],[0,788]], "355E68");
    paint("Valley", [[0,719],[233,657],[357,675],[640,608],[900,685],[900,789],[0,789]], "24434F");
    function label(value, x, y, size, tracking, bold) {
        var layer = doc.artLayers.add();
        layer.kind = LayerKind.TEXT;
        layer.name = value;
        var t = layer.textItem;
        t.contents = value;
        try { t.font = bold ? "Arial-BoldMT" : "ArialMT"; } catch (e) {}
        t.size = UnitValue(size, "pt");
        t.tracking = tracking;
        t.color = color("F9E8CD");
        t.position = px(x, y);
    }
    label("LANDSCAPE STUDIES", 55, 85, 18, 185, false);
    label("AFTERGLOW", 50, 938, 109, -45, true);
    label("Last light along the ridge", 56, 1015, 29, 5, false);
    return doc;
}
