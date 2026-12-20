# Compose the English demo video: live recording + layout + eight caption cards + eight narration clips.
# Narration start times were matched to what actually happens on screen, measured by
# pulling frames out of the recording at 5/20/35/50/65/80/95/110 s.
#   card1  0-9     card2  9-22    card3 22-40   card4 40-54
#   card5 54-66    card6 66-86    card7 86-106  card8 106-124
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$tmp = Join-Path $root "_tmp_record"
$en = Join-Path $tmp "enf"
$ff = $env:FFMPEG_BIN
if (-not $ff) {
  $command = Get-Command ffmpeg -ErrorAction SilentlyContinue
  if ($command) { $ff = $command.Source }
}
if (-not $ff -or -not (Test-Path -LiteralPath $ff)) {
  throw "ffmpeg was not found. Install it, or set FFMPEG_BIN to ffmpeg.exe."
}

$vid = Join-Path $tmp "en_demo4.webm"
$bg = Join-Path $en "bg.png"
$out = Join-Path $root "演示视频_英文女声.mp4"

$fc = @(
  "[0:v]scale=812:900,setsar=1,fps=30[sc]",
  "[1:v][sc]overlay=0:0[base]",
  "[base][2:v]overlay=844:330:enable='between(t,0,9)'[o1]",
  "[o1][3:v]overlay=844:330:enable='between(t,9,22)'[o2]",
  "[o2][4:v]overlay=844:330:enable='between(t,22,40)'[o3]",
  "[o3][5:v]overlay=844:330:enable='between(t,40,54)'[o4]",
  "[o4][6:v]overlay=844:330:enable='between(t,54,66)'[o5]",
  "[o5][7:v]overlay=844:330:enable='between(t,66,86)'[o6]",
  "[o6][8:v]overlay=844:330:enable='between(t,86,106)'[o7]",
  "[o7][9:v]overlay=844:330:enable='between(t,106,124)'[vout]",
  "[10:a]aresample=44100,adelay=0|0[a1]",
  "[11:a]aresample=44100,adelay=9000|9000[a2]",
  "[12:a]aresample=44100,adelay=22000|22000[a3]",
  "[13:a]aresample=44100,adelay=40000|40000[a4]",
  "[14:a]aresample=44100,adelay=54000|54000[a5]",
  "[15:a]aresample=44100,adelay=66000|66000[a6]",
  "[16:a]aresample=44100,adelay=86000|86000[a7]",
  "[17:a]aresample=44100,adelay=108000|108000[a8]",
  "[a1][a2][a3][a4][a5][a6][a7][a8]amix=inputs=8:normalize=0:dropout_transition=0,volume=1.85,alimiter=limit=0.94[aout]"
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
  "-i", (Join-Path $en "card7.png"),
  "-i", (Join-Path $en "card8.png"),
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
  "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
  "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
  "-t", "124",
  "-movflags", "+faststart",
  $out
)

& $ff @argv 2>&1 | Select-Object -Last 4
if (Test-Path $out) { (Get-Item $out).Length }
