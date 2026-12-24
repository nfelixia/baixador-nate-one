"""Baixador NATE ONE: servidor local (só neste computador) que comanda o yt-dlp."""
import ctypes, html, json, os, queue, re, secrets, shutil, signal, subprocess, sys, threading, time
import urllib.request, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

AQUI = Path(__file__).resolve().parent
MAC = sys.platform == "darwin"
# marca.txt (opcional) personaliza o nome desta cópia
NOME = (AQUI / "marca.txt").read_text("utf-8").strip() if (AQUI / "marca.txt").exists() else ""
WEB, MOTOR_FIXO = AQUI / "web", AQUI / "motor"
# no Mac o programa fica em Aplicativos (somente leitura); dados e motor atualizado moram na pasta da pessoa
DADOS = Path(os.environ.get("BAIXADOR_DADOS") or Path.home() / "Library/Application Support" / (NOME or "Baixador NATE ONE")) if MAC else AQUI / "dados"
MOTOR = DADOS / "motor" if MAC else MOTOR_FIXO
TMP = DADOS / "tmp"
DADOS.mkdir(parents=True, exist_ok=True)
OCULTO = {} if MAC else {"creationflags": 0x08000000}
PY = sys.executable if MAC else str(Path(sys.executable).with_name("python.exe"))
TOKEN = secrets.token_urlsafe(24)
SIMULTANEOS = 2
trava = threading.RLock()


def pasta_downloads():
    if MAC:
        return str(Path.home() / "Downloads")
    try:
        class GUID(ctypes.Structure):
            _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]
        g = GUID(0x374DE290, 0x123F, 0x4565, (ctypes.c_ubyte * 8)(0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B))
        p = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0:
            return p.value
    except Exception:
        pass
    return str(Path.home() / "Downloads")


def ler(nome, padrao):
    try:
        return json.loads((DADOS / nome).read_text("utf-8"))
    except Exception:
        return padrao


def gravar(nome, valor):
    t = DADOS / (nome + ".tmp")
    t.write_text(json.dumps(valor, ensure_ascii=False, indent=1), "utf-8")
    os.replace(t, DADOS / nome)


ajustes = {"pasta": pasta_downloads(), "audio": "mp3", "capa": True, "firefox": False, "tema": "dark"}
ajustes.update({k: v for k, v in ler("ajustes.json", {}).items() if k in ajustes})
itens = ler("biblioteca.json", [])
for i in itens:
    if i["estado"] in ("fila", "baixando", "convertendo"):
        i.update(estado="erro", erro="Interrompido ao fechar")
processos, cancelados, previas = {}, set(), {}
fila = queue.Queue()
versao = 0
mudou = threading.Condition(trava)
clientes, ultimo_cliente = 0, time.time()
atualizando = False


def avisar(salvar=False):
    global versao
    with trava:
        versao += 1
        if salvar:
            gravar("biblioteca.json", itens[:500])
        mudou.notify_all()


# ---------------------------------------------------------------- motor
def versao_em(pasta):
    try:
        return re.search(r"__version__ = '([^']+)'", (pasta / "yt_dlp" / "version.py").read_text("utf-8")).group(1)
    except Exception:
        return ""


def motor_atual():
    num = lambda p: [int(x) for x in re.findall(r"\d+", versao_em(p))]
    return max((MOTOR, MOTOR_FIXO), key=num)


def ambiente():
    e = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1", PYTHONDONTWRITEBYTECODE="1")
    m = motor_atual()
    if (m / "yt_dlp").is_dir():
        e["PYTHONPATH"] = str(m)
    return e


def base():
    a = [PY, "-m", "yt_dlp", "--ignore-config", "--no-colors", "--socket-timeout", "20"]
    bin_ = AQUI.parent / "bin"
    if MAC and (bin_ / "deno").exists():
        a += ["--js-runtimes", "deno:" + str(bin_ / "deno")]
    elif shutil.which("node"):
        a += ["--js-runtimes", "node"]
    ff = str(bin_ / "ffmpeg") if MAC and (bin_ / "ffmpeg").exists() else shutil.which("ffmpeg")
    if ff:
        a += ["--ffmpeg-location", ff]
    if ajustes["firefox"]:
        a += ["--cookies-from-browser", "firefox"]
    return a


def abrir(args):
    return subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                            env=ambiente(), start_new_session=MAC, encoding="utf-8", errors="replace", **OCULTO)


def matar(p):
    if MAC:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        return
    subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, **OCULTO)


ERROS = [
    (r"DRM", "Protegido contra cópia (DRM)"),
    (r"Unsupported URL", "Site ou link não suportado"),
    (r"confirm you.re not a bot", "O site pediu login. Ligue o Firefox em Ajustes"),
    (r"private", "Conteúdo privado"),
    (r"confirm your age|age.restricted", "Restrito por idade. Pede login"),
    (r"log ?in|sign in|cookies|registered users|authentication", "Pede login. Veja em Ajustes"),
    (r"not available in your country|geo.?restrict", "Bloqueado no seu país"),
    (r"unavailable|removed|does not exist|404|not found", "Não encontrado ou removido"),
    (r"429|rate.?limit", "Muitos pedidos. Espere um pouco"),
    (r"403|Forbidden", "O site recusou. Atualize o motor"),
    (r"getaddrinfo|timed out|resolve|Connection|unreachable", "Sem conexão com o site"),
    (r"No space left", "Disco cheio"),
    (r"ffmpeg|ffprobe|Postprocessing", "Falha ao converter"),
    (r"No video|no media|no formats|Requested format", "Nenhum vídeo ou áudio nesse link"),
]


def traduzir(txt):
    linhas = [l for l in txt.splitlines() if l.startswith("ERROR")]
    alvo = linhas[-1] if linhas else txt[-400:]
    for r, t in ERROS:
        if re.search(r, alvo, re.I):
            return t
    return "Não deu certo. Atualize o motor em Ajustes"


def link_ok(u):
    p = urlparse(u)
    return p.scheme in ("http", "https") and bool(p.hostname) and len(u) < 4000


def lado(f):
    w, h = f.get("width"), f.get("height")
    return min(w, h) if w and h else (h or 0)


def tamanhos(d):
    fs = [f for f in d.get("formats") or [] if f.get("format_id")]
    tem = lambda f, k: f.get(k) not in (None, "none")
    tam = lambda f: f.get("filesize") or f.get("filesize_approx") or 0
    aud = [f for f in fs if tem(f, "acodec") and not tem(f, "vcodec")]
    a = max((tam(f) for f in aud if (f.get("acodec") or "").startswith("mp4a")), default=0) or max(map(tam, aud), default=0)
    r = {}
    for nome, lim in (("melhor", 99999), ("1080", 1080), ("720", 720), ("480", 480)):
        v = [f for f in fs if tem(f, "vcodec") and 0 < lado(f) <= lim]
        if not v:
            continue
        m = max(v, key=lambda f: (lado(f), f.get("fps") or 0, str(f["vcodec"]).startswith("avc"), tam(f)))
        if tam(m):
            r[nome] = int(tam(m) + (0 if tem(m, "acodec") else a))
    return r


def analisar(url):
    p = abrir(base() + ["-J", "--no-playlist", "-I", "1", "--", url])
    try:
        out, err = p.communicate(timeout=60)
    except subprocess.TimeoutExpired:
        matar(p)
        return {"erro": "O site demorou demais para responder"}
    try:
        d = json.loads(out)
    except Exception:
        d = None
    if not d:
        return {"erro": traduzir(err)}
    lista = d.get("_type") == "playlist"
    total, nome_lista = d.get("playlist_count"), d.get("title")
    if lista:
        ent = [e for e in d.get("entries") or [] if e]
        if not ent:
            return {"erro": traduzir(err) if "ERROR" in err else "Nenhum vídeo ou áudio nesse link"}
        d = ent[0]
    fs = d.get("formats") or []
    tem_video = any(f.get("vcodec") != "none" and (f.get("vcodec") or f.get("height") or f.get("ext") not in ("mp3", "m4a", "ogg", "opus", "wav", "flac", "aac")) for f in fs)
    capa = d.get("thumbnail") or ""
    r = {"titulo": d.get("title") or "Sem título", "site": d.get("extractor_key") or "", "autor": d.get("uploader") or d.get("channel") or "",
         "duracao": d.get("duration"), "capa": capa if capa.startswith("http") else "", "altura": max(map(lado, fs), default=0),
         "tamanhos": tamanhos(d), "video": tem_video, "aovivo": bool(d.get("is_live")),
         "lista": {"total": total, "nome": nome_lista} if lista and (total or 0) > 1 else None, "tocar": None}
    if r["site"] == "Youtube":
        r["tocar"] = {"tipo": "youtube", "id": d["id"]}
    else:
        ok = [f for f in fs if f.get("protocol") in ("http", "https") and f.get("ext") in ("mp4", "webm", "mp3", "m4a")
              and str(f.get("url", "")).startswith("http")]
        mudo = lambda f: f.get("acodec") == "none"
        com = [f for f in ok if not mudo(f) and (f.get("vcodec") != "none" or not tem_video)]
        if com:
            f = min(com, key=lambda f: (abs((lado(f) or 480) - 480), f.get("tbr") or 0))
            k = uuid.uuid4().hex
            with trava:
                previas[k] = (f["url"], f.get("http_headers") or {}, f.get("cookies"))
                while len(previas) > 20:
                    previas.pop(next(iter(previas)))
            r["tocar"] = {"tipo": "video" if tem_video else "audio", "id": k}
    return r


def argumentos(it, tmp):
    a = base() + ["--newline", "--progress", "--no-simulate", "--no-quiet", "--windows-filenames", "--retries", "5", "--fragment-retries", "5",
                  "--concurrent-fragments", "4", "-P", "home:" + (it["pasta"] if it["tipo"] == "video" else str(tmp / "pronto")), "-P", "temp:" + str(tmp),
                  "--progress-template", "download:@@P%(progress.{status,downloaded_bytes,total_bytes,total_bytes_estimate,speed,eta,fragment_index,fragment_count})j@@%(info.vcodec)s@@%(info.acodec)s",
                  "--print", "before_dl:@@I%(.{title,thumbnail,duration,extractor_key,width,height,playlist_index,n_entries,playlist_title})j",
                  "--print", "after_move:@@F%(filepath)j"]
    a += ["--yes-playlist", "--ignore-errors"] if it["lista"] else ["--no-playlist", "-I", "1"]
    if it["tipo"] == "video":
        q = it["qualidade"]
        a += ["-f", "bv*+ba/b", "-S", ("res" if q == "melhor" else "res:" + q) + ",fps,vcodec:h264,acodec:aac",
              "--merge-output-format", "mp4", "--remux-video", "mp4", "-o", "%(title).140B%(height& {}p|)s [%(id)s].%(ext)s"]
    else:
        fmt = it["formato"].lower()
        a += ["-f", "ba/b", "-x", "--audio-format", fmt, "--audio-quality", "0", "-o", "%(title).150B [%(id)s].%(ext)s"]
        if it["capa_dentro"]:
            a += ["--embed-metadata"]
            if fmt != "wav":
                a += ["--embed-thumbnail", "--convert-thumbnails", "jpg"]
    return a + ["--", it["url"]]


def baixar(it):
    tmp = TMP / it["id"]
    tmp.mkdir(parents=True, exist_ok=True)
    try:
        Path(it["pasta"]).mkdir(parents=True, exist_ok=True)
        with trava:
            if it["id"] in cancelados:
                return
            p = processos[it["id"]] = abrir(argumentos(it, tmp))
            it.update(estado="baixando", pct=0)
        avisar(True)
        erros = []
        t = threading.Thread(target=lambda: erros.extend(p.stderr), daemon=True)
        t.start()
        ultimo, teve_video, nome_lista = 0, False, None
        for linha in p.stdout:
            linha = linha.rstrip("\n")
            if linha.startswith("@@P"):
                corpo, vc, ac = linha[3:].rsplit("@@", 2)
                try:
                    g = json.loads(corpo)
                except ValueError:
                    continue
                tot = g.get("total_bytes") or g.get("total_bytes_estimate")
                pc = (g.get("downloaded_bytes") or 0) / tot if tot else (g.get("fragment_index") or 0) / (g.get("fragment_count") or 1)
                pc = min(pc, 1)
                if it["tipo"] == "video" and ac == "none":
                    teve_video, pc = True, pc * .92
                elif it["tipo"] == "video" and vc == "none" and teve_video:
                    pc = .92 + pc * .08
                n = it.get("n") or 1
                pc = ((it.get("i") or 1) - 1 + pc) / n
                it.update(estado="baixando", pct=max(it["pct"], round(pc * 100, 1)), vel=g.get("speed"), eta=g.get("eta"))
                if time.time() - ultimo > .3:
                    ultimo = time.time()
                    avisar()
            elif linha.startswith("@@I"):
                d = json.loads(linha[3:])
                teve_video = False
                capa = d.get("thumbnail") or ""
                it.update(titulo=d.get("title") or it["titulo"], site=d.get("extractor_key") or it["site"], duracao=d.get("duration"),
                          capa=capa if capa.startswith("http") else it["capa"])
                if it["tipo"] == "video":
                    it["altura"] = lado(d)
                if it["lista"]:
                    it.update(i=d.get("playlist_index") or 1, n=d.get("n_entries") or 1)
                    nome_lista = d.get("playlist_title")
                avisar()
            elif linha.startswith("@@F"):
                arq = json.loads(linha[3:])
                if it["tipo"] != "video":  # extraída à parte: na pasta, o yt-dlp reaproveitaria e apagaria um arquivo já baixado
                    arq = shutil.move(arq, os.path.join(it["pasta"], os.path.basename(arq)))
                it["arquivo"] = arq
                it["qtd"] = it.get("qtd", 0) + 1
            elif re.match(r"\[(Merger|ExtractAudio|VideoRemuxer|EmbedThumbnail|Metadata)\]", linha):
                it.update(estado="convertendo", vel=None, eta=None)
                avisar()
        p.wait()
        t.join(3)
        txt = "".join(erros)
        if it["id"] in cancelados:
            return
        if it.get("arquivo") and os.path.exists(it["arquivo"]) and (p.returncode == 0 or it["lista"]):
            falhas = txt.count("ERROR:") if it["lista"] else 0
            it.update(estado="pronto", pct=100, tamanho=os.path.getsize(it["arquivo"]), erro="", falhas=falhas)
            if nome_lista and it.get("qtd", 0) > 1:
                it.update(titulo=nome_lista, duracao=None)
        else:
            (DADOS / "ultimo-erro.txt").write_text(it["url"] + "\n" + txt[-6000:], "utf-8")
            it.update(estado="erro", erro=traduzir(txt))
    except Exception as e:
        it.update(estado="erro", erro="Não consegui gravar na pasta" if isinstance(e, OSError) else "Erro inesperado")
    finally:
        with trava:
            processos.pop(it["id"], None)
            if it["id"] in cancelados:
                cancelados.discard(it["id"])
                if it in itens:
                    itens.remove(it)
        it.update(vel=None, eta=None)
        shutil.rmtree(tmp, ignore_errors=True)
        avisar(True)


def operario():
    while True:
        it = fila.get()
        if it["id"] in cancelados or it not in itens:
            cancelados.discard(it["id"])
            continue
        baixar(it)


def novo(d):
    urls = [u for u in str(d.get("url", "")).split() if link_ok(u)][:50]
    if not urls:
        return {"erro": "Cole um link que comece com http"}
    tipo = "audio" if d.get("tipo") == "audio" else "video"
    q = d.get("qualidade") if d.get("qualidade") in ("1080", "720", "480") else "melhor"
    pv = d.get("previa") if len(urls) == 1 and isinstance(d.get("previa"), dict) else {}
    with trava:
        for u in urls:
            it = {"id": uuid.uuid4().hex, "url": u, "tipo": tipo, "qualidade": q, "formato": "MP4" if tipo == "video" else ajustes["audio"].upper(),
                  "lista": bool(d.get("lista")), "capa_dentro": ajustes["capa"], "pasta": ajustes["pasta"], "estado": "fila", "pct": 0, "erro": "",
                  "titulo": str(pv.get("titulo") or u)[:300], "site": str(pv.get("site") or urlparse(u).hostname), "duracao": pv.get("duracao"),
                  "capa": str(pv.get("capa") or ""), "quando": int(time.time())}
            itens.insert(0, it)
            fila.put(it)
    avisar(True)
    return {"ok": len(urls)}


def acao(d):
    it = next((i for i in itens if i["id"] == d.get("id")), None)
    if not it:
        return {"erro": "Esse item não está mais na lista"}
    o = d.get("acao")
    if o in ("abrir", "mostrar"):
        arq = it.get("arquivo")
        if not arq or not os.path.exists(arq):
            return {"erro": "O arquivo foi movido ou apagado"}
        if MAC:
            subprocess.run(["open", arq] if o == "abrir" else ["open", "-R", arq])
        elif o == "abrir":
            os.startfile(arq)
        else:
            subprocess.Popen('explorer /select,"%s"' % os.path.normpath(arq))
    elif o == "remover":
        with trava:
            if it["estado"] in ("fila", "baixando", "convertendo"):
                cancelados.add(it["id"])
                p = processos.get(it["id"])
                if p:
                    threading.Thread(target=matar, args=(p,), daemon=True).start()
                else:
                    itens.remove(it)
            else:
                itens.remove(it)
        avisar(True)
    elif o == "repetir" and it["estado"] == "erro":
        for k in ("arquivo", "i", "n", "qtd"):
            it.pop(k, None)
        it.update(estado="fila", pct=0, erro="", pasta=ajustes["pasta"])
        fila.put(it)
        avisar(True)
    return {"ok": 1}


def ajustar(d):
    if d.get("audio") in ("mp3", "m4a", "wav"):
        ajustes["audio"] = d["audio"]
    if d.get("tema") in ("dark", "light"):
        ajustes["tema"] = d["tema"]
    for k in ("capa", "firefox"):
        if isinstance(d.get(k), bool):
            ajustes[k] = d[k]
    gravar("ajustes.json", ajustes)
    avisar()
    return {"ok": 1}


def escolher_pasta(_):
    if MAC:
        cod = ('on run a\nactivate\nreturn POSIX path of (choose folder with prompt "Pasta dos downloads" default location (POSIX file (item 1 of a)))\nend run')
        ini = ajustes["pasta"] if os.path.isdir(ajustes["pasta"]) else str(Path.home())
        r = subprocess.run(["osascript", "-e", cod, ini], capture_output=True, encoding="utf-8")
        return guardar_pasta(r.stdout.strip())
    cod = ("import sys,tkinter as t;from tkinter import filedialog as f;r=t.Tk();r.withdraw();r.attributes('-topmost',1);"
           "print(f.askdirectory(parent=r,initialdir=sys.argv[1],title='Pasta dos downloads'))")
    r = subprocess.run([PY, "-c", cod, ajustes["pasta"]], capture_output=True, encoding="utf-8", env=ambiente(), **OCULTO)
    return guardar_pasta(r.stdout.strip())


def guardar_pasta(p):
    if p and os.path.isdir(p):
        ajustes["pasta"] = os.path.normpath(p)
        gravar("ajustes.json", ajustes)
        avisar()
        return {"ok": 1}
    return {}


def versao_motor():
    return versao_em(motor_atual())


def atualizar(_):
    global atualizando
    with trava:
        if atualizando:
            return {"erro": "Já está atualizando"}
        if processos or not fila.empty():
            return {"erro": "Espere os downloads terminarem"}
        atualizando = True
    novo_, velho = MOTOR.with_name("motor-novo"), MOTOR.with_name("motor-velho")
    try:
        for x in (novo_, velho):
            shutil.rmtree(x, ignore_errors=True)
        r = subprocess.run([PY, "-m", "pip", "install", "--disable-pip-version-check", "--no-compile", "--target", str(novo_), "yt-dlp[default]"],
                           capture_output=True, timeout=300, **OCULTO)
        if r.returncode or not (novo_ / "yt_dlp").is_dir():
            return {"erro": "Não consegui atualizar. Confira a internet"}
        antes = versao_motor()
        if MOTOR.exists():
            MOTOR.rename(velho)
        try:
            novo_.rename(MOTOR)
        except OSError:
            if velho.exists() and not MOTOR.exists():
                velho.rename(MOTOR)
            raise
        shutil.rmtree(velho, ignore_errors=True)
        return {"ok": "O motor já estava na última versão" if antes == versao_motor() else "Motor atualizado"}
    except Exception:
        return {"erro": "Não consegui atualizar. Tente de novo"}
    finally:
        atualizando = False
        avisar()


def abrir_pasta(_):
    os.makedirs(ajustes["pasta"], exist_ok=True)
    subprocess.run(["open", ajustes["pasta"]]) if MAC else os.startfile(ajustes["pasta"])
    return {"ok": 1}


ROTAS = {"/api/analisar": lambda d: analisar(d["url"]) if link_ok(str(d.get("url", ""))) else {"erro": "Cole um link que comece com http"},
         "/api/baixar": novo, "/api/acao": acao, "/api/ajustes": ajustar, "/api/pasta": escolher_pasta, "/api/abrir-pasta": abrir_pasta,
         "/api/atualizar": atualizar, "/api/janela": lambda d: abrir_janela() or {"ok": 1}}
TIPOS = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".ico": "image/x-icon", ".svg": "image/svg+xml"}
CSP = ("default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' https: http: data:; media-src 'self'; connect-src 'self'; "
       "frame-src https://www.youtube-nocookie.com; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


class Pedido(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def fim(self, cod, corpo=b"", tipo="application/json; charset=utf-8"):
        self.send_response(cod)
        for k, v in (("Content-Type", tipo), ("Content-Length", str(len(corpo))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                     ("Referrer-Policy", "strict-origin-when-cross-origin"), ("Content-Security-Policy", CSP)):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def host_ok(self):
        return self.headers.get("Host") == f"127.0.0.1:{PORTA}"

    def do_GET(self):
        if not self.host_ok():
            return self.fim(403)
        u = urlparse(self.path)
        if u.path.startswith("/api/"):
            if not secrets.compare_digest(parse_qs(u.query).get("t", [""])[0].encode(), TOKEN.encode()):
                return self.fim(403)
            if u.path == "/api/eventos":
                return self.eventos()
            if u.path == "/api/tocar":
                return self.tocar(parse_qs(u.query).get("id", [""])[0])
            return self.fim(404)
        arq = (WEB / (u.path.lstrip("/") or "index.html")).resolve()
        if not arq.is_relative_to(WEB) or not arq.is_file():
            return self.fim(404)
        corpo = arq.read_bytes()
        if NOME and arq.name == "index.html":
            n = html.escape(NOME)
            corpo = (corpo.decode().replace("<title>Baixador NATE ONE<", f"<title>{n}<").replace("<b>NATE ONE</b>", f'<b class="nome">{n}<small>por NATE ONE</small></b>')
                     .replace(">Baixador &nbsp;/", f">{n} &nbsp;/")).encode()
        self.fim(200, corpo, TIPOS.get(arq.suffix, "text/plain; charset=utf-8"))

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        corpo = self.rfile.read(min(n, 200000))
        if not self.host_ok() or not secrets.compare_digest((self.headers.get("X-Token") or "").encode(), TOKEN.encode()):
            return self.fim(403)
        f = ROTAS.get(self.path)
        if not f:
            return self.fim(404)
        try:
            r = f(json.loads(corpo or b"{}"))
        except Exception:
            r = {"erro": "Erro inesperado. Tente de novo"}
        self.fim(200, json.dumps(r, ensure_ascii=False).encode())

    def eventos(self):
        global clientes, ultimo_cliente
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.close_connection = True
        with trava:
            clientes += 1
        visto = -1
        try:
            while True:
                with mudou:
                    if versao == visto:
                        mudou.wait(3)
                    dado = None
                    if versao != visto:
                        visto = versao
                        dado = json.dumps({"itens": itens, "ajustes": ajustes, "motor": versao_motor(), "mac": MAC}, ensure_ascii=False)
                self.wfile.write(f"data: {dado}\n\n".encode() if dado else b": oi\n\n")
                self.wfile.flush()
        except OSError:
            pass
        finally:
            with trava:
                clientes -= 1
                ultimo_cliente = time.time()

    def tocar(self, k):
        alvo = previas.get(k)
        if not alvo:
            return self.fim(404)
        url, cab, cookies = alvo
        cab = {a: b for a, b in cab.items() if a.lower() != "accept-encoding"}
        if cookies:
            pares = re.findall(r"(?:^|; )(?!Domain=|Path=|Expires=|Secure)([^=;\s]+=(?:\"[^\"]*\"|[^;]*))", cookies)
            cab["Cookie"] = "; ".join(pares)
        if self.headers.get("Range"):
            cab["Range"] = self.headers["Range"]
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=cab), timeout=20)
        except Exception:
            return self.fim(502)
        with r:
            self.send_response(r.status)
            for h in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges"):
                if r.headers.get(h):
                    self.send_header(h, r.headers[h])
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            try:
                shutil.copyfileobj(r, self.wfile, 65536)
            except OSError:
                pass


class Servidor(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, *a):
        pass


def abrir_janela():
    url = f"http://127.0.0.1:{PORTA}/#{TOKEN}"
    if MAC or "--sem-janela" in sys.argv:
        return
    for base_ in (os.environ.get("ProgramFiles(x86)", ""), os.environ.get("ProgramFiles", "")):
        for rel in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe"):
            exe = os.path.join(base_, rel)
            if base_ and os.path.exists(exe):
                subprocess.Popen([exe, "--app=" + url, "--user-data-dir=" + str(DADOS / "janela"), "--window-size=1360,920", "--no-first-run",
                                  "--no-default-browser-check", "--disable-sync", "--disable-background-mode"])
                return
    os.startfile(url)


def trazer_janela():
    """Se a janela já existe, só a traz para a frente."""
    w, achadas = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def ver(h, _):
        t, c = ctypes.create_unicode_buffer(200), ctypes.create_unicode_buffer(60)
        w.GetWindowTextW(ctypes.c_void_p(h), t, 200)
        w.GetClassNameW(ctypes.c_void_p(h), c, 60)
        if t.value == "Baixador NATE ONE" and c.value.startswith("Chrome_WidgetWin") and w.IsWindowVisible(ctypes.c_void_p(h)):
            achadas.append(h)
        return True
    w.EnumWindows(ver, None)
    if achadas:
        h = ctypes.c_void_p(achadas[0])
        if w.IsIconic(h):
            w.ShowWindow(h, 9)
        w.SetForegroundWindow(h)
    return bool(achadas)


def ja_aberto():
    s = ler("sessao.json", None)
    if not s:
        return False
    if MAC:
        try:
            r = urllib.request.Request(f"http://127.0.0.1:{int(s['porta'])}/api/ajustes", b"{}", {"X-Token": s["token"]})
            urllib.request.urlopen(r, timeout=3)
        except Exception:
            return False
        print(f"ABRIR http://127.0.0.1:{s['porta']}/#{s['token']}", flush=True)
        return True
    try:
        r = urllib.request.Request(f"http://127.0.0.1:{int(s['porta'])}/api/" + ("ajustes" if trazer_janela() else "janela"), b"{}", {"X-Token": s["token"]})
        return urllib.request.urlopen(r, timeout=3).status == 200
    except Exception:
        return False


if __name__ == "__main__":
    if ja_aberto():
        sys.exit()
    if MAC:
        os.umask(0o077)  # dados (com o token da sessão) só para a própria pessoa
        cert = motor_atual() / "certifi" / "cacert.pem"
        if cert.exists():
            os.environ.setdefault("SSL_CERT_FILE", str(cert))
    shutil.rmtree(TMP, ignore_errors=True)
    srv = Servidor(("127.0.0.1", 0), Pedido)
    PORTA = srv.server_address[1]
    gravar("sessao.json", {"porta": PORTA, "token": TOKEN})
    for _ in range(SIMULTANEOS):
        threading.Thread(target=operario, daemon=True).start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    if MAC:
        print(f"ABRIR http://127.0.0.1:{PORTA}/#{TOKEN}", flush=True)
    abrir_janela()
    ultimo_cliente = time.time() + 40
    # fecha sozinho quando a janela fecha, depois de terminar o que estiver baixando
    while True:
        time.sleep(2)
        with trava:
            ocupado = clientes > 0 or processos or atualizando or any(i["estado"] == "fila" for i in itens)
            if not ocupado and time.time() - ultimo_cliente > 8:
                break
    (DADOS / "sessao.json").unlink(missing_ok=True)
