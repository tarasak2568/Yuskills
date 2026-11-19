param(
    [Parameter(Mandatory)][ValidateSet('Illustrator', 'Photoshop')][string]$App,
    [Parameter(Mandatory)][string]$Design,
    [Parameter(Mandatory)][string]$Output,
    [switch]$VectorOnly
)
$ErrorActionPreference = 'Stop'
if ($VectorOnly -and $App -ne 'Illustrator') { throw '-VectorOnly is for Illustrator documents.' }
$designFile = Get-Item -LiteralPath $Design
if ($designFile.Extension -ne '.jsx') { throw 'Design must be a JSX file defining build().' }
$destination = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Output)
$extension = if ($App -eq 'Illustrator') { '.ai' } else { '.psd' }
if ([IO.Path]::GetExtension($destination) -ne $extension) { throw "Use $extension for $App." }
if (Test-Path -LiteralPath $destination) { throw "Output already exists: $destination" }

$program = "$App.Application"
if (-not [type]::GetTypeFromProgID($program)) { throw "$App desktop is not registered in Windows ($program)." }
$source = [IO.File]::ReadAllText($designFile.FullName)
$photoHelper = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'place_photo.jsx'))
$targetLiteral = ConvertTo-Json -InputObject $destination -Compress
$inspect = ''
$verify = 'var details = "";'
$save = if ($App -eq 'Illustrator') {
    $inspect = [IO.File]::ReadAllText((Join-Path $PSScriptRoot 'inspect_artwork.jsx'))
    $strict = if ($VectorOnly) { 'true' } else { 'false' }
    $verify = "var details = inspectArtwork(doc, $strict);"
    'doc.saveAs(target, new IllustratorSaveOptions()); doc.activate(); app.redraw();'
} else {
    'var options = new PhotoshopSaveOptions(); options.layers = true; doc.saveAs(target, options, false); app.activeDocument = doc; app.bringToFront();'
}
$scriptText = @"
(function () {
    $photoHelper
    $inspect
    $source
    var target = new File($targetLiteral);
    if (target.exists) throw new Error("Output already exists");
    var doc = build();
    if (!doc || doc.typename !== "Document") throw new Error("build() must return a document");
    $verify
    $save
    if (!target.exists || app.activeDocument.fullName.fsName.toLowerCase() !== target.fsName.toLowerCase())
        throw new Error("Could not verify the active output document");
    return String(doc.layers.length) + "|" + details;
}());
"@
$parent = [IO.Path]::GetDirectoryName($destination)
[IO.Directory]::CreateDirectory($parent) | Out-Null
$application = New-Object -ComObject $program
$summary = ([string]$application.DoJavaScript($scriptText)).Split('|', 2)
$layerCount = [int]$summary[0]
$result = Get-Item -LiteralPath $destination
if ($result.Length -le 0 -or [int]$layerCount -lt 1) { throw "Could not verify $destination." }
Write-Output ("{0} | {1} | {2} bytes | {3} layers" -f $App, $result.FullName, $result.Length, $layerCount)
if ($summary[1]) { Write-Output $summary[1] }
