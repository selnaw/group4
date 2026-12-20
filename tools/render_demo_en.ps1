# Compose the English demo video: recording + layout + six cards + eight narration clips.
# Timeline (seconds):
#   card1  0.0-7.3    card2  7.3-13.5   card3 13.5-29.4
#   card4 29.4-35.2   card5 35.2-43.6   card6 43.6-62.0
#   narration starts at 0, 7.3, 13.8, 21.3, 29.6, 35.3, 43.8, 52.5
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$tmp = Join-Path $root "_tmp_record"
$en = Join-Path $tmp "en"
$ff = $env:FFMPEG_BIN
if (-not $ff) {
  $command = Get-Command ffmpeg -ErrorAction SilentlyContinue
  if ($command) { $ff = $command.Source }
}
if (-not $ff -or -not (Test-Path -LiteralPath $ff)) {
  throw "ffmpeg was not found. Install it, or set FFMPEG_BIN to ffmpeg.exe."
}

$vid = Join-Path $tmp "en_demo3.mp4"
$bg = Join-Path $en "bg.png"
$out = Join-Path $root "演示视频_英文版.mp4"

$fc = @(
  "[0:v]scale=812:900,setsar=1[sc]",
  "[1:v][sc]overlay=0:0[base]",
  "[base][2:v]overlay=844:330:enable='between(t,0,7.3)'[o1]",
  "[o1][3:v]overlay=844:330:enable='between(t,7.3,13.5)'[o2]",
  "[o2][4:v]overlay=844:330:enable='between(t,13.5,29.4)'[o3]",
  "[o3][5:v]overlay=844:330:enable='between(t,29.4,35.2)'[o4]",
  "[o4][6:v]overlay=844:330:enable='between(t,35.2,43.6)'[o5]",
  "[o5][7:v]overlay=844:330:enable='between(t,43.6,62.0)'[vout]",
  "[8:a]aresample=44100,adelay=0|0[a1]",
  "[9:a]aresample=44100,adelay=7300|7300[a2]",
  "[10:a]aresample=44100,adelay=13800|13800[a3]",
  "[11:a]aresample=44100,adelay=21300|21300[a4]",
  "[12:a]aresample=44100,adelay=29600|29600[a5]",
  "[13:a]aresample=44100,adelay=35300|35300[a6]",
  "[14:a]aresample=44100,adelay=43800|43800[a7]",
  "[15:a]aresample=44100,adelay=52500|52500[a8]",
  "[a1][a2][a3][a4][a5][a6][a7][a8]amix=inputs=8:normalize=0:dropout_transition=0,volume=1.55,alimiter=limit=0.95[aout]"
) -join ";"

$argv = @(
  "-hide_banner", "-y",
  "-i", $vid,
  "-i", $bg,
  "-i", (Join-Path $en "card1.png"),
  "-i", (Join-Path $en "card2.png"),
  "-i", (Join-Path $en "card3.png"),
  "-i", (Join-Path $en "card4.png"),
  "-i", (Join-Path $en "card5.png"),
  "-i", (Join-Path $en "card6.png"),
  "-i", (Join-Path $en "voice\v1.mp3"),
  "-i", (Join-Path $en "voice\v2.mp3"),
  "-i", (Join-Path $en "voice\v3.mp3"),
  "-i", (Join-Path $en "voice\v4.mp3"),
  "-i", (Join-Path $en "voice\v5.mp3"),
  "-i", (Join-Path $en "voice\v6.mp3"),
  "-i", (Join-Path $en "voice\v7.mp3"),
  "-i", (Join-Path $en "voice\v8.mp3"),
  "-filter_complex", $fc,
  "-map", "[vout]", "-map", "[aout]",
  "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
  "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
  "-t", "62.0",
  "-movflags", "+faststart",
  $out
)

& $ff @argv 2>&1 | Select-Object -Last 4
if (Test-Path $out) { (Get-Item $out).Length }
