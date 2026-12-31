#Requires -Version 5.1
# Opt-in desktop check for a newly generated, trusted local exercise deck only.
param(
    [Parameter(Mandatory=$true)][string]$Deck,
    [Parameter(Mandatory=$true)][string]$OutputFolder
)
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop') { throw 'Use Windows PowerShell 5.1' }
$path = (Get-Item -LiteralPath $Deck -ErrorAction Stop).FullName
if ([System.IO.Path]::GetExtension($path) -ne '.pptx' -or $path.StartsWith('\\')) { throw 'Use a local .pptx' }
if (Test-Path -LiteralPath $OutputFolder) { throw 'Choose a new local output folder' }
$folder = (New-Item -ItemType Directory -Path $OutputFolder -ErrorAction Stop).FullName
function Get-DeckFingerprint ([string]$Source) {
    $stream = [System.IO.File]::OpenRead($Source)
    $algorithm = [System.Security.Cryptography.SHA256]::Create()
    try {
        return [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-', '').ToLowerInvariant()
    } finally {
        $stream.Dispose()
        $algorithm.Dispose()
    }
}
$hash = Get-DeckFingerprint $path
$results = [System.Collections.Generic.List[object]]::new()

function Add-TextMeasurement ($Shape, $Page, $Owner, $Row, $Column) {
    if (-not $Shape.HasTextFrame -or -not $Shape.TextFrame.HasText) { return }
    $range = $Shape.TextFrame.TextRange
    if ([string]::IsNullOrWhiteSpace($range.Text)) { return }
    $ink = @([double]$range.BoundLeft, [double]$range.BoundTop, [double]$range.BoundWidth, [double]$range.BoundHeight)
    $results.Add(@{page=$Page; shape=$Owner; row=$Row; column=$Column; ink=$ink})
}

$running = [bool](Get-Process -Name POWERPNT -ErrorAction SilentlyContinue)
$app = New-Object -ComObject PowerPoint.Application
try {
    $version = [string]$app.Version
    $build = [string]$app.Build
    $presentation = $app.Presentations.Open($path, -1, 0, 0)
    try {
        $count = $presentation.Slides.Count
        foreach ($slide in $presentation.Slides) {
            $page = $slide.SlideIndex
            $slide.Export((Join-Path $folder ("slide-{0:d2}.png" -f $page)), "PNG", 1280, 720)
            foreach ($shape in $slide.Shapes) {
                if ($shape.HasTable) {
                    $table = $shape.Table
                    for ($r=1; $r -le $table.Rows.Count; $r++) {
                        for ($c=1; $c -le $table.Columns.Count; $c++) {
                            Add-TextMeasurement $table.Cell($r,$c).Shape $page $shape.Id $r $c
                        }
                    }
                } else {
                    Add-TextMeasurement $shape $page $shape.Id 0 0
                }
            }
        }
    } finally {
        $presentation.Close()
    }
} finally {
    if (-not $running -and $app.Presentations.Count -eq 0) { $app.Quit() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
if ((Get-DeckFingerprint $path) -ne $hash) {
    throw 'Source changed during rendering'
}
$receipt = @{format='academic-powerpoint-bounds/1'; sha256=$hash; version=$version; build=$build;
             slides=$count; readings=$results.ToArray()}
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $folder 'bounds.json') -Encoding UTF8
Write-Output ("PowerPoint {0} build {1}, {2} slides, {3} text measurements" -f $version,$build,$count,$results.Count)
