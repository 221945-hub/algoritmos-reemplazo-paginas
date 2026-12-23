# Captura el simulador con Chromium y CDP desde Windows PowerShell 5.1.
[CmdletBinding()]
param(
    [uri]$BaseUrl = 'http://127.0.0.1:8000'
)

$ErrorActionPreference = 'Stop'
if (-not $BaseUrl.IsAbsoluteUri -or $BaseUrl.Scheme -notin @('http', 'https')) {
    throw 'BaseUrl debe ser una URL absoluta HTTP o HTTPS.'
}

# Busca instalaciones de equipo y de usuario sin instalar componentes.
$roots = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) |
    Where-Object { $_ } | Select-Object -Unique
$browser = foreach ($relative in 'Google\Chrome\Application\chrome.exe', 'Microsoft\Edge\Application\msedge.exe') {
    foreach ($root in $roots) {
        $candidate = Join-Path $root $relative
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { $candidate }
    }
}
$browser = $browser | Select-Object -First 1
if (-not $browser) { throw 'No se encontro una instalacion de Chrome o Edge.' }

$output = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\docs\img')).Path
$base = $BaseUrl.GetLeftPart([UriPartial]::Path).TrimEnd('/') + '/'
$captures = @(
    @{ File = 'web_paso_a_paso.png'; Query = 'alg=4&marcos=3&paso=18&tema=claro' }
    @{ File = 'web_paso_a_paso_oscuro.png'; Query = 'alg=4&marcos=3&paso=18&tema=oscuro' }
    @{ File = 'web_comparar.png'; Query = 'alg=4&marcos=3&vista=comparar&tema=claro' }
    @{ File = 'web_decision_reloj_t18.png'; Query = 'alg=4&marcos=3&paso=18&tema=claro'; Element = '.decision' }
    @{ File = 'web_decision_wsclock_t27.png'; Query = 'alg=11&marcos=3&paso=27&detalle=1&tema=claro'; Element = '.decision' }
)

$script:cdpId = 0
function Invoke-CdpCommand {
    param([Net.WebSockets.ClientWebSocket]$Socket, [string]$Method, [hashtable]$Parameters = @{})
    $id = ++$script:cdpId
    $json = @{ id = $id; method = $Method; params = $Parameters } | ConvertTo-Json -Depth 10 -Compress
    $message = [ArraySegment[byte]]::new([Text.Encoding]::UTF8.GetBytes($json))
    $buffer = [ArraySegment[byte]]::new([byte[]]::new(65536))
    $timeout = [Threading.CancellationTokenSource]::new(30000)
    $response = [IO.MemoryStream]::new()
    try {
        $null = $Socket.SendAsync($message, [Net.WebSockets.WebSocketMessageType]::Text, $true, $timeout.Token).GetAwaiter().GetResult()
        do {
            $response.SetLength(0)
            do {
                $frame = $Socket.ReceiveAsync($buffer, $timeout.Token).GetAwaiter().GetResult()
                if ($frame.MessageType -eq [Net.WebSockets.WebSocketMessageType]::Close) {
                    throw 'El navegador cerro la conexion de depuracion.'
                }
                $response.Write($buffer.Array, 0, $frame.Count)
            } until ($frame.EndOfMessage)
            $reply = [Text.Encoding]::UTF8.GetString($response.ToArray()) | ConvertFrom-Json
        } until ($reply.id -eq $id)
        if ($reply.error) { throw $reply.error.message }
        return $reply.result
    } catch {
        throw "Error de CDP en ${Method}: $($_.Exception.Message)"
    } finally {
        $response.Dispose()
        $timeout.Dispose()
    }
}

function Invoke-CdpExpression {
    param([Net.WebSockets.ClientWebSocket]$Socket, [string]$Expression)
    $evaluation = Invoke-CdpCommand $Socket 'Runtime.evaluate' @{
        expression = $Expression; awaitPromise = $true; returnByValue = $true
    }
    if ($evaluation.exceptionDetails) {
        throw "Error en la pagina: $($evaluation.exceptionDetails.exception.description)"
    }
    return $evaluation.result.value
}

$temporaryRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
$profile = Join-Path $temporaryRoot ('capturas-web-' + [guid]::NewGuid().ToString('N'))
$process = $null
$socket = [Net.WebSockets.ClientWebSocket]::new()
$socket.Options.Proxy = [Net.WebProxy]::new()
try {
    New-Item -ItemType Directory -Path $profile | Out-Null
    $process = Start-Process -FilePath $browser -PassThru -WindowStyle Hidden -ArgumentList @(
        '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
        '--remote-debugging-port=0', '--remote-debugging-address=127.0.0.1',
        "--user-data-dir=`"$profile`"", 'about:blank'
    )

    # Chromium publica el puerto efimero de este perfil cuando termina de arrancar.
    $portFile = Join-Path $profile 'DevToolsActivePort'
    $deadline = [DateTime]::UtcNow.AddSeconds(20)
    do {
        if ($process.HasExited) { throw "El navegador termino al iniciar (codigo $($process.ExitCode))." }
        if (Test-Path -LiteralPath $portFile) { break }
        Start-Sleep -Milliseconds 150
    } while ([DateTime]::UtcNow -lt $deadline)
    if (-not (Test-Path -LiteralPath $portFile)) { throw 'El navegador no abrio el puerto de depuracion en 20 segundos.' }
    $port = Get-Content -LiteralPath $portFile -TotalCount 1
    $discovery = [Net.HttpWebRequest]::CreateHttp("http://127.0.0.1:$port/json/list")
    $discovery.Proxy = $null
    $discovery.Timeout = 5000
    try {
        $result = $discovery.GetResponse()
        $reader = [IO.StreamReader]::new($result.GetResponseStream())
        try { $targets = $reader.ReadToEnd() | ConvertFrom-Json }
        finally { $reader.Dispose(); $result.Dispose() }
    } catch {
        throw "No se pudo consultar el puerto local de CDP ($port). $($_.Exception.GetBaseException().Message)"
    }
    $target = $targets | Where-Object { $_.type -eq 'page' } | Select-Object -First 1
    if (-not $target.webSocketDebuggerUrl) { throw 'No se encontro una pestana de depuracion.' }
    $connect = [Threading.CancellationTokenSource]::new(10000)
    try {
        $null = $socket.ConnectAsync([uri]$target.webSocketDebuggerUrl, $connect.Token).GetAwaiter().GetResult()
    } catch {
        $cause = $_.Exception.GetBaseException().Message
        throw "No se pudo conectar a CDP en $($target.webSocketDebuggerUrl). $cause"
    } finally {
        $connect.Dispose()
    }
    $null = Invoke-CdpCommand $socket 'Page.enable'

    foreach ($capture in $captures) {
        $width = if ($capture.Element) { 1100 } else { 1280 }
        $url = $base + '?' + $capture.Query
        # Un documento intermedio evita leer el estado listo de la captura anterior.
        $null = Invoke-CdpCommand $socket 'Page.navigate' @{ url = 'about:blank' }
        $viewport = @{
            width = $width; height = 900; deviceScaleFactor = 2; mobile = $false
        }
        $null = Invoke-CdpCommand $socket 'Emulation.setDeviceMetricsOverride' $viewport
        $navigation = Invoke-CdpCommand $socket 'Page.navigate' @{ url = $url }
        if ($navigation.errorText) { throw "No se pudo abrir $url ($($navigation.errorText))." }

        $deadline = [DateTime]::UtcNow.AddSeconds(20)
        do {
            try {
                $status = Invoke-CdpExpression $socket @'
(() => {
  const engine = document.querySelector('#estado-motor');
  return { url: location.href, loaded: document.readyState === 'complete',
    ready: engine?.classList.contains('ok'), failed: engine?.classList.contains('mal'),
    message: document.querySelector('#error-entrada')?.textContent.trim() || engine?.textContent.trim() };
})()
'@
            } catch {
                # El contexto puede desaparecer mientras se sustituye el documento.
                if ($_.Exception.Message -notmatch 'context|navigat') { throw }
                $status = $null
            }
            if ($status.url -eq $url) {
                if ($status.failed) { throw "El motor no esta listo en $url. $($status.message)" }
                if ($status.loaded -and $status.ready) { break }
            }
            Start-Sleep -Milliseconds 150
        } while ([DateTime]::UtcNow -lt $deadline)
        if ($status.url -ne $url -or -not ($status.loaded -and $status.ready)) {
            throw "El motor no quedo listo en 20 segundos en $url. $($status.message)"
        }

        # En los recortes se adapta solo la presentacion de la pagina abierta.
        # El relleno separa el contenido del borde y la lista muestra todos sus eventos.
        $waitForPaint = 'document.fonts.ready.then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(true)))))'
        if ($capture.Element) {
            $null = Invoke-CdpExpression $socket @'
(() => {
  const style = document.createElement('style');
  style.textContent = `
    html, body { overflow: hidden; }
    .decision { padding: 16px; border-top: 0; }
    .decision #microacciones { max-height: none; }
    .decision ~ *, #vista-paso ~ *, footer { display: none; }
  `;
  document.head.append(style);
  window.scrollTo(0, 0);
})()
'@
            $null = Invoke-CdpExpression $socket $waitForPaint
            $requiredHeight = Invoke-CdpExpression $socket "Math.ceil(document.querySelector('.decision').getBoundingClientRect().bottom + scrollY)"
            $viewport.height = [int][Math]::Max($viewport.height, $requiredHeight)
            $null = Invoke-CdpCommand $socket 'Emulation.setDeviceMetricsOverride' $viewport
            $null = Invoke-CdpExpression $socket $waitForPaint

            # El recorte definitivo cabe en la ventana y CDP no necesita ampliarla.
            $bounds = Invoke-CdpExpression $socket @'
(() => {
  const section = document.querySelector('.decision');
  const list = section.querySelector('#microacciones');
  if (list.scrollHeight > list.clientHeight || list.scrollWidth > list.clientWidth)
    throw new Error('La lista de microacciones desborda el recorte.');
  const box = section.getBoundingClientRect();
  if (box.left < 0 || box.top < 0 || box.right > innerWidth || box.bottom > innerHeight)
    throw new Error('La seccion de decision no cabe en la ventana de captura.');
  return { x: box.left + scrollX, y: box.top + scrollY,
    right: box.right + scrollX, bottom: box.bottom + scrollY };
})()
'@
        } else {
            $null = Invoke-CdpExpression $socket $waitForPaint
            $metrics = Invoke-CdpCommand $socket 'Page.getLayoutMetrics'
            $bounds = @{ x = 0; y = 0; right = $width; bottom = $metrics.cssContentSize.height }
        }
        $x = [Math]::Floor($bounds.x)
        $y = [Math]::Floor($bounds.y)
        $clip = @{ x = $x; y = $y; width = [Math]::Ceiling($bounds.right) - $x
            height = [Math]::Ceiling($bounds.bottom) - $y; scale = 1 }
        $png = Invoke-CdpCommand $socket 'Page.captureScreenshot' @{
            format = 'png'; fromSurface = $true; captureBeyondViewport = (-not $capture.Element); clip = $clip
        }
        $destination = Join-Path $output $capture.File
        [IO.File]::WriteAllBytes($destination, [Convert]::FromBase64String($png.data))
        Write-Output $destination
    }
} finally {
    if ($socket.State -eq [Net.WebSockets.WebSocketState]::Open) {
        try { $null = Invoke-CdpCommand $socket 'Browser.close' }
        catch { Write-Verbose $_.Exception.Message }
    }
    $socket.Dispose()
    if ($process) {
        try {
            if (-not $process.WaitForExit(5000)) { $process.Kill(); $null = $process.WaitForExit(5000) }
        } finally {
            $process.Dispose()
        }
    }

    # El borrado solo acepta el perfil asignado por esta ejecucion bajo TEMP.
    if (Test-Path -LiteralPath $profile) {
        $resolved = (Resolve-Path -LiteralPath $profile).ProviderPath
        if ($resolved -ne $profile -or [IO.Path]::GetDirectoryName($resolved) -ne $temporaryRoot.TrimEnd('\')) {
            throw "Ruta inesperada para el perfil temporal: $resolved"
        }
        for ($attempt = 1; $attempt -le 10; $attempt++) {
            try { Remove-Item -LiteralPath $resolved -Recurse -Force; break }
            catch {
                if ($attempt -eq 10) { throw }
                Start-Sleep -Milliseconds 250
            }
        }
    }
}
