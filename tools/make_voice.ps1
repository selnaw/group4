# 用 Windows 自带中文语音合成 6 段旁白，输出到 _tmp_record/voice/
Add-Type -AssemblyName System.Speech

$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$outDir = Join-Path $root "_tmp_record\voice"
New-Item -ItemType Directory -Force -Path $outDir | Out-Null

$lines = Get-Content (Join-Path $PSScriptRoot "tts_lines.txt") -Encoding UTF8 | Where-Object { $_.Trim() -ne "" }

$i = 0
foreach ($line in $lines) {
    $i++
    $path = Join-Path $outDir ("v{0}.wav" -f $i)
    $s = New-Object System.Speech.Synthesis.SpeechSynthesizer
    $s.SelectVoice("Microsoft Huihui Desktop")
    $s.Rate = 1
    $s.Volume = 100
    $s.SetOutputToWaveFile($path)
    $s.Speak($line.Trim())
    $s.Dispose()
    Write-Output ("v{0}.wav  {1}" -f $i, $line.Trim())
}