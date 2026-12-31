#Requires -Version 5.1
# Optional native PowerPoint test for fresh, trusted copies of search-talk and close-reading.
param(
    [Parameter(Mandatory=$true)][string]$Deck,
    [Parameter(Mandatory=$true)][string]$OutputFolder,
    [switch]$Video
)
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop') { throw 'Use Windows PowerShell 5.1' }
$path = (Get-Item -LiteralPath $Deck).FullName
if ([IO.Path]::GetExtension($path) -ne '.pptx' -or $path.StartsWith('\\')) { throw 'Use a local exercise .pptx' }
if ((Test-Path -LiteralPath $OutputFolder) -or [IO.Path]::GetFullPath($OutputFolder).StartsWith('\\')) {
    throw 'Use a new local output folder'
}
$dest = (New-Item -ItemType Directory -Path $OutputFolder).FullName
$hash = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
$running = [bool](Get-Process -Name POWERPNT -ErrorAction SilentlyContinue)
$app = New-Object -ComObject PowerPoint.Application
try {
    $pres = $app.Presentations.Open($path, -1, 0, 0)
    try {
        if ($pres.Slides.Count -notin @(7, 11)) { throw 'Expected a generated lesson example' }
        $pages = @{}
        $links = @()
        $events = @()
        $motion = @()
        foreach ($slide in $pres.Slides) { $pages[[string]$slide.SlideID] = [int]$slide.SlideIndex }
        foreach ($slide in $pres.Slides) {
            $number = [int]$slide.SlideIndex
            foreach ($shape in $slide.Shapes) {
                if ($shape.Name -match '^(Choice [123]|Jump)$') {
                    $action = $shape.ActionSettings.Item(1)
                    if ([int]$action.Action -ne 7) { throw 'Missing native hyperlink' }
                    $address = $action.Hyperlink
                    if ($address.Address) { throw 'Expected an internal slide only' }
                    $target = $pages[([string]$address.SubAddress).Split(',')[0]]
                    if (-not $target) { throw 'Unresolved internal slide' }
                    $links += @{page=$number; name=$shape.Name; target=$target}
                }
            }
            $sequence = $slide.TimeLine.MainSequence
            for ($i = 1; $i -le $sequence.Count; $i++) {
                $effect = $sequence.Item($i)
                $events += @{page=$number; order=$i; shape=$effect.Shape.Name; effect=[int]$effect.EffectType;
                             trigger=[int]$effect.Timing.TriggerType; duration=[double]$effect.Timing.Duration}
            }
            $transition = $slide.SlideShowTransition
            if ([int]$transition.EntryEffect -ne 0) {
                $motion += @{page=$number; effect=[int]$transition.EntryEffect; duration=[double]$transition.Duration}
            }
        }
        if ($Video) {
            $file = Join-Path $dest 'lesson.mp4'
            $pres.CreateVideo($file, $false, 2, 720, 30, 90)
            $clock = [Diagnostics.Stopwatch]::StartNew()
            do {
                Start-Sleep -Milliseconds 500
                $status = $pres.CreateVideoStatus
            } while (($status -in @(0, 1, 2)) -and ($clock.Elapsed.TotalSeconds -lt 240))
            if ($status -ne 3) { throw "Video export status $status" }
        }
    } finally { $pres.Close() }
    $receipt = @{sha256=$hash; version=[string]$app.Version; build=[string]$app.Build;
                 links=$links; effects=$events; transitions=$motion}
} finally {
    if (-not $running -and $app.Presentations.Count -eq 0) { $app.Quit() }
    [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
}
if ((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $hash) {
    throw 'Deck changed during inspection'
}
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $dest 'native.json') -Encoding UTF8
Write-Output ("{0} local links, {1} native effects, {2} transitions" -f $links.Count,$events.Count,$motion.Count)
