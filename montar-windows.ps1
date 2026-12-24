# Baixa o motor e cria "Baixador NATE ONE.exe". Precisa de Python 3.12, ffmpeg e Node.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
py -3.12 -m pip install --disable-pip-version-check --no-compile --upgrade --target app\motor "yt-dlp[default]"
if ($LASTEXITCODE) { throw 'Falha ao baixar o motor' }
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /target:winexe /win32icon:app\web\icone.ico /r:System.Windows.Forms.dll "/out:Baixador NATE ONE.exe" app\lancador\Lancador.cs
if ($LASTEXITCODE) { throw 'Falha ao criar o programa' }
'Pronto. Abra "Baixador NATE ONE.exe".'
