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
                  accent="#15803d", soft="#dcfce7", mute="#c4ccd4", on_accent="#ffffff", alert="#b45309", alert_soft="#fef3c7"),
    "escuro": dict(bg="#0d1117", panel="#151b23", edge="#3d444d", text="#f0f6fc", sub="#9198a1",
                   accent="#4ade80", soft="#12351f", mute="#4a525c", on_accent="#0d1117", alert="#fbbf24", alert_soft="#3a2d0c"),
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


# ---------------------------------------------------------------- enfeites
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


def relatorio(x, y, w, i, t) -> str:
    """Um relatório de cada área: planilha, tabela de sistema e gráfico. Cada um escreve a cidade do seu jeito."""
    area, escrito, valor = AREAS[i]
    tipo = ("Planilha", "Sistema", "Relatório")[i]
    linhas = [("Campinas", .5), (escrito, 1), ("Santos", .33)]
    out = box(x, y, w, 238, t["panel"], t["edge"], 10) + f'<path d="M{x} {y + 38}h{w}" stroke="{t["edge"]}"/>'
    out += txt(x + 14, y + 25, area, 14.5, t["text"], 700) + txt(x + w - 14, y + 25, tipo, 12.5, t["sub"], 400, "end")
    ax, ay, aw = x + 14, y + 52, w - 28
    if i == 0:  # planilha: grade com colunas
        out += f'<rect x="{ax}" y="{ay}" width="{aw}" height="104" fill="{t["bg"]}" stroke="{t["mute"]}"/>'
        out += f'<rect x="{ax}" y="{ay + 52}" width="{aw}" height="26" fill="{t["alert_soft"]}"/>'
        out += f'<path d="M{ax} {ay + 26}h{aw}m0 26h-{aw}m0 26h{aw}M{ax + aw * .5} {ay}v104M{ax + aw * .75} {ay}v104" fill="none" stroke="{t["mute"]}"/>'
        out += txt(ax + 10, ay + 18, "Cidade", 12, t["sub"], 600) + txt(ax + aw * .5 + 9, ay + 18, "Mês", 12, t["sub"], 600) + txt(ax + aw * .75 + 9, ay + 18, "Valor", 12, t["sub"], 600)
    elif i == 1:  # sistema: lista com marcadores
        out += box(ax, ay, aw, 104, t["bg"], t["mute"], 6) + f'<path d="M{ax} {ay + 26}h{aw}" stroke="{t["mute"]}"/>'
        out += "".join(f'<rect x="{ax + 10 + k * 46}" y="{ay + 9}" width="36" height="8" rx="4" fill="{t["accent"] if k == 0 else t["mute"]}"/>' for k in range(3))
        out += f'<rect x="{ax + 5}" y="{ay + 54}" width="{aw - 10}" height="22" rx="4" fill="{t["alert_soft"]}"/>'
    else:  # relatório: barras
        out += box(ax, ay, aw, 104, t["bg"], t["mute"], 6) + txt(ax + 10, ay + 19, "Vendas por cidade", 12, t["sub"], 600)
    for k, (nome, parte) in enumerate(linhas):
        ly, alvo = ay + 44 + k * 26, k == 1
        cor, peso = (t["text"], 700) if alvo else (t["sub"], 400)
        if i == 1:
            out += f'<circle cx="{ax + 15}" cy="{ly - 4}" r="4" fill="{t["alert"] if alvo else t["mute"]}"/>' + txt(ax + 27, ly, nome, 12.5, cor, peso)
        else:
            out += txt(ax + 10, ly, nome, 12.5, cor, peso)
        if i == 2:
            out += f'<rect x="{ax + 84}" y="{ly - 12}" width="{(aw - 96) * parte:.1f}" height="15" rx="3" fill="{t["alert"] if alvo else t["mute"]}"/>'
        else:
            colunas = ((.5, 28), (.75, 34)) if i == 0 else ((.52, 30), (.76, 30))
            out += "".join(f'<rect x="{ax + aw * c + 9:.1f}" y="{ly - 8}" width="{lg}" height="6" rx="3" fill="{t["alert"] if alvo else t["mute"]}"/>' for c, lg in colunas)
    return (out + txt(ax, y + 180, f"Total de {escrito}", 13, t["sub"]) + txt(ax, y + 212, reais(valor), 25, t["text"], 700))


def problema(t, mobile) -> str:
    """Três relatórios, três números para a mesma cidade."""
    w = MOB if mobile else W
    if mobile:
        body = "".join(relatorio(22, 22 + i * 252, MOB - 44, i, t) for i in range(3))
        y = 22 + 3 * 252 + 22
    else:
        body = "".join(relatorio(22.5 + i * 265, 22, 241, i, t) for i in range(3))
        y = 292
    aviso = "Três relatórios, três totais"
    ax = w / 2 - 98
    body += (f'<path d="M{ax} {y - 12}l10 17h-20z" fill="none" stroke="{t["alert"]}" stroke-width="1.8" stroke-linejoin="round"/>'
             f'<path d="M{ax} {y - 6}v5m0 2.5v.5" stroke="{t["alert"]}" stroke-width="1.8" stroke-linecap="round"/>'
             + txt(ax + 20, y + 4, aviso, 15.5, t["alert"], 600))
    return moldura(w, y + 32, body, t)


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


def conferencia(x, y, w, h, t) -> str:
    """As três partes do começo, somadas."""
    out = box(x, y, w, h, t["panel"], t["edge"], 10) + f'<path d="M{x} {y + 38}h{w}" stroke="{t["edge"]}"/>'
    out += txt(x + 16, y + 25, "Conferência", 14.5, t["text"], 700)
    for i, (area, _, valor) in enumerate(AREAS):
        ly = y + 72 + i * 36
        out += (txt(x + 16, ly, area, 14, t["sub"]) + txt(x + w - 16, ly, reais(valor), 14, t["text"], 600, "end")
                + f'<path d="M{x + 16} {ly + 13}h{w - 32}" stroke="{t["edge"]}"/>')
    ty = y + 172
    out += (box(x + 12, ty, w - 24, 70, t["soft"], t["accent"], 8) + txt(x + 26, ty + 23, "São Paulo", 13, t["sub"], 500)
            + txt(x + 26, ty + 54, reais(SP), 23, t["text"], 700))
    return out + certo(x + 25, ty + 96, t) + txt(x + 42, ty + 101, "Os valores batem", 14, t["accent"], 600)


def resultado(t, mobile) -> str:
    """O dashboard e a conferência dos valores."""
    if mobile:
        tela, dh = painel(22, 22, MOB - 44, t, True)
        return moldura(MOB, dh + 350, tela + conferencia(22, dh + 36, MOB - 44, 292, t), t)
    tela, dh = painel(22, 22, 546, t, False)
    return moldura(W, dh + 44, tela + conferencia(582, 22, 212, dh, t), t)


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
        "problema": larga("problema", problema, "Três relatórios com totais diferentes para São Paulo. "
                          + "; ".join(f"{n}, que escreve {e}: {reais(v)}" for n, e, v in AREAS) + "."),
        "solucao": larga("solucao", caminho, " ".join(
            f'{i}. {e["titulo"]}: {e["descricao"]} Com {" e ".join(e["ferramentas"])}.' for i, e in enumerate(CFG["etapas"], 1))
            + f' {CFG["automacao"]["texto"]}: {" e ".join(CFG["automacao"]["ferramentas"])}.'),
        "resultado": larga("resultado", resultado, f'Dashboard em {CFG["ferramenta_final"]}: São Paulo vendeu {reais(SP)}, '
                           f'a soma de {", ".join(f"{reais(v)} ({n})" for n, _, v in AREAS)}.'),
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

{C["texto"]}

{botoes}

</div>
""", encoding="utf-8")
    print("README.md e", len(list(CARDS.glob("*.svg"))), "imagens geradas")


if __name__ == "__main__":
    main()
