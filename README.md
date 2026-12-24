# Baixador NATE ONE

Baixa vídeos e músicas a partir de um link, com preview antes de baixar. Roda no seu computador, sem conta e sem anúncio.

![Tela principal](docs/tela-mari.png)

- Vídeo em MP4 até 4K, com 1080p em H.264 para edição
- Música em MP3, M4A ou WAV, com capa e artista
- Playlists, fila, biblioteca com busca, tema escuro e claro
- YouTube, SoundCloud e os outros sites aceitos pelo [yt-dlp](https://github.com/yt-dlp/yt-dlp)

## Mac: Downloads da Mari

A versão para Mac tem instalador e já vem com tudo dentro. Funciona em chip M e Intel, do macOS 12 em diante.

**[Baixar o instalador](../../releases/latest)** · [Passo a passo](docs/TUTORIAL-MARI.md)

## Windows

Precisa de Python 3.12, ffmpeg e Node. Em um PowerShell:

```powershell
winget install Python.Python.3.12 Gyan.FFmpeg OpenJS.NodeJS.LTS
```

Abra um PowerShell novo na pasta do projeto e monte o programa:

```powershell
powershell -ExecutionPolicy Bypass -File montar-windows.ps1
```

Depois é só abrir `Baixador NATE ONE.exe`.

## Como funciona

| Parte | O que faz |
|---|---|
| `app/servidor.py` | Servidor local, só em 127.0.0.1 e com senha por sessão. Comanda o yt-dlp |
| `app/web/` | As telas, em HTML, CSS e JavaScript puros |
| `app/lancador/` | O `.exe` que abre tudo no Windows |
| `mac/` | Janela nativa em Swift, instalador `.pkg` e testes |

O instalador de Mac é gerado e testado em Macs do GitHub Actions a cada envio. Para mudar o nome do programa, crie `app/marca.txt` com o nome (no Mac, edite `mac/marca.txt`).

## Limites

Serviços com proteção contra cópia (DRM), como Netflix e Spotify, não funcionam. Baixe só o que for seu ou o que você tiver permissão para usar, respeitando os termos de cada site.

## Licença

[MIT](LICENSE). Os componentes de terceiros têm as suas próprias licenças: [lista](mac/LICENCAS.txt).
