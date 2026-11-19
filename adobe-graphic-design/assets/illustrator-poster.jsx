function build() {
    var width = 900, height = 1120;
    var doc = app.documents.add(DocumentColorSpace.RGB, width, height);
    var bounds = doc.artboards[0].artboardRect;
    function point(x, y) { return [bounds[0] + x, bounds[1] - y]; }
    function color(hex) {
        var c = new RGBColor();
        c.red = parseInt(hex.substr(0, 2), 16);
        c.green = parseInt(hex.substr(2, 2), 16);
        c.blue = parseInt(hex.substr(4, 2), 16);
        return c;
    }
    function style(item, name, hex) {
        item.name = name;
        item.stroked = false;
        item.filled = true;
        item.fillColor = color(hex);
        return item;
    }
    function polygon(layer, name, coords, hex) {
        var path = layer.pathItems.add(), points = [];
        for (var i = 0; i < coords.length; i++) points.push(point(coords[i][0], coords[i][1]));
        path.setEntirePath(points);
        path.closed = true;
        return style(path, name, hex);
    }
    var sky = doc.layers[0];
    sky.name = "Midnight sky";
    polygon(sky, "Midnight", [[0,0],[900,0],[900,1120],[0,1120]], "172D38");
    var art = doc.layers.add();
    art.name = "Solar landscape";
    var sun = point(312, 194);
    style(art.pathItems.ellipse(sun[1], sun[0], 450, 450), "Setting sun", "FF875B");
    polygon(art, "Distant ridge", [[0,603],[183,505],[235,529],[459,403],[574,479],[650,461],[900,602],[900,788],[0,788]], "6F9090");
    polygon(art, "Near ridge", [[0,672],[202,572],[295,621],[522,517],[679,601],[773,551],[900,618],[900,788],[0,788]], "355E68");
    polygon(art, "Valley", [[0,719],[233,657],[357,675],[640,608],[900,685],[900,789],[0,789]], "24434F");
    var type = doc.layers.add();
    type.name = "Editable typography";
    function label(value, x, y, size, tracking, bold) {
        var t = type.textFrames.pointText(point(x, y));
        t.contents = value;
        var a = t.textRange.characterAttributes;
        try { a.textFont = app.textFonts.getByName(bold ? "Arial-BoldMT" : "ArialMT"); } catch (e) {}
        a.size = size;
        a.tracking = tracking;
        a.fillColor = color("F9E8CD");
    }
    label("LANDSCAPE STUDIES", 55, 85, 18, 185, false);
    label("AFTERGLOW", 50, 938, 109, -45, true);
    label("Last light along the ridge", 56, 1015, 29, 5, false);
    doc.selection = null;
    app.executeMenuCommand("fitin");
    return doc;
}
