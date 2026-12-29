#Requires -Version 5.1
# Internal renderer for verify_morph.py. Use only on its three freshly generated decks.
param([string]$Folder, [string]$Times, [string]$Edit, [switch]$DecodeOnly)
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop') { throw 'Run with Windows PowerShell 5.1' }
$modes = @('none', 'fade', 'morph')
if (-not $DecodeOnly) {
    $running = [bool](Get-Process -Name POWERPNT -ErrorAction SilentlyContinue)
    $app = New-Object -ComObject PowerPoint.Application
    try {
        $settings = @{version=$app.Version; build=$app.Build}
        foreach ($mode in $modes) {
            $video = Join-Path $Folder ($mode + '.mp4')
            $copy = Join-Path $Folder ($mode + '-office.pptx')
            if ((Test-Path -LiteralPath $video) -or (Test-Path -LiteralPath $copy)) { throw 'Output exists' }
            $deck = $app.Presentations.Open((Join-Path $Folder ($mode + '.pptx')), -1, 0, 0)
            try {
                $transition = $deck.Slides.Item(3).SlideShowTransition
                $settings[$mode] = @{effect=[int]$transition.EntryEffect; seconds=[double]$transition.Duration}
                $deck.CreateVideo($video, $false, 1, 540, 30, 90)
                $watch = [Diagnostics.Stopwatch]::StartNew()
                do {
                    Start-Sleep -Milliseconds 250
                    $status = $deck.CreateVideoStatus
                } while (($status -in @(0, 1, 2)) -and ($watch.Elapsed.TotalSeconds -lt 120))
                if ($status -ne 3) { throw "PowerPoint export failed for $mode with status $status" }
                $deck.Slides.Item(5).Shapes.Item('Prompt').TextFrame.TextRange.Text = $Edit
                $deck.SaveCopyAs($copy, 24)
            } finally {
                $deck.Close()
            }
        }
        $settings | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $Folder 'office.json') -Encoding UTF8
    } finally {
        if (-not $running -and $app.Presentations.Count -eq 0) { $app.Quit() }
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($app)
    }
    return
}

# Use the system video decoder and request the frame nearest each sample time.
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Media.Editing.MediaComposition, Windows.Media.Editing, ContentType=WindowsRuntime]
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType=WindowsRuntime]
[void][Windows.Media.Editing.MediaClip, Windows.Media.Editing, ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.ImageStream, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
[void][Windows.Media.Editing.VideoFramePrecision, Windows.Media.Editing, ContentType=WindowsRuntime]
$taskMethod = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq "AsTask" -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 -and $_.GetGenericArguments().Count -eq 1 } | Select-Object -First 1
function Get-MorphAsyncResult ($op,[type]$type) {
    $result = $taskMethod.MakeGenericMethod($type).Invoke($null,@($op))
    if (-not $result.Wait(15000)) {throw 'Decode timed out'}
    return $result.Result
}
foreach ($mode in $modes) {
    $path=Join-Path $Folder ($mode+'.mp4')
    $file=Get-MorphAsyncResult ([Windows.Storage.StorageFile]::GetFileFromPathAsync($path)) ([Windows.Storage.StorageFile])
    $clip=Get-MorphAsyncResult ([Windows.Media.Editing.MediaClip]::CreateFromFileAsync($file)) ([Windows.Media.Editing.MediaClip])
    $composition=[Windows.Media.Editing.MediaComposition]::new()
    $collection=[System.Collections.Generic.ICollection`1].MakeGenericType([Windows.Media.Editing.MediaClip])
    $collection.GetMethod("Add").Invoke($composition.Clips,@($clip))
    $duration = $clip.OriginalDuration.TotalMilliseconds
    if ($null -eq $duration) { throw "Cannot read the length of $mode" }
    Write-Output ("$mode $duration ms")
    foreach ($t in [int[]]($Times.Split(','))) {
        if ($t -ge $duration) { throw "Short export for $mode" }
        $frame=Get-MorphAsyncResult ($composition.GetThumbnailAsync([timespan]::FromMilliseconds($t),960,540,[Windows.Media.Editing.VideoFramePrecision]::NearestFrame)) ([Windows.Graphics.Imaging.ImageStream])
        $stream = [IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($frame)
        $output=[System.IO.File]::Open((Join-Path $Folder ("$mode-$t.jpg")),[System.IO.FileMode]::CreateNew)
        try { $stream.CopyTo($output) } finally {$output.Dispose(); $stream.Dispose(); $frame.Dispose()}
    }
}
