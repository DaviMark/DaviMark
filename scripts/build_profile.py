"""Gera o README.md e as imagens (cards/*.svg) a partir de config/perfil.json.

Rode:  python scripts/build_profile.py

Não acessa a internet: foto, ícones e prints ficam em assets/.
Cada imagem sai em tema claro e escuro. As largas têm também uma versão para celular,
porque o GitHub só encolhe a imagem e o texto ficaria ilegível.
"""
from __future__ import annotations

import base64
import json
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CARDS = ROOT / "cards"
CFG = json.loads((ROOT / "config" / "perfil.json").read_text(encoding="utf-8"))

FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
W = 816       # largura das imagens largas; duas de 408 cabem lado a lado no perfil
HALF = 408    # cartão pequeno
MOB = 380     # versão para celular
M = 6         # margem transparente: vira o espaço entre os cartões
CELULAR = "(max-width: 640px)"

TEMAS = {
    "claro": dict(bg="#ffffff", panel="#f6f8fa", edge="#d1d9e0", text="#1f2328", sub="#59636e",
                  accent="#15803d", soft="#dcfce7", mute="#c4ccd4", on_accent="#ffffff", alert="#b45309"),
    "escuro": dict(bg="#0d1117", panel="#151b23", edge="#3d444d", text="#f0f6fc", sub="#9198a1",
                   accent="#4ade80", soft="#12351f", mute="#4a525c", on_accent="#0d1117", alert="#fbbf24"),
}
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp", ".jpg": "image/jpeg"}


# ---------------------------------------------------------------- peças básicas
def esc(s) -> str:
    return escape(str(s), {'"': "&quot;"})


def data_uri(path: Path) -> str:
    return f"data:{MIME[path.suffix]};base64,{base64.b64encode(path.read_bytes()).decode()}"


def wrap(text: str, width: float, size: float) -> list[str]:
    per, lines, cur = int(width / (size * .53)), [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > per:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + [cur]


def txt(x, y, s, size, fill, weight=400, anchor="start", extra="") -> str:
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}"{extra}>{esc(s)}</text>')


def para(x, y, s, size, fill, width, lh) -> tuple[str, float]:
    """Parágrafo com quebra de linha. Devolve o desenho e o y logo abaixo dele."""
    lines = wrap(s, width, size)
    return "".join(txt(x, y + i * lh, l, size, fill) for i, l in enumerate(lines)), y + len(lines) * lh


def box(x, y, w, h, fill, stroke, r=12) -> str:
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'


def svg(w, h, body, css="") -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:g}" height="{h:g}" viewBox="0 0 {w:g} {h:g}">'
            f'<style>text{{font-family:{FONT}}}{css}</style>{body}</svg>\n')


def tool(x, y, name, t, size=13) -> str:
    path = ASSETS / "icons" / f"{name.lower().replace(' ', '-')}.svg"
    if not path.exists():
        return txt(x, y, name, size, t["text"], 500)
    return (f'<image href="{data_uri(path)}" x="{x:g}" y="{y - 13:g}" width="17" height="17"/>'
            + txt(x + 25, y, name, size, t["text"], 500))


# ---------------------------------------------------------------- personagens e enfeites
PESSOAS = {  # pele, cabelo, roupa, cabelo comprido?
    "Gestora": ("#e8b48f", "#3b2a20", "#2563a8", True),
    "Comercial": ("#8d5a3c", "#1f1712", "#6b7787", False),
    "Financeiro": ("#f0c8a4", "#8a5a2b", "#8a6fb0", True),
    "Lojas": ("#c98e66", "#2a1e17", "#c07a3a", False),
}


def pessoa(cx, cy, r, quem, t) -> str:
    pele, cabelo, roupa, longo = PESSOAS[quem]
    k = r / 40
    fundo = f'<path d="M-19-8c0-30 38-30 38 0v24h-38z" fill="{cabelo}"/>' if longo else ""
    franja = (f'<path d="M-15-8c1-19 29-19 30 0-9-1-15-4-18-9-2 5-6 8-12 9z" fill="{cabelo}"/>' if longo
              else f'<path d="M-16-7c-3-24 35-24 32 0-3-6-6-8-10-9-7 1-13 1-17 0-3 2-4 5-5 9z" fill="{cabelo}"/>')
    ident = f"c{quem}{int(cx)}"
    return (f'<clipPath id="{ident}"><circle r="40"/></clipPath><g transform="translate({cx:g} {cy:g}) scale({k:g})">'
            f'<circle r="40" fill="{t["panel"]}"/><g clip-path="url(#{ident})">{fundo}'
            f'<path d="M-30 44c0-20 12-26 30-26s30 6 30 26z" fill="{roupa}"/><path d="M-6 8h12v12c-3 5-9 5-12 0z" fill="{pele}"/>'
            f'<ellipse cy="-4" rx="14.5" ry="16.5" fill="{pele}"/>{franja}'
            f'<circle cx="-5.5" cy="-2" r="1.6" fill="#222"/><circle cx="5.5" cy="-2" r="1.6" fill="#222"/>'
            f'<path d="M-4.5 5.5q4.5 3 9 0" fill="none" stroke="#222" stroke-width="1.4" stroke-linecap="round"/></g>'
            f'<circle r="40" fill="none" stroke="{t["edge"]}" stroke-width="{1.2 / k:g}"/></g>')


def balao(x, y, w, h, fill, stroke, lado) -> str:
    """Balão de fala com o bico à esquerda, à direita ou em cima."""
    m = y + h / 2
    bico = {"esq": f"M{x + 1} {m - 8}l-11 8 11 8", "dir": f"M{x + w - 1} {m - 8}l11 8-11 8",
            "cima": f"M{x + w / 2 - 9} {y + 1}l9-11 9 11"}[lado]
    return box(x, y, w, h, fill, stroke, 12) + f'<path d="{bico}" fill="{fill}" stroke="{stroke}" stroke-linejoin="round"/>'


def certo(x, y, t, r=9) -> str:
    return (f'<circle cx="{x:g}" cy="{y:g}" r="{r}" fill="{t["accent"]}"/><path d="M{x - 4:g} {y:g}l3 3 5.5-6" fill="none" '
            f'stroke="{t["on_accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')


def foto(cx, cy, r, t) -> str:
    return (f'<clipPath id="f"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<image href="{data_uri(ASSETS / "foto.png")}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" clip-path="url(#f)"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["edge"]}"/>')


# ---------------------------------------------------------------- abertura
def retrato(t) -> str:
    """Foto cercada pelo trabalho: consulta, modelo e gráfico (320 x 190)."""
    def barra(x, y, w, cor):
        return f'<rect x="{x}" y="{y}" width="{w}" height="6" rx="3" fill="{cor}"/>'
    consulta = (box(0, 12, 112, 74, t["panel"], t["edge"], 9) + txt(12, 33, "SELECT", 11.5, t["accent"], 700) + barra(62, 26, 36, t["mute"])
                + txt(12, 52, "FROM", 11.5, t["accent"], 700) + barra(52, 45, 46, t["mute"])
                + txt(12, 71, "WHERE", 11.5, t["accent"], 700) + barra(60, 64, 28, t["mute"]))
    grafico = box(0, 104, 104, 76, t["panel"], t["edge"], 9) + "".join(
        f'<rect x="{13 + i * 15}" y="{168 - a}" width="11" height="{a}" rx="2" fill="{t["accent"] if i == 4 else t["mute"]}"/>'
        for i, a in enumerate((18, 28, 23, 38, 50)))
    modelo = box(232, 96, 90, 78, t["panel"], t["edge"], 9)
    for x, y in ((264, 113), (308, 113), (264, 157), (308, 157)):
        modelo += (f'<path d="M286 135L{x} {y}" stroke="{t["mute"]}" stroke-width="1.5"/>'
                   f'<rect x="{x - 8}" y="{y - 6}" width="16" height="12" rx="3" fill="{t["bg"]}" stroke="{t["mute"]}" stroke-width="1.3"/>')
    modelo += f'<rect x="274" y="126" width="24" height="18" rx="4" fill="{t["accent"]}"/>'
    anel = f'<circle cx="164" cy="94" r="90" fill="{t["bg"]}"/>'
    return consulta + grafico + modelo + anel + foto(164, 94, 84, t)


def abertura(t, mobile) -> str:
    w, h = (MOB, 556) if mobile else (W, 312)
    x, y = (28, 276) if mobile else (40, 92)
    body = box(M, M, w - 2 * M, h - 2 * M, t["bg"], t["edge"])
    body += f'<g transform="translate({30 if mobile else 456} {26 if mobile else 26})">{retrato(t)}</g>'
    body += txt(x, y, CFG["nome"], 36 if mobile else 48, t["text"], 700, extra=' letter-spacing="-.8"')
    body += txt(x, y + (30 if mobile else 38), CFG["cargo"], 20 if mobile else 24, t["accent"], 600)
    body += txt(x, y + (60 if mobile else 76), CFG["bio"], 15.5 if mobile else 18, t["sub"])
    body += txt(x, y + (82 if mobile else 102), CFG["local"], 14 if mobile else 15, t["sub"])
    line = 380 if mobile else 230
    body += f'<path d="M{x} {line}H{w - x}" stroke="{t["edge"]}"/>'
    for i, f in enumerate(CFG["fatos"]):
        fx, fy = (x, line + 36 + i * 48) if mobile else (x + i * 256, line + 34)
        body += (txt(fx, fy, f["destaque"], 18 if mobile else 21, t["text"], 700)
                 + txt(fx, fy + (19 if mobile else 22), f["texto"], 14, t["sub"]))
    return svg(w, h, body)


def botao(rotulo, t, principal) -> str:
    w, h = 40 + len(rotulo) * 9.5, 44
    fill, fg, edge = (t["accent"], t["on_accent"], t["accent"]) if principal else (t["bg"], t["text"], t["edge"])
    return svg(w, h, box(.5, .5, w - 1, h - 1, fill, edge, 8) + txt(w / 2, 27.5, rotulo, 15.5, fg, 600, "middle"))


# ---------------------------------------------------------------- a história
# Os dados são inventados, mas fecham: as três partes somam o total que aparece no fim.
AREAS = [("Comercial", "SÃO PAULO", 490), ("Financeiro", "S. Paulo", 450), ("Lojas", "sao paulo", 300)]
SP = sum(v for *_, v in AREAS)
CIDADES = [("São Paulo", SP), ("Campinas", 620), ("Santos", 410)]
MESES = [("Jan", 290), ("Fev", 330), ("Mar", 310), ("Abr", 390), ("Mai", 440), ("Jun", 510)]
assert sum(v for _, v in MESES) == sum(v for _, v in CIDADES)


def reais(mil) -> str:
    return f"R$ {mil / 1000:.2f} mi".replace(".", ",") if mil >= 1000 else f"R$ {mil} mil"


FLUXO_CSS = ("@keyframes f{to{stroke-dashoffset:-18}}.f{stroke-dasharray:5 4;animation:f 1.6s linear infinite}"
             "@media(prefers-reduced-motion:reduce){.f{animation:none}}")


def moldura(w, h, body, t, css="") -> str:
    return svg(w, h, box(M, M, w - 2 * M, h - 2 * M, t["bg"], t["edge"]) + body, css)


def pergunta(t, mobile) -> str:
    """Uma pergunta, três respostas que não batem."""
    if mobile:
        w, h = MOB, 486
        body = (pessoa(66, 66, 38, "Gestora", t) + balao(120, 34, 232, 66, t["soft"], t["accent"], "esq")
                + txt(136, 62, "Quanto vendemos", 16.5, t["text"], 700) + txt(136, 84, "em São Paulo?", 16.5, t["text"], 700))
        px, bx, bw, y0, passo = 66, 120, 232, 176, 92
    else:
        w, h = W, 330
        body = (pessoa(94, 112, 58, "Gestora", t) + txt(94, 194, "Gestora", 14, t["sub"], 500, "middle")
                + balao(178, 70, 232, 84, t["soft"], t["accent"], "esq")
                + txt(198, 106, "Quanto vendemos", 20, t["text"], 700) + txt(198, 132, "em São Paulo?", 20, t["text"], 700))
        px, bx, bw, y0, passo = 520, 578, 200, 66, 92
        for i in range(3):
            body += (f'<path d="M414 112C450 112 446 {y0 + i * passo} 474 {y0 + i * passo}" fill="none" stroke="{t["mute"]}" '
                     f'stroke-width="1.8" stroke-dasharray="4 4"/>')
    for i, (nome, _, valor) in enumerate(AREAS):
        y = y0 + i * passo
        body += (pessoa(px, y, 36, nome, t) + balao(bx, y - 33, bw, 66, t["panel"], t["edge"], "esq")
                 + txt(bx + 16, y - 9, nome, 13.5, t["sub"], 500) + txt(bx + 16, y + 17, reais(valor), 20, t["text"], 700))
    aviso = "Qual número está certo?"
    ax, ay = (w / 2, 456) if mobile else (228, 262)
    body += (f'<rect x="{ax - 124}" y="{ay - 25}" width="248" height="42" rx="21" fill="none" stroke="{t["alert"]}" stroke-width="1.4"/>'
             f'<path d="M{ax - 98} {ay - 14}l10 18h-20z" fill="none" stroke="{t["alert"]}" stroke-width="1.8" stroke-linejoin="round"/>'
             f'<path d="M{ax - 98} {ay - 7}v5m0 2.5v.5" stroke="{t["alert"]}" stroke-width="1.8" stroke-linecap="round"/>'
             + txt(ax + 14, ay + 1, aviso, 15.5, t["alert"], 600, "middle"))
    return moldura(w, h, body, t)


# ilustrações das etapas: 241 x 176
def art_juntar(t) -> str:
    linha = f'fill="none" stroke="{t["accent"]}" stroke-width="1.6"'
    icones = [f'<path d="M0 0h20v16H0zM0 5h20M0 10.5h20M7 0v16" {linha}/>',
              f'<path d="M0 3v11c0 4 20 4 20 0V3M0 8.5c0 4 20 4 20 0" {linha}/><ellipse cx="10" cy="3" rx="10" ry="3.5" {linha}/>',
              f'<path d="M1 6h18v10H1zM1 6l2.5-6h13L19 6M7 16v-6h6v6" {linha} stroke-linejoin="round"/>']
    out = ""
    for i, ((nome, *_), ic) in enumerate(zip(AREAS, icones)):
        y = 16 + i * 52
        out += (f'<path class="f" d="M124 {y + 20}C146 {y + 20} 138 88 160 88" {linha}/>'
                + box(10, y, 114, 40, t["bg"], t["mute"], 7) + f'<g transform="translate(20 {y + 12})">{ic}</g>'
                + txt(50, y + 25, nome, 12.5, t["text"], 500))
    return (out + f'<path d="M162 62v48c0 14 66 14 66 0V62z" fill="{t["soft"]}" stroke="{t["accent"]}" stroke-width="1.6"/>'
            f'<ellipse cx="195" cy="62" rx="33" ry="10" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="1.6"/>'
            + txt(195, 93, "Base", 13, t["text"], 700, "middle") + txt(195, 108, "única", 13, t["text"], 700, "middle"))


def art_limpar(t) -> str:
    out = ""
    for i, (_, escrito, valor) in enumerate(AREAS):
        y = 12 + i * 31
        out += (box(20, y, 201, 26, t["bg"], t["mute"], 6) + txt(32, y + 17.5, escrito, 12.5, t["sub"])
                + txt(209, y + 17.5, reais(valor), 12.5, t["sub"], 500, "end"))
    out += f'<path d="M120.5 108v13m-5-5l5 5 5-5" fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    return (out + box(20, 128, 201, 36, t["soft"], t["accent"], 7) + txt(32, 151, "São Paulo", 14.5, t["text"], 700)
            + txt(209, 151, reais(SP), 14.5, t["text"], 700, "end"))


def art_organizar(t) -> str:
    out, cx, cy = "", 120.5, 88
    dims = [("Cidade", 48, 36), ("Produto", 193, 36), ("Cliente", 48, 140), ("Data", 193, 140)]
    for _, x, y in dims:
        out += f'<path d="M{cx} {cy}L{x} {y}" stroke="{t["mute"]}" stroke-width="1.6"/>'
    for nome, x, y in dims:
        out += (box(x - 36, y - 22, 72, 44, t["bg"], t["mute"], 7) + txt(x, y - 4, nome, 12.5, t["text"], 500, "middle")
                + f'<path d="M{x - 24} {y + 6}h48M{x - 24} {y + 13}h32" stroke="{t["mute"]}" stroke-width="3" stroke-linecap="round"/>')
    return (out + box(cx - 42, cy - 24, 84, 48, t["soft"], t["accent"], 8) + txt(cx, cy - 2, "Vendas", 14.5, t["text"], 700, "middle")
            + txt(cx, cy + 15, "valor", 12, t["sub"], 400, "middle"))


def caminho(t, mobile) -> str:
    """Três etapas, com as ferramentas de cada uma."""
    seta = f'fill="none" stroke="{t["accent"]}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"'
    artes, body, auto = (art_juntar, art_limpar, art_organizar), "", CFG["automacao"]
    pw, ah, passo, fs = (324, 188, 14.5, 14) if mobile else (241, 188, 13.5, 13.5)

    def ferramentas(x, y, nomes):
        out = ""
        for n in nomes:
            out += tool(x, y, n, t, fs)
            x += 46 + len(n) * 7.3
        return out

    y = 26
    for i, (e, arte) in enumerate(zip(CFG["etapas"], artes)):
        x = 28 if mobile else 22.5 + i * (pw + 24)
        body += box(x, y, pw, ah, t["panel"], t["edge"], 10) + f'<g transform="translate({x + (pw - 241) / 2:g} {y + 6})">{arte(t)}</g>'
        ty = y + ah + 32
        body += (f'<circle cx="{x + 13:g}" cy="{ty - 6}" r="13" fill="{t["accent"]}"/>'
                 + txt(x + 13, ty - 1, i + 1, 14, t["on_accent"], 700, "middle") + txt(x + 35, ty, e["titulo"], 19, t["text"], 700))
        desc, fim = para(x, ty + 27, e["descricao"], passo, t["sub"], pw, 20)
        body += desc + ferramentas(x, fim + 12, e["ferramentas"])
        if i < 2 and not mobile:
            body += f'<path d="M{x + pw + 5:g} {y + ah / 2}h13m-5-5l5 5-5 5" {seta}/>'
        if mobile:
            y = fim + 30
            if i < 2:
                body += f'<path d="M{MOB / 2} {y}v18m-5-5l5 5 5-5" {seta}/>'
                y += 32
    w = MOB if mobile else W
    base = y if mobile else fim + 34
    body += f'<path d="M{28 if mobile else 22.5} {base}H{w - (28 if mobile else 22.5)}" stroke="{t["edge"]}"/>'
    if mobile:
        body += txt(28, base + 28, auto["texto"], 14, t["sub"]) + ferramentas(28, base + 56, auto["ferramentas"])
    else:
        body += txt(22.5, base + 27, auto["texto"], 13.5, t["sub"]) + ferramentas(22.5 + pw + 24, base + 27, auto["ferramentas"])
    return moldura(w, base + (80 if mobile else 48), body, t, FLUXO_CSS)


def painel(x, y, w, t, mobile) -> tuple[str, float]:
    """O dashboard. Devolve o desenho e a altura."""
    h = 420 if mobile else 300
    out = box(x, y, w, h, t["panel"], t["edge"], 10)
    out += f'<path d="M{x} {y + 38}h{w}" stroke="{t["edge"]}"/>' + txt(x + 16, y + 25, "Vendas do semestre", 14.5, t["text"], 700)
    ferramenta = CFG["ferramenta_final"]
    out += tool(x + w - 34 - len(ferramenta) * 7.6, y + 25, ferramenta, t, 13)
    # números
    kw = (w - 42) / 2
    for i, (rot, val) in enumerate((("São Paulo", SP), ("Todas as cidades", sum(v for _, v in CIDADES)))):
        kx = x + 14 + i * (kw + 14)
        out += (box(kx, y + 52, kw, 70, t["soft"] if i == 0 else t["bg"], t["accent"] if i == 0 else t["edge"], 8)
                + txt(kx + 14, y + 74, rot, 13, t["sub"], 500) + txt(kx + 14, y + 106, reais(val), 20 if mobile else 25, t["text"], 700))
    # vendas por cidade
    cw = w - 28 if mobile else kw
    cx, cy = x + 14, y + 136
    out += box(cx, cy, cw, 150 if not mobile else 132, t["bg"], t["edge"], 8) + txt(cx + 14, cy + 24, "Por cidade", 13, t["sub"], 500)
    for i, (nome, v) in enumerate(CIDADES):
        by = cy + 38 + i * (34 if not mobile else 30)
        out += (txt(cx + 14, by + 14, nome, 12.5, t["text"] if i == 0 else t["sub"], 700 if i == 0 else 400)
                + f'<rect x="{cx + 84}" y="{by}" width="{(cw - 98) * v / SP:.1f}" height="19" rx="4" fill="{t["accent"] if i == 0 else t["mute"]}"/>')
    # vendas por mês
    if mobile:
        lx, ly, lw, lh = cx, cy + 144, cw, 126
    else:
        lx, ly, lw, lh = cx + kw + 14, cy, cw, 150
    out += box(lx, ly, lw, lh, t["bg"], t["edge"], 8) + txt(lx + 14, ly + 24, "Por mês", 13, t["sub"], 500)
    topo, chao = ly + 40, ly + lh - 32
    maior = max(v for _, v in MESES)
    pts = [(lx + 24 + i * (lw - 48) / 5, chao - (chao - topo) * v / maior) for i, (_, v) in enumerate(MESES)]
    linha = " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
    out += (f'<polygon points="{pts[0][0]:.1f},{chao} {linha} {pts[-1][0]:.1f},{chao}" fill="{t["soft"]}"/>'
            f'<polyline points="{linha}" fill="none" stroke="{t["accent"]}" stroke-width="2.2" stroke-linejoin="round"/>'
            f'<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4" fill="{t["accent"]}"/>')
    out += "".join(txt(a, ly + lh - 12, n, 11.5, t["sub"], 400, "middle") for (a, _), (n, _) in zip(pts, MESES))
    return out, h


def resposta(t, mobile) -> str:
    """O dashboard e as mesmas três áreas, agora com o mesmo número."""
    if mobile:
        tela, dh = painel(22, 22, MOB - 44, t, True)
        body, w, h = tela, MOB, dh + 178
        for i, (nome, *_) in enumerate(AREAS):
            x = 74 + i * 116
            body += (pessoa(x, dh + 68, 32, nome, t) + certo(x + 25, dh + 92, t)
                     + txt(x, dh + 126, nome, 13.5, t["sub"], 500, "middle") + txt(x, dh + 147, reais(SP), 14.5, t["text"], 700, "middle"))
        return moldura(w, h, body, t)
    tela, dh = painel(22, 22, 540, t, False)
    body = tela
    for i, (nome, *_) in enumerate(AREAS):
        y = 70 + i * 102
        body += (pessoa(616, y, 34, nome, t) + balao(668, y - 31, 122, 62, t["soft"], t["accent"], "esq")
                 + txt(682, y - 8, nome, 13, t["sub"], 500) + txt(682, y + 16, reais(SP), 17, t["text"], 700) + certo(642, y + 24, t))
    return moldura(W, dh + 44, body, t)


def convite(t, mobile) -> str:
    """Fecha como começou: com uma pergunta, agora feita ao visitante."""
    w, h = (MOB, 176) if mobile else (W, 156)
    r = 38 if mobile else 50
    cx, cy = (62, h / 2) if mobile else (190, h / 2)
    bx, bw, bh = (116, 238, 120) if mobile else (268, 400, 92)
    fs = 18.5 if mobile else 24
    lines = wrap(CFG["contato"]["pergunta"], bw - 30, fs)
    body = foto(cx, cy, r, t) + balao(bx, cy - bh / 2, bw, bh, t["soft"], t["accent"], "esq")
    y = cy - (len(lines) - 1) * 13 + fs * .35
    body += "".join(txt(bx + 20, y + i * 26, l, fs, t["text"], 700) for i, l in enumerate(lines))
    return moldura(w, h, body, t)


# ---------------------------------------------------------------- projetos
def print_do_projeto(p, x, y, w, t) -> str:
    h = w * 9 / 16
    return (f'<clipPath id="p"><rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="8"/></clipPath>'
            f'<image href="{data_uri(ASSETS / "projetos" / p["imagem"])}" x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" '
            f'preserveAspectRatio="xMidYMid slice" clip-path="url(#p)"/>' + box(x, y, w, h, "none", t["edge"], 8))


def tags(p, x, y, t) -> str:
    out = ""
    for nome in p["tags"]:
        w = 20 + len(nome) * 7
        out += box(x, y, w, 25, t["panel"], t["edge"], 6) + txt(x + w / 2, y + 17, nome, 12.5, t["sub"], 500, "middle")
        x += w + 7
    return out


def projeto(p, t, largo) -> str:
    if largo:
        w, h, iw = W, 312, 456
        desc, _ = para(34, 122, p["descricao"], 15.5, t["sub"], 262, 23)
        body = (txt(34, 86, p["titulo"], 24, t["text"], 700, extra=' letter-spacing="-.3"') + desc
                + tags(p, 34, 244, t) + print_do_projeto(p, w - 28 - iw, 28, iw, t))
    else:
        w, h = HALF, 394
        desc, _ = para(24, 286, p["descricao"], 14.5, t["sub"], w - 44, 21)
        body = (print_do_projeto(p, 22, 22, w - 44, t) + txt(24, 260, p["titulo"], 19.5, t["text"], 700)
                + desc + tags(p, 24, 349, t))
    return svg(w, h, box(M, M, w - 2 * M, h - 2 * M, t["bg"], t["edge"]) + body)


# ---------------------------------------------------------------- README
def figura(nome, desenho, largura, alt, link=None, desenho_celular=None) -> str:
    """Grava as versões da imagem e devolve o <picture> que escolhe entre elas."""
    fontes = []
    for sufixo, fn, media in (("-celular", desenho_celular, CELULAR), ("", desenho, "")):
        if not fn:
            continue
        for tema, t in TEMAS.items():
            (CARDS / f"{nome}{sufixo}-{tema}.svg").write_text(fn(t), encoding="utf-8")
        for tema, cor in (("escuro", "dark"), ("claro", "light")):
            m = " and ".join(x for x in (media, f"(prefers-color-scheme: {cor})") if x)
            fontes.append(f'<source media="{m}" srcset="cards/{nome}{sufixo}-{tema}.svg">')
    tag = f'<picture>{"".join(fontes)}<img src="cards/{nome}-claro.svg" width="{largura:g}" alt="{esc(alt)}"></picture>'
    return f'<a href="{esc(link)}">{tag}</a>' if link else tag


def main() -> None:
    CARDS.mkdir(exist_ok=True)
    for f in CARDS.glob("*.svg"):
        f.unlink()

    L, H, C = CFG["links"], CFG["historia"], CFG["contato"]
    mail = f'mailto:{L["email"]}'

    def larga(nome, fn, alt):
        return figura(nome, lambda t: fn(t, False), W, alt, desenho_celular=lambda t: fn(t, True))

    topo = larga("abertura", abertura, f'{CFG["nome"]}, {CFG["cargo"]}. {CFG["bio"]} {CFG["local"]}. '
                 + "; ".join(f'{f["destaque"]} {f["texto"]}' for f in CFG["fatos"]) + ".")
    botoes = "&nbsp;&nbsp;".join(
        figura(n, lambda t, r=r, p=p: botao(r, t, p), 40 + len(r) * 9.5, r, href)
        for n, r, href, p in (("botao-linkedin", "Falar no LinkedIn", L["linkedin"], True),
                              ("botao-email", "Enviar e-mail", mail, False)))
    cenas = {
        "pergunta": larga("pergunta", pergunta, "Uma gestora pergunta quanto a empresa vendeu em São Paulo. "
                          + "; ".join(f"{n} responde {reais(v)}" for n, _, v in AREAS) + ". Qual número está certo?"),
        "caminho": larga("caminho", caminho, " ".join(
            f'{i}. {e["titulo"]}: {e["descricao"]} Com {" e ".join(e["ferramentas"])}.' for i, e in enumerate(CFG["etapas"], 1))
            + f' {CFG["automacao"]["texto"]}: {" e ".join(CFG["automacao"]["ferramentas"])}.'),
        "resposta": larga("resposta", resposta, f'Dashboard em {CFG["ferramenta_final"]}: São Paulo vendeu {reais(SP)}. '
                          "Comercial, Financeiro e Lojas agora veem o mesmo número."),
    }
    historia = "\n\n".join(
        f'## {H[k]["titulo"]}\n\n{H[k]["texto"]}\n\n<div align="center">\n\n{img}\n\n</div>' for k, img in cenas.items())

    cards = []
    for i, p in enumerate(CFG["projetos"][:3]):
        alt = f'{p["titulo"]}: {p["descricao"]} Imagem: {p["alt_imagem"]}.'
        pequeno = lambda t, p=p: projeto(p, t, False)
        if i == 0:
            cards.append(figura("projeto-1", lambda t, p=p: projeto(p, t, True), W, alt, p["link"], pequeno))
        else:
            cards.append(figura(f"projeto-{i + 1}", pequeno, HALF, alt, p["link"]))
    outros = "\n".join(f'| [**{p["titulo"]}**]({p["link"]}) | {p["descricao"][0].upper() + p["descricao"][1:]} |' for p in CFG["outros_projetos"])

    (ROOT / "README.md").write_text(f"""<!-- Gerado por scripts/build_profile.py. Não edite aqui: mude config/perfil.json
e o GitHub Action refaz o resto. -->
<div align="center">

{topo}

{botoes}

</div>

{historia}

<sub>{H["nota"]}</sub>

## Projetos

{CFG["projetos_texto"]}

<div align="center">

{cards[0]}<br>{"".join(cards[1:])}

</div>

| Outros projetos | O que você encontra |
|---|---|
{outros}

[Ver todos os repositórios]({L["repositorios"]})

## {C["titulo"]}

<div align="center">

{larga("convite", convite, C["pergunta"])}

{C["texto"]}

{botoes}

</div>
""", encoding="utf-8")
    print("README.md e", len(list(CARDS.glob("*.svg"))), "imagens geradas")


if __name__ == "__main__":
    main()
