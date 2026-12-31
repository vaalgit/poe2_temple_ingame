# POE2 Temple Solver - local static file server
# Uses only Windows PowerShell/.NET; no Python, Node.js, admin rights, or internet required.
$ErrorActionPreference = 'Stop'
$root = [System.IO.Path]::GetFullPath($PSScriptRoot)
$listener = $null
$port = $null

for ($candidate = 8000; $candidate -le 8010; $candidate++) {
    $test = $null
    try {
        $test = New-Object System.Net.Sockets.TcpListener([System.Net.IPAddress]::Loopback, $candidate)
        $test.Start()
        $listener = $test
        $port = $candidate
        break
    } catch {
        if ($test) { try { $test.Stop() } catch {} }
    }
}
if (-not $listener) {
    throw '無法使用連接埠 8000-8010。請關閉其他本機網站伺服器後重試。'
}

$mime = @{
    '.html' = 'text/html; charset=utf-8'
    '.htm'  = 'text/html; charset=utf-8'
    '.mjs'  = 'text/javascript; charset=utf-8'
    '.js'   = 'text/javascript; charset=utf-8'
    '.css'  = 'text/css; charset=utf-8'
    '.json' = 'application/json; charset=utf-8'
    '.svg'  = 'image/svg+xml'
    '.png'  = 'image/png'
    '.jpg'  = 'image/jpeg'
    '.jpeg' = 'image/jpeg'
    '.webp' = 'image/webp'
    '.gif'  = 'image/gif'
    '.ico'  = 'image/x-icon'
    '.woff' = 'font/woff'
    '.woff2'= 'font/woff2'
    '.txt'  = 'text/plain; charset=utf-8'
}

$url = "http://127.0.0.1:$port/"
$listener.Start()
Write-Host ''
Write-Host '============================================' -ForegroundColor Cyan
Write-Host '       POE2 神廟解算器已成功啟動' -ForegroundColor Green
Write-Host "       網址：$url" -ForegroundColor Yellow
Write-Host '============================================' -ForegroundColor Cyan
Write-Host '請保持此視窗開啟。要停止伺服器，請按 Ctrl+C。'
Write-Host ''

try {
    Start-Process $url
} catch {
    Write-Host "無法自動開啟瀏覽器，請手動開啟：$url" -ForegroundColor Yellow
}

try {
    while ($listener) {
        $client = $null
        try {
            $client = $listener.AcceptTcpClient()
            $client.ReceiveTimeout = 5000
            $client.SendTimeout = 5000
            $stream = $client.GetStream()
            $reader = New-Object System.IO.StreamReader($stream, [System.Text.Encoding]::ASCII, $false, 1024, $true)
            $requestLine = $reader.ReadLine()
            if ([string]::IsNullOrWhiteSpace($requestLine)) { continue }

            # Consume request headers (GET/HEAD only; request body is not used).
            while ($true) {
                $headerLine = $reader.ReadLine()
                if ($null -eq $headerLine -or $headerLine -eq '') { break }
            }

            $parts = $requestLine.Split(' ')
            if ($parts.Length -lt 2 -or ($parts[0] -ne 'GET' -and $parts[0] -ne 'HEAD')) {
                $status = '405 Method Not Allowed'
                $body = [System.Text.Encoding]::UTF8.GetBytes('Method Not Allowed')
                $contentType = 'text/plain; charset=utf-8'
            } else {
                $rawPath = ($parts[1] -split '\?', 2)[0]
                try { $decodedPath = [Uri]::UnescapeDataString($rawPath) } catch { $decodedPath = '/' }
                if ($decodedPath -eq '/') { $decodedPath = '/index.html' }
                $relative = $decodedPath.TrimStart('/').Replace('/', [System.IO.Path]::DirectorySeparatorChar)
                $filePath = [System.IO.Path]::GetFullPath((Join-Path $root $relative))
                $rootPrefix = $root.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar

                if (-not $filePath.StartsWith($rootPrefix, [System.StringComparison]::OrdinalIgnoreCase) -or -not (Test-Path -LiteralPath $filePath -PathType Leaf)) {
                    $status = '404 Not Found'
                    $body = [System.Text.Encoding]::UTF8.GetBytes('Not Found')
                    $contentType = 'text/plain; charset=utf-8'
                } else {
                    $status = '200 OK'
                    $body = [System.IO.File]::ReadAllBytes($filePath)
                    $ext = [System.IO.Path]::GetExtension($filePath).ToLowerInvariant()
                    if ($mime.ContainsKey($ext)) { $contentType = $mime[$ext] } else { $contentType = 'application/octet-stream' }
                }
            }

            $sendBody = ($parts.Length -ge 1 -and $parts[0] -eq 'GET')
            $header = "HTTP/1.1 $status`r`nContent-Type: $contentType`r`nContent-Length: $($body.Length)`r`nCache-Control: no-store`r`nConnection: close`r`nX-Content-Type-Options: nosniff`r`n`r`n"
            $headerBytes = [System.Text.Encoding]::ASCII.GetBytes($header)
            $stream.Write($headerBytes, 0, $headerBytes.Length)
            if ($sendBody -and $body.Length -gt 0) { $stream.Write($body, 0, $body.Length) }
            $stream.Flush()
        } catch {
            # A browser may close a connection early; keep the local server running.
        } finally {
            if ($client) { $client.Close() }
        }
    }
} finally {
    if ($listener) { $listener.Stop() }
}
