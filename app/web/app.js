const $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const T = location.hash.slice(1) || sessionStorage.t || ""; sessionStorage.t = T; history.replaceState(null, "", "/");
const P = {
  baixar: '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>', lib: '<rect x="3.5" y="5" width="17" height="14" rx="3"/><path d="m10.500 9.500 4 2.500-4 2.500Z"/>',
  cog: '<circle cx="12" cy="12" r="3"/><path d="M12 2.8v2.4M12 18.8v2.4M2.8 12h2.4M18.8 12h2.4M5.5 5.5l1.7 1.7M16.8 16.8l1.7 1.7M5.5 18.5l1.7-1.7M16.8 7.2l1.7-1.7"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.700 0l3-3A4 4 0 0 0 13 5.300l-1 1M14 10a4 4 0 0 0-5.700 0l-3 3A4 4 0 0 0 11 18.700l1-1"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>', moon: '<path d="M19.5 14.5A8 8 0 0 1 9.5 4.5a8 8 0 1 0 10 10Z"/>',
  pasta: '<path d="M3.500 7A1.500 1.500 0 0 1 5 5.500h4l2 2.500h8A1.500 1.500 0 0 1 20.500 9.500V17a1.500 1.500 0 0 1-1.500 1.500H5A1.500 1.500 0 0 1 3.500 17Z"/>',
  play: '<path d="m8 5.500 10 6.500-10 6.500Z"/>', x: '<path d="M6 6l12 12M18 6 6 18"/>', copy: '<rect x="8.5" y="8.5" width="11" height="11" rx="2.5"/><path d="M15.5 8.5V6A1.5 1.5 0 0 0 14 4.5H6A1.5 1.5 0 0 0 4.5 6v8A1.5 1.5 0 0 0 6 15.5h2.5"/>',
  search: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>', re: '<path d="M19 12a7 7 0 1 1-2-5M19 4v4h-4"/>', menu: '<path d="M4 7h16M4 12h16M4 17h10"/>', nota: '<path d="M9 18V6l10-2v12"/><circle cx="6.500" cy="18" r="2.500"/><circle cx="16.500" cy="16" r="2.500"/>',
};
const ic = (n) => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">${P[n]}</svg>`;
$$("[data-i]").forEach((e) => { e.innerHTML = ic(e.dataset.i); });
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const api = async (rota, d = {}) => {
  try { const r = await fetch("/api/" + rota, { method: "POST", headers: { "X-Token": T }, body: JSON.stringify(d) }); return await r.json(); }
  catch { return { erro: "O programa foi fechado. Abra de novo" }; }
};
let tt; const toast = (m, erro) => { const e = $("#toast"); e.textContent = m; e.style.borderColor = erro ? "color-mix(in srgb,var(--danger) 45%,transparent)" : ""; e.classList.remove("hidden"); clearTimeout(tt); tt = setTimeout(() => e.classList.add("hidden"), 3600); };
const pedir = async (rota, d) => { const r = await api(rota, d); if (r.erro) toast(r.erro, true); return r; };
const tempo = (s) => { if (s == null) return ""; s = Math.round(s); const h = s / 3600 | 0, m = (s % 3600) / 60 | 0, z = String(s % 60).padStart(2, "0"); return h ? `${h}:${String(m).padStart(2, "0")}:${z}` : `${m}:${z}`; };
const peso = (b) => { if (!b) return ""; const u = ["B", "KB", "MB", "GB"]; let i = 0; while (b >= 1000 && i < 3) { b /= 1000; i++; } return b.toLocaleString("pt-BR", { maximumFractionDigits: b < 100 && i > 1 ? 1 : 0 }) + " " + u[i]; };
const quali = (h) => !h ? "" : h >= 2160 ? "4K" : h + "p";
const SITES = { Youtube: "YouTube", TikTok: "TikTok", Soundcloud: "SoundCloud", Twitter: "X", Generic: "Site" };
const site = (s) => SITES[s] || s || "";

// indicador que desliza, igual ao painel
function marcar(g, v, attr = "aria-pressed") {
  if (!g) return; let at;
  g.querySelectorAll("button").forEach((b) => { const on = (b.dataset.v ?? b.dataset.tela) === v; if (attr === "aria-current") on ? b.setAttribute(attr, "page") : b.removeAttribute(attr); else b.setAttribute(attr, on); if (on) at = b; });
  if (!at || !at.offsetWidth) return;
  let i = g.querySelector(":scope>.ind"); if (!i) { i = document.createElement("i"); i.className = "ind"; g.prepend(i); }
  g.classList.add("has-ind"); Object.assign(i.style, { left: at.offsetLeft + "px", top: at.offsetTop + "px", width: at.offsetWidth + "px", height: at.offsetHeight + "px" });
}

const S = { itens: [], ajustes: {}, tela: "baixar", tipo: "video", qual: "melhor", lista: false, filtro: "tudo", pv: null, seq: 0 };
const NOMES = { baixar: "Baixar", biblioteca: "Biblioteca", ajustes: "Ajustes" };
function opcoes() {
  marcar($("#nav"), S.tela, "aria-current"); marcar($("#tipo"), S.tipo); marcar($("#qual"), S.qual); marcar($("#filtro"), S.filtro);
  $("#g-qual").hidden = S.tipo === "audio"; $("#g-fmt").hidden = S.tipo !== "audio";
  $$("[data-aj]").forEach((g) => marcar(g, S.ajustes[g.dataset.aj]));
  $$("[data-sw]").forEach((b) => b.setAttribute("aria-checked", !!S.ajustes[b.dataset.sw]));
  $("#lista").setAttribute("aria-checked", S.lista);
  const n = links().length;
  $("#ir span").textContent = n > 1 ? `Baixar ${n} links` : S.lista ? "Baixar playlist" : S.tipo === "audio" ? "Baixar música" : "Baixar vídeo";
  $("#ir").disabled = !n;
  const e = $("#pv-tam"); if (e) { const t = S.tipo === "video" ? S.pv?.tamanhos?.[S.qual] ?? S.pv?.tamanhos?.melhor : 0; e.parentElement.hidden = !t; e.textContent = peso(t); }
}
function ir(t) {
  S.tela = t; $$(".tela").forEach((e) => { e.hidden = e.id !== "t-" + t; }); $("#trilha").textContent = $("#trilha2").textContent = NOMES[t];
  $("#side").classList.remove("open"); $("#scrim").classList.remove("open"); if (t !== "baixar") pararPrevia(); opcoes(); desenhar(); scrollTo(0, 0);
}
$$("[data-tela]").forEach((b) => b.onclick = () => ir(b.dataset.tela));
$("#menu").onclick = () => { $("#side").classList.add("open"); $("#scrim").classList.add("open"); };
$("#scrim").onclick = () => { $("#side").classList.remove("open"); $("#scrim").classList.remove("open"); };

// ---------- link e preview
const campo = $("#url");
const links = () => campo.value.split(/\s+/).filter((u) => /^https?:\/\/[^\s/]+/i.test(u));
let espera, analisado = "";
const vazio = (t, erro) => { $("#previa").innerHTML = `<div class="vazio-pv${erro ? " erro" : ""}">${esc(t)}</div>`; };
function mudouLink() {
  const v = campo.value.trim(), l = links(); clearTimeout(espera);
  $("#campo").classList.toggle("on", !!v); $("#colar").innerHTML = v ? ic("x") + "Limpar" : ic("copy") + "Colar";
  const alvo = l.length === 1 ? l[0] : "";
  if (alvo && alvo === analisado) return opcoes();
  analisado = ""; S.pv = null; S.seq++;
  if (!v) vazio("A capa e o título aparecem aqui antes de baixar");
  else if (l.length > 1) vazio(`${l.length} links prontos para baixar de uma vez`);
  else if (!l.length) vazio("Cole um link completo, que comece com http", v.length > 8);
  else {
    $("#previa").innerHTML = '<div class="pv" aria-label="Lendo o link"><span class="sk visor"></span><div class="inf"><span class="sk" style="width:120px;height:24px"></span><span class="sk" style="height:20px;margin-top:12px"></span><span class="sk" style="width:60%;height:14px;margin-top:10px"></span></div></div>';
    espera = setTimeout(() => analisar(alvo), 350);
  }
  opcoes();
}
async function analisar(u) {
  const n = ++S.seq; analisado = u; const r = await api("analisar", { url: u });
  if (n !== S.seq) return;
  if (r.erro) { analisado = ""; vazio(r.erro, true); return; }
  S.pv = r; if (!r.video) S.tipo = "audio"; mostrarPrevia(); opcoes();
}
function mostrarPrevia() {
  const r = S.pv, li = (a, b) => b ? `<div><dt>${a}</dt><dd class="num">${esc(b)}</dd></div>` : "";
  $("#previa").innerHTML = `<div class="pv"><div class="visor">${r.capa ? `<img alt="" src="${esc(r.capa)}">` : ""}${r.tocar ? `<button type="button" class="pl" aria-label="Tocar o preview">${ic("play")}</button>` : ""}${r.duracao ? `<span class="dur num">${tempo(r.duracao)}</span>` : ""}</div>
  <div class="inf"><span class="badge ${r.aovivo ? "b-inadimplente" : "b-ativa"}"><i></i>${r.aovivo ? "Transmissão ao vivo" : r.lista ? `Playlist com ${r.lista.total} itens` : "Link reconhecido"}</span><b title="${esc(r.titulo)}">${esc(r.titulo)}</b><small>${esc([site(r.site), r.autor].filter(Boolean).join(" · "))}</small>
  <dl>${li("Duração", tempo(r.duracao))}${li("Qualidade máxima", quali(r.altura))}<div><dt>Tamanho estimado</dt><dd class="num" id="pv-tam"></dd></div></dl></div></div>`;
  const img = $("#previa img"); if (img) img.onerror = () => img.remove();
  const b = $("#previa .pl"); if (b) b.onclick = tocar;
}
function tocar() {
  const { tipo, id } = S.pv.tocar, v = $("#previa .visor"); let e;
  if (tipo === "youtube") { e = document.createElement("iframe"); e.allow = "autoplay; encrypted-media; fullscreen"; e.title = "Preview do vídeo"; e.src = `https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0`; }
  else { e = document.createElement(tipo); e.controls = e.autoplay = true; e.onerror = () => { mostrarPrevia(); $("#previa .pl")?.remove(); opcoes(); toast("Este site não deixa tocar aqui, mas dá para baixar", true); }; e.src = `/api/tocar?t=${T}&id=${id}`; }
  v.querySelectorAll(tipo === "audio" ? ".pl,.dur" : ".pl,.dur,img").forEach((x) => x.remove()); v.append(e);
}
function pararPrevia() { if ($("#previa iframe,#previa video,#previa audio")) { mostrarPrevia(); opcoes(); } }
campo.oninput = mudouLink;
const colarTexto = (t) => { campo.value = t.trim().replace(/\s+/g, " "); mudouLink(); };
document.addEventListener("paste", (e) => {
  const t = e.clipboardData.getData("text"); if (S.tela !== "baixar" || (e.target.tagName === "INPUT" && e.target !== campo)) return;
  if (/https?:\/\//i.test(t)) { e.preventDefault(); colarTexto(t); }
});
$("#colar").onclick = async () => {
  if (campo.value) { campo.value = ""; mudouLink(); campo.focus(); return; }
  try { const t = await navigator.clipboard.readText(); if (t.trim()) colarTexto(t); else toast("Não há nada copiado"); } catch { campo.focus(); toast(`Aperte ${S.mac ? "⌘" : "Ctrl+"}V para colar`); }
};
const seg = (id, f) => { $(id).onclick = (e) => { const b = e.target.closest("button"); if (b) { f(b.dataset.v); opcoes(); } }; };
seg("#tipo", (v) => { S.tipo = v; }); seg("#qual", (v) => { S.qual = v; }); seg("#filtro", (v) => { S.filtro = v; desenhar(); });
$("#lista").onclick = () => { S.lista = !S.lista; opcoes(); };
$("#form").onsubmit = async (e) => {
  e.preventDefault(); const l = links(); if (!l.length) return; $("#ir").disabled = true;
  const r = await pedir("baixar", { url: l.join(" "), tipo: S.tipo, qualidade: S.qual, lista: S.lista, previa: S.pv && !S.lista ? S.pv : null });
  if (r.ok) { campo.value = ""; S.lista = false; mudouLink(); toast(r.ok > 1 ? `${r.ok} downloads na fila` : "Download começou"); } else opcoes();
};

// ---------- ajustes
$$("[data-aj]").forEach((g) => { g.onclick = (e) => { const b = e.target.closest("button"); if (b) pedir("ajustes", { [g.dataset.aj]: b.dataset.v }); }; });
$$("[data-sw]").forEach((b) => { b.onclick = () => pedir("ajustes", { [b.dataset.sw]: !S.ajustes[b.dataset.sw] }); });
$("#tema").onclick = () => pedir("ajustes", { tema: S.ajustes.tema === "dark" ? "light" : "dark" });
$("#trocar").onclick = async (e) => { const b = e.currentTarget; b.disabled = true; await pedir("pasta"); b.disabled = false; };
$$(".abre-pasta").forEach((b) => { b.onclick = () => pedir("abrir-pasta"); });
$("#atualizar").onclick = async (e) => { const b = e.currentTarget; b.disabled = true; b.querySelector("span").textContent = "Atualizando…"; const r = await pedir("atualizar"); if (r.ok) toast(r.ok); b.disabled = false; b.querySelector("span").textContent = "Atualizar"; };

// ---------- listas
const ativo = (i) => ["fila", "baixando", "convertendo"].includes(i.estado);
const bt = (a, n, t) => `<button class="icon-btn" data-a="${a}" aria-label="${t}" data-tip="${t}" data-tip-pos="top">${ic(n)}</button>`;
function linha(i) {
  const e = document.createElement("div"); e.className = "ln"; e.dataset.id = i.id;
  const fm = [i.formato, i.tipo === "video" ? quali(i.altura) || (i.qualidade !== "melhor" ? i.qualidade + "p" : "") : ""].filter(Boolean).join(" · ");
  const st = i.estado === "pronto" ? ["ativa", i.qtd > 1 ? `${i.qtd} arquivos prontos` : "Pronto"] : i.estado === "erro" ? ["bloqueado", i.erro] : i.estado === "fila" ? ["cancelada", "Na fila"] : ["teste", i.estado === "convertendo" ? "Finalizando" : "Baixando"];
  e.innerHTML = `<div class="who"><span class="mini">${i.capa ? `<img alt="" loading="lazy" src="${esc(i.capa)}">` : ic(i.tipo === "audio" ? "nota" : "play")}</span><div><b title="${esc(i.titulo)}">${esc(i.titulo)}</b><small>${esc([site(i.site), tempo(i.duracao), i.estado === "pronto" && !(i.qtd > 1) ? peso(i.tamanho) : ""].filter(Boolean).join(" · "))}</small></div></div>
  <div class="fm">${esc(fm)}</div><div><span class="badge b-${st[0]}"><i></i><span class="st">${esc(st[1])}</span></span>${i.falhas ? `<small class="wn" style="display:block;margin-top:4px">${i.falhas} não baixaram</small>` : ""}${ativo(i) && i.estado !== "fila" ? '<div class="barra"><i></i></div>' : ""}</div>
  <div class="ac">${i.estado === "pronto" ? bt("abrir", "play", "Abrir") + bt("mostrar", "pasta", "Ver na pasta") : ""}${i.estado === "erro" ? bt("repetir", "re", "Tentar de novo") : ""}${bt("remover", "x", ativo(i) ? "Cancelar" : "Tirar da lista")}</div>`;
  const im = e.querySelector("img"); if (im) im.onerror = () => { im.parentElement.innerHTML = ic(i.tipo === "audio" ? "nota" : "play"); };
  return e;
}
const chave = (i) => [i.estado, i.titulo, i.capa, i.altura, i.erro, i.qtd, i.duracao].join("|");
function lista(el, itens, vz) {
  const velhos = new Map([...el.children].map((e) => [e.dataset.id, e])), novos = itens.map((i) => {
    let e = velhos.get(i.id); if (!e || e._k !== chave(i)) { e = linha(i); e._k = chave(i); }
    const b = e.querySelector(".barra i"); if (b) { b.style.width = i.pct + "%"; if (i.estado === "baixando") e.querySelector(".st").textContent = `Baixando ${Math.floor(i.pct)}%${i.n > 1 ? ` (${i.i} de ${i.n})` : ""}`; }
    return e;
  });
  if (!novos.length) { el.innerHTML = `<div class="empty">${vz}</div>`; return; }
  if (novos.length !== el.children.length || novos.some((e, k) => el.children[k] !== e)) el.replaceChildren(...novos);
}
$$(".tab").forEach((t) => { t.onclick = (e) => { const b = e.target.closest("[data-a]"); if (b) pedir("acao", { acao: b.dataset.a, id: b.closest(".ln").dataset.id }); }; });
const limpo = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
$("#busca").oninput = () => desenhar();
let ocup = null;
function desenhar() {
  const at = S.itens.filter(ativo), roda = at.filter((i) => i.estado !== "fila").reverse(), a = roda[0];
  $("#conta").hidden = !at.length; $("#conta").textContent = at.length;
  if (S.tela === "baixar") lista($("#recentes"), [...at, ...S.itens.filter((i) => !ativo(i))].slice(0, Math.max(5, at.length)), "Seus downloads aparecem aqui.");
  if (S.tela === "biblioteca") {
    const q = limpo($("#busca").value), l = S.itens.filter((i) => (S.filtro === "tudo" || (S.filtro === "erro" ? i.estado === "erro" : i.tipo === S.filtro)) && limpo(i.titulo + " " + site(i.site)).includes(q));
    $("#b-tit").textContent = l.length === 1 ? "1 item" : `${l.length} itens`; lista($("#todos"), l, S.itens.length ? "Nada encontrado com esse filtro." : "Nada por aqui ainda. Cole um link em Baixar.");
  }
  $("#ag-sub").textContent = a ? a.titulo.length > 46 ? a.titulo.slice(0, 45) + "…" : a.titulo : "Nada baixando no momento";
  const p = a ? Math.floor(a.pct) : 0, c = 2 * Math.PI * 74;
  $$(".agora .rim").forEach((r) => { r.classList.toggle("on", p > 0); r.style.strokeDasharray = `${c * p / 100} 999`; });
  const n = $("#ag-n"); n.textContent = a ? p + "%" : "Livre"; n.setAttribute("y", a ? 93 : 101); n.style.fontSize = a ? "34px" : "17px";
  $("#ag-t").textContent = a ? a.estado === "convertendo" ? "finalizando" : "baixando" : "";
  $("#ag-v").textContent = a?.vel ? peso(a.vel) + "/s" : "–"; $("#ag-e").textContent = a?.eta != null ? tempo(a.eta) : "–"; $("#ag-f").textContent = at.length - roda.length;
  if (!!a !== ocup) { ocup = !!a; $(".agora").classList.toggle("on", ocup); dispatchEvent(new CustomEvent("ocupado", { detail: ocup })); }
}
new ResizeObserver(() => opcoes()).observe($(".main"));

const ev = new EventSource("/api/eventos?t=" + T); let caiu;
ev.onmessage = (e) => {
  clearTimeout(caiu); caiu = null; const d = JSON.parse(e.data); S.itens = d.itens;
  // QuickTime não abre 4K em VP9/AV1: no Mac a escolha inicial é 1080p (H.264)
  if (d.mac && !S.mac) { S.mac = true; S.qual = "1080"; opcoes(); }
  const j = JSON.stringify(d.ajustes); if (j !== S.j) { S.j = j; S.ajustes = d.ajustes; document.querySelector(".nate").dataset.theme = S.ajustes.tema; $("#tema i").innerHTML = ic(S.ajustes.tema === "dark" ? "sun" : "moon"); $("#a-pasta").textContent = S.ajustes.pasta; opcoes(); }
  $("#a-motor").textContent = d.motor ? ` · versão ${d.motor}` : ""; desenhar();
};
ev.onerror = () => { caiu ??= setTimeout(() => toast("O programa foi fechado. Feche esta janela e abra de novo", true), 5000); };
mudouLink(); ir("baixar"); campo.focus();
