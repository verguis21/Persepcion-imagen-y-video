param(
    [string]$PanelDir = (Join-Path $PSScriptRoot '.demo_local/Video-G-G-modelo-v5'),
    [string]$Python,
    [int]$Puerto = 5087,
    [string]$Camara = 'Cámara 1',
    [string]$Ubicacion = 'Escalera 1'
)

$ErrorActionPreference = 'Stop'
$panel = (Resolve-Path -LiteralPath $PanelDir).Path
if (!$Python) { $Python = Join-Path $panel '.venv/Scripts/python.exe' }
$Python = (Resolve-Path -LiteralPath $Python).Path
$local = (New-Item -ItemType Directory -Force (Join-Path $PSScriptRoot '.alertas-local')).FullName
$config = Join-Path $local 'acceso_render.json'
if (!(Test-Path -LiteralPath $config -PathType Leaf)) { throw 'Falta acceso_render.json en .alertas-local.' }
if (!(Test-Path -LiteralPath (Join-Path $panel 'backend/__main__.py'))) { throw 'La carpeta no contiene el panel de Video.' }
if (Get-NetTCPConnection -LocalPort $Puerto -State Listen -ErrorAction SilentlyContinue) { throw "Ya hay un proceso en el puerto $Puerto. Elige otro puerto." }

Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'integracion/puente_alertas.py') -Destination $panel
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'integracion/modulos/imagen/clips.py') -Destination (Join-Path $panel 'modulos/imagen/clips.py')
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'integracion/modulos/imagen/static/revision.js') -Destination (Join-Path $panel 'modulos/imagen/static/revision.js')
$env:ALERTAS_COLA_LOCAL = Join-Path $local "puente-$Puerto.sqlite3"
$env:ALERTAS_CAMARA = $Camara
$env:ALERTAS_UBICACION = $Ubicacion
$env:TMP = (New-Item -ItemType Directory -Force (Join-Path $local 'tmp')).FullName
$env:TEMP = $env:TMP
$env:YOLO_AUTOINSTALL = 'false'
$extra = Join-Path $panel '.dependencia_prueba_imagen'
if (Test-Path -LiteralPath $extra -PathType Container) {
    $env:PYTHONPATH = if ($env:PYTHONPATH) { "$extra;$env:PYTHONPATH" } else { $extra }
}

$video = Start-Process -FilePath $Python -WorkingDirectory $panel -WindowStyle Hidden -PassThru `
    -ArgumentList '-m','backend','--host','127.0.0.1','--port',"$Puerto",'--device','cpu','--no-audio','--no-sr' `
    -RedirectStandardOutput (Join-Path $local "video-$Puerto.out") -RedirectStandardError (Join-Path $local "video-$Puerto.err")
$puente = Start-Process -FilePath $Python -WorkingDirectory $panel -WindowStyle Hidden -PassThru `
    -ArgumentList '-m','puente_alertas','--panel',"http://127.0.0.1:$Puerto",'--cola',('"' + $env:ALERTAS_COLA_LOCAL + '"'),
        '--credenciales',('"' + $config + '"'),'--camara',('"' + $Camara + '"'),'--ubicacion',('"' + $Ubicacion + '"') `
    -RedirectStandardOutput (Join-Path $local "puente-$Puerto.out") -RedirectStandardError (Join-Path $local "puente-$Puerto.err")
[pscustomobject]@{Panel="http://127.0.0.1:$Puerto/"; VideoPID=$video.Id; PuentePID=$puente.Id}
