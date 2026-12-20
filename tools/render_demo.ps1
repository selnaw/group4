# 把画布录屏 + 版式底图 + 说明卡片 + 6 段旁白合成 1600x900 演示视频
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$tmp = Join-Path $root "_tmp_record"
$ff = $env:FFMPEG_BIN
if (-not $ff) {
  $command = Get-Command ffmpeg -ErrorAction SilentlyContinue
  if ($command) { $ff = $command.Source }
}
if (-not $ff -or -not (Test-Path -LiteralPath $ff)) {
  throw "ffmpeg was not found. Install it, or set FFMPEG_BIN to ffmpeg.exe."
}

$vid = Join-Path $tmp "demo.mp4"
$bg = Join-Path $tmp "bg.png"
$out = Join-Path $root "演示视频_F19_F20.mp4"

$fc = @(
  "[0:v]scale=812:900,setsar=1[sc]",
  "[1:v][sc]overlay=0:0[base]",
  "[base][2:v]overlay=844:330:enable='between(t,0,6.2)'[o1]",
  "[o1][3:v]overlay=844:330:enable='between(t,6.2,13.4)'[o2]",
  "[o2][4:v]overlay=844:330:enable='between(t,13.4,23.0)'[o3]",
  "[o3][5:v]overlay=844:330:enable='between(t,23.0,39.0)'[o4]",
  "[o4][6:v]overlay=844:330:enable='between(t,39.0,53.5)'[o5]",
  "[o5][7:v]overlay=844:330:enable='between(t,53.5,60.6)'[vout]",
  "[8:a]aresample=44100,adelay=0|0[a1]",
  "[9:a]aresample=44100,adelay=6200|6200[a2]",
  "[10:a]aresample=44100,adelay=13400|13400[a3]",
  "[11:a]aresample=44100,adelay=23000|23000[a4]",
  "[12:a]aresample=44100,adelay=39000|39000[a5]",
  "[13:a]aresample=44100,adelay=53500|53500[a6]",
  "[a1][a2][a3][a4][a5][a6]amix=inputs=6:normalize=0:dropout_transition=0,volume=1.45,alimiter=limit=0.95[aout]"
) -join ";"

$argv = @(
  "-hide_banner", "-y",
  "-i", $vid,
  "-i", $bg,
  "-i", (Join-Path $tmp "card1.png"),
  "-i", (Join-Path $tmp "card2.png"),
  "-i", (Join-Path $tmp "card3.png"),
  "-i", (Join-Path $tmp "card4.png"),
  "-i", (Join-Path $tmp "card5.png"),
  "-i", (Join-Path $tmp "card6.png"),
  "-i", (Join-Path $tmp "voice_e\v1.mp3"),
  "-i", (Join-Path $tmp "voice_e\v2.mp3"),
  "-i", (Join-Path $tmp "voice_e\v3.mp3"),
  "-i", (Join-Path $tmp "voice_e\v4.mp3"),
  "-i", (Join-Path $tmp "voice_e\v5.mp3"),
  "-i", (Join-Path $tmp "voice_e\v6.mp3"),
  "-filter_complex", $fc,
  "-map", "[vout]", "-map", "[aout]",
  "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
  "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
  "-t", "60.3",
  "-movflags", "+faststart",
  $out
)

& $ff @argv 2>&1 | Select-Object -Last 6
if (Test-Path $out) { (Get-Item $out).Length }
