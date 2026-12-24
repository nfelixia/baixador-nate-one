"""Testa o programa instalado em um Mac: downloads, preview, cancelar, atualizar e fechar sozinho."""
import http.server, json, os, platform, subprocess, sys, tempfile, threading, time, urllib.request as u

class Lento(http.server.BaseHTTPRequestHandler):
    """Vídeo falso de 50 MB que chega devagar, para dar tempo de cancelar."""
    def do_HEAD(self):
        self.send_response(200); self.send_header("Content-Type", "video/mp4"); self.send_header("Content-Length", str(50 << 20)); self.end_headers()
    def do_GET(self):
        self.do_HEAD()
        try:
            for _ in range(500): self.wfile.write(b"\0" * (100 << 10)); time.sleep(.1)
        except OSError: pass
    def log_message(self, *a): pass
lento = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Lento); lento.daemon_threads = True
threading.Thread(target=lento.serve_forever, daemon=True).start()
R = "/Applications/Downloads da Mari.app/Contents/Resources"
PY = f"{R}/python-{platform.machine()}/bin/python3.12"
D, OUT = tempfile.mkdtemp(), tempfile.mkdtemp()
json.dump({"pasta": OUT}, open(D + "/ajustes.json", "w"))
env = {"HOME": os.environ["HOME"], "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "BAIXADOR_DADOS": D, "PYTHONDONTWRITEBYTECODE": "1"}
srv = subprocess.Popen([PY, "-s", R + "/app/servidor.py"], env=env, stdout=subprocess.PIPE, text=True)
B, T = srv.stdout.readline().split()[1].split("/#")
ruins = []
def ok(n, c, x=""):
    print(("OK    " if c else "FALHA ") + n, x, flush=True)
    if not c: ruins.append(n)
def p(r, d={}, to=280): return json.load(u.urlopen(u.Request(f"{B}/api/{r}", json.dumps(d).encode(), {"X-Token": T}), timeout=to))
def est(): return json.loads(u.urlopen(f"{B}/api/eventos?t={T}", timeout=10).readline()[6:])
def esperar(s=150):
    t = time.time()
    while time.time() - t < s:
        I = est()["itens"]
        if not any(i["estado"] in ("fila", "baixando", "convertendo") for i in I): break
        time.sleep(1)
    return I
def faixas(f): return subprocess.run([R + "/bin/ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0", f], capture_output=True, text=True).stdout.split()
jan = u.urlopen(f"{B}/api/eventos?t={T}")
S = "https://media.w3.org/2010/05/sintel/trailer.mp4"
ok("nome", "<title>Downloads da Mari<" in u.urlopen(B).read().decode())
ok("so mac", est()["mac"], est()["motor"])
a = p("analisar", {"url": S}); ok("preview", a.get("video") and a.get("tocar"), a.get("erro", ""))
x = u.urlopen(u.Request(f"{B}/api/tocar?t={T}&id={a['tocar']['id']}", headers={"Range": "bytes=0-999"})); ok("tocar", x.status == 206 and len(x.read()) == 1000)
p("baixar", {"url": S, "tipo": "video"})
for f in ("mp3", "m4a", "wav"): p("ajustes", {"audio": f}); p("baixar", {"url": S, "tipo": "audio"})
for i in esperar():
    q = faixas(i.get("arquivo", "")); ok("baixar " + i["formato"], i["estado"] == "pronto" and q, f"{i['erro']} {q}")
n = sorted(f.rsplit(".", 1)[1] for f in os.listdir(OUT)); ok("música não apaga o vídeo", n == ["m4a", "mp3", "mp4", "wav"], n)
p("baixar", {"url": "https://example.com/"}); I = esperar(); ok("erro traduzido", I[0]["erro"] == "Site ou link não suportado", I[0]["erro"])
p("baixar", {"url": f"http://127.0.0.1:{lento.server_address[1]}/lento.mp4", "tipo": "video"})
for _ in range(60):
    i = est()["itens"][0]
    if i["estado"] == "baixando" and i["pct"] > 0: break
    time.sleep(.5)
p("acao", {"acao": "remover", "id": i["id"]}); time.sleep(3)
vivos = subprocess.run(["pgrep", "-f", "yt_dlp"], capture_output=True, text=True).stdout.split()
ok("cancelar", i["pct"] > 0 and not vivos and not os.listdir(D + "/tmp"), f"{i['estado']} {i['pct']}% {i['erro']} {vivos}")
try: p("ajustes", {}) and u.urlopen(u.Request(B + "/api/ajustes", b"{}", {"X-Token": "x"})); ok("acesso sem senha", False)
except u.HTTPError as e: ok("acesso sem senha recusado", e.code == 403)
r = p("atualizar"); ok("atualizar motor", "ok" in r and os.path.isdir(D + "/motor/yt_dlp"), r)
a = p("analisar", {"url": S}); ok("motor atualizado funciona", a.get("titulo"), a.get("erro", ""))
# sites que costumam recusar servidores na nuvem: só informa
for l in ("https://www.youtube.com/watch?v=jNQXAC9IVRw", "https://soundcloud.com/forss/flickermood"):
    a = p("analisar", {"url": l}); print("INFO ", l, a.get("titulo") or a.get("erro"), a.get("altura"), flush=True)
jan.close(); t = time.time()
while srv.poll() is None and time.time() - t < 30: time.sleep(.5)
ok("fecha sozinho", srv.poll() is not None)
print("RESULTADO:", "tudo certo" if not ruins else ruins); sys.exit(bool(ruins))
