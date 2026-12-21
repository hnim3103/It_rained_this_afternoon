# Serves the Web build in .\game at http://localhost:8137 and opens it in the default browser. Offline: browsers allow
# the camera on localhost without HTTPS, and every file the game and the hand tracker need is in .\game.
# Unity's loader unpacks the compressed build itself (decompression fallback), so this only sends files.
param([string]$Page = "")
$ErrorActionPreference = "Stop"
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot "game")) + [IO.Path]::DirectorySeparatorChar
$port = 8137
$url = "http://localhost:$port/$Page"
$types = @{
    ".html" = "text/html; charset=utf-8"; ".js" = "text/javascript"; ".mjs" = "text/javascript"; ".wasm" = "application/wasm";
    ".json" = "application/json"; ".css" = "text/css"; ".png" = "image/png"; ".jpg" = "image/jpeg"; ".ico" = "image/x-icon";
    ".svg" = "image/svg+xml"
}

$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:$port/")
try {
    $listener.Start()
} catch {
    Write-Host "The game is already running (port $port is in use). Opening it again."
    Start-Process $url
    exit
}
Write-Host "It rained this afternoon is running at $url"
Write-Host "Keep this window open while playing. Close it to stop the game."
Start-Process $url

while ($listener.IsListening) {
    $context = $listener.GetContext()
    $response = $context.Response
    try {
        $path = [Uri]::UnescapeDataString($context.Request.Url.AbsolutePath).TrimStart('/')
        if ($path -eq "") { $path = "index.html" }
        $file = [IO.Path]::GetFullPath((Join-Path $root $path))
        if ($file.StartsWith($root) -and (Test-Path -LiteralPath $file -PathType Leaf)) {   # never outside .\game
            $extension = [IO.Path]::GetExtension($file).ToLowerInvariant()
            $response.ContentType = if ($types.ContainsKey($extension)) { $types[$extension] } else { "application/octet-stream" }
            $bytes = [IO.File]::ReadAllBytes($file)
            $response.ContentLength64 = $bytes.Length
            $response.OutputStream.Write($bytes, 0, $bytes.Length)
        } else {
            $response.StatusCode = 404
        }
    } catch {
        # the browser closed the connection mid-file: nothing to do
    } finally {
        $response.Close()
    }
}
