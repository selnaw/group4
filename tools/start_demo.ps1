param(
  [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$required = @(
  "cartoon_line_viewer.html",
  "core\drawingMask.js",
  "vendor\three\three.module.js",
  "vendor\three\addons\controls\OrbitControls.js",
  "vendor\three\addons\loaders\GLTFLoader.js",
  "vendor\three\addons\loaders\OBJLoader.js",
  "vendor\three\addons\lines\LineSegments2.js",
  "vendor\jszip\jszip.js"
)

foreach ($relative in $required) {
  $path = Join-Path $root $relative
  if (-not (Test-Path -LiteralPath $path)) {
    throw "Missing final demo file: $relative"
  }
}

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCommand) {
  throw "Python was not found. Install Python 3.10 or newer."
}

$port = $null
foreach ($candidate in 8000..8010) {
  $listener = [System.Net.Sockets.TcpListener]::new(
    [System.Net.IPAddress]::Loopback,
    $candidate
  )
  try {
    $listener.Start()
    $port = $candidate
    break
  } catch {
    continue
  } finally {
    $listener.Stop()
  }
}

if (-not $port) {
  throw "Ports 8000-8010 are occupied. Cannot start the local demo server."
}

$server = $null
try {
  $server = Start-Process `
    -FilePath $pythonCommand.Source `
    -ArgumentList @("-m", "http.server", "$port", "--bind", "127.0.0.1") `
    -WorkingDirectory $root `
    -PassThru `
    -WindowStyle Hidden

  $url = "http://127.0.0.1:$port/cartoon_line_viewer.html"
  $ready = $false
  foreach ($attempt in 1..30) {
    try {
      $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2
      if ($response.StatusCode -eq 200) {
        $ready = $true
        break
      }
    } catch {
      Start-Sleep -Milliseconds 200
    }
  }

  if (-not $ready) {
    throw "The local server did not start. Check Python and security software."
  }

  if (-not $NoBrowser) {
    Start-Process $url
  }
  Write-Host ""
  Write-Host "Interactive Cartoon Line-Art Viewer is running." -ForegroundColor Green
  Write-Host "URL: $url"
  Write-Host "Runtime dependencies: local vendor directory, offline ready."
  Write-Host ""
  Read-Host "Press Enter to stop the local demo server"
} finally {
  if ($server -and -not $server.HasExited) {
    Stop-Process -Id $server.Id -ErrorAction SilentlyContinue
  }
}
