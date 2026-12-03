# Record a ~70s demo of the main flow by sampling emulator screenshots.
# The HarmonyOS emulator image has no screenrecord binary, so frames are grabbed
# with snapshot_display in a device-side loop and muxed with ffmpeg afterwards.
$ErrorActionPreference = 'Continue'
$hdc = 'D:\DevEco Studio\sdk\default\openharmony\toolchains\hdc.exe'
$ff  = 'C:\Users\13090\.dsh-wallpaper-engine\ffmpeg\ffmpeg.exe'
$out = 'D:\time-capsule\deliver\04_验证与过程材料'
$tmp = 'D:\time-capsule\build_tmp\vid'
New-Item -ItemType Directory -Force -Path $out | Out-Null
Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $tmp | Out-Null

function Tap([int]$x, [int]$y, [int]$ms = 120) {
    & $hdc shell uinput -T -m $x $y $x $y $ms | Out-Null
}
function Wait([int]$ms) { Start-Sleep -Milliseconds $ms }
function Key([string]$t) { & $hdc shell 'uitest uiInput inputText 400 430 "' + $t + '"' | Out-Null }

# --- reset app state -------------------------------------------------------
& $hdc shell 'bm clean -n com.timecapsule.app -d' | Out-Null
& $hdc shell 'aa force-stop com.timecapsule.app' | Out-Null
& $hdc shell 'aa start -a EntryAbility -b com.timecapsule.app' | Out-Null
Wait 3500

# --- pre-grant the microphone so no dialog appears mid-recording -----------
Tap 640 2412; Wait 1500
Tap 725 1064; Wait 1800
Tap 640 2126; Wait 2200          # first press: permission dialog shows up
# dump layout to find the allow button instead of guessing
& $hdc shell 'uitest dumpLayout -p /data/local/tmp/pl.json' | Out-Null
& $hdc file recv /data/local/tmp/pl.json "$tmp\pl.json" | Out-Null
$allow = $null
try {
    $j = Get-Content "$tmp\pl.json" -Raw -Encoding UTF8 | ConvertFrom-Json
    $stack = New-Object System.Collections.Stack
    $stack.Push($j)
    while ($stack.Count -gt 0) {
        $n = $stack.Pop()
        foreach ($c in $n.children) { $stack.Push($c) }
        $t = [string]$n.attributes.text
        if ($t -match '允许|始终允许') {
            if ($null -eq $allow) { $allow = [string]$n.attributes.bounds }
        }
    }
} catch { }
Write-Host "allow bounds: $allow"
if ($allow -match '\[(\d+),(\d+)\]\[(\d+),(\d+)\]') {
    $cx = [int](([int]$Matches[1] + [int]$Matches[3]) / 2)
    $cy = [int](([int]$Matches[2] + [int]$Matches[4]) / 2)
    Tap $cx $cy; Wait 2200
}
Tap 640 2126; Wait 1200        # stop the throwaway recording
Tap 360 2559; Wait 1200        # cancel the sheet
Tap 130 225; Wait 1500         # leave editor without content

# --- start the device-side capture loop ------------------------------------
& $hdc shell 'rm -rf /data/local/tmp/v; mkdir -p /data/local/tmp/v; touch /data/local/tmp/RUN' | Out-Null
$loop = 'i=1; while [ -f /data/local/tmp/RUN ] && [ $i -le 3000 ]; do snapshot_display -f /data/local/tmp/v/$i.jpeg -w 540 -h 1195 >/dev/null 2>&1; sleep 0.02; i=$((i+1)); done; echo LOOPDONE'
$job = Start-Job -ScriptBlock { param($h, $c) & $h shell $c } -ArgumentList $hdc, $loop
Wait 700
$sw = [System.Diagnostics.Stopwatch]::StartNew()

# --- 1. home: empty state --------------------------------------------------
Wait 2200

# --- 2. new capsule --------------------------------------------------------
Tap 640 2412; Wait 1400
Tap 400 430;  Wait 800
Key '写给一年后的自己'; Wait 1300
& $hdc shell 'uinput -K -d 2 -u 2' | Out-Null
Wait 800

# --- 3. text block ---------------------------------------------------------
Tap 200 1064; Wait 1100
Tap 400 1120; Wait 800
& $hdc shell 'uitest uiInput inputText 400 1120 "一年后希望你还记得这个冬天，记得每天练习的那一点点。"' | Out-Null
Wait 1300
& $hdc shell 'uinput -K -d 2 -u 2' | Out-Null
Wait 900

# --- 4. voice block: sheet -> record -> stop -> keep ----------------------
Tap 725 1509; Wait 1500
Tap 640 2126; Wait 7000
Tap 640 2126; Wait 1600
Tap 918 2559; Wait 1800

# --- 5. seal ---------------------------------------------------------------
Tap 640 2548; Wait 2200
Tap 640 2440; Wait 3200

# --- 6. open the sealed capsule from the tray ------------------------------
Tap 640 560; Wait 2600
Tap 115 195; Wait 1600

# --- 7. mine, then backup page --------------------------------------------
Tap 956 2600; Wait 2000
Tap 640 1142; Wait 2600
Tap 115 195; Wait 1200

# --- stop capture ----------------------------------------------------------
$sw.Stop()
$secs = $sw.Elapsed.TotalSeconds
& $hdc shell 'rm -f /data/local/tmp/RUN' | Out-Null
Wait-Job $job -Timeout 60 | Out-Null
Remove-Job $job -Force
$cnt = (& $hdc shell 'ls /data/local/tmp/v | wc -l').Trim()
Write-Host "capture seconds: $([math]::Round($secs,1))  frames: $cnt"

# --- pull & mux ------------------------------------------------------------
& $hdc shell 'cd /data/local/tmp && rm -f v.tar && tar -cf v.tar v' | Out-Null
& $hdc file recv /data/local/tmp/v.tar "$tmp\v.tar" | Out-Null
Push-Location $tmp
& tar -xf v.tar
Pop-Location

$n = (Get-ChildItem "$tmp\v\*.jpeg" | Measure-Object).Count
Write-Host "extracted frames: $n"
if ($n -gt 10) {
    $fps = [math]::Round($n / $secs, 3)
    Write-Host "fps: $fps"
    & $ff -y -framerate $fps -pattern_type glob -i "$tmp\v\*.jpeg" `
        -vf "scale=540:1195:flags=lanczos,format=yuv420p" `
        -c:v libx264 -preset medium -crf 24 -movflags +faststart `
        "$out\核心流程演示_备用录屏.mp4" 2>&1 | Select-Object -Last 3
    Get-Item "$out\核心流程演示_备用录屏.mp4" | Select-Object Name, Length
}
