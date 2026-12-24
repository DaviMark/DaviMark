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
                  accent="#15803d", soft="#dcfce7", mute="#c4ccd4", on_accent="#ffffff"),
    "escuro": dict(bg="#0d1117", panel="#151b23", edge="#3d444d", text="#f0f6fc", sub="#9198a1",
                   accent="#4ade80", soft="#12351f", mute="#4a525c", on_accent="#0d1117"),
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


# ---------------------------------------------------------------- abertura
def abertura(t, mobile) -> str:
    w, h = (MOB, 452) if mobile else (W, 300)
    x = 28 if mobile else 44
    r = 44 if mobile else 78
    cx, cy = (x + r, 78) if mobile else (w - 44 - r, 116)
    y = 172 if mobile else 88
    photo = (f'<clipPath id="f"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
             f'<image href="{data_uri(ASSETS / "foto.png")}" x="{cx - r}" y="{cy - r}" width="{2 * r}" height="{2 * r}" clip-path="url(#f)"/>'
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{t["edge"]}"/>')
    body = box(M, M, w - 2 * M, h - 2 * M, t["bg"], t["edge"]) + photo
    body += txt(x, y, CFG["nome"], 34 if mobile else 46, t["text"], 700, extra=' letter-spacing="-.8"')
    body += txt(x, y + (30 if mobile else 38), CFG["cargo"], 19 if mobile else 23, t["accent"], 600)
    body += txt(x, y + (60 if mobile else 74), CFG["bio"], 15.5 if mobile else 18, t["sub"])
    body += txt(x, y + (82 if mobile else 100), CFG["local"], 14 if mobile else 15, t["sub"])
    line = 276 if mobile else 212
    body += f'<path d="M{x} {line}H{w - x}" stroke="{t["edge"]}"/>'
    for i, f in enumerate(CFG["fatos"]):
        if mobile:
            fy = line + 36 + i * 48
            body += txt(x, fy, f["destaque"], 18, t["text"], 700) + txt(x, fy + 19, f["texto"], 14, t["sub"])
        else:
            fx = x + i * 250
            body += txt(fx, line + 34, f["destaque"], 21, t["text"], 700) + txt(fx, line + 56, f["texto"], 14, t["sub"])
    return svg(w, h, body)


def botao(rotulo, t, principal) -> str:
    w, h = 40 + len(rotulo) * 9.5, 44
    fill, fg, edge = (t["accent"], t["on_accent"], t["accent"]) if principal else (t["bg"], t["text"], t["edge"])
    return svg(w, h, box(.5, .5, w - 1, h - 1, fill, edge, 8) + txt(w / 2, 27.5, rotulo, 15.5, fg, 600, "middle"))


# ---------------------------------------------------------------- ilustrações das etapas (172 x 124)
# As quatro contam a mesma história: vendas por cidade. Os dados são inventados.
def art_coletar(t) -> str:
    """Três fontes soltas e tortas."""
    def folha(x, y, giro, nome, desenho):
        return (f'<g transform="translate({x} {y}) rotate({giro})">{box(0, 0, 66, 50, t["bg"], t["mute"], 6)}'
                f'{desenho}{txt(33, 42, nome, 11, t["sub"], 500, "middle")}</g>')
    grade = f'<path d="M20 9h26v18h-26zM20 15h26M20 21h26M29 9v18" fill="none" stroke="{t["accent"]}" stroke-width="1.5"/>'
    disco = (f'<path d="M22 12v12c0 5 22 5 22 0v-12M22 18c0 5 22 5 22 0" fill="none" stroke="{t["accent"]}" stroke-width="1.5"/>'
             f'<ellipse cx="33" cy="12" rx="11" ry="4" fill="none" stroke="{t["accent"]}" stroke-width="1.5"/>')
    chaves = txt(33, 25, "{ }", 18, t["accent"], 600, "middle")
    return folha(12, 14, -7, "Planilha", grade) + folha(96, 8, 6, "Banco", disco) + folha(52, 66, 3, "API", chaves)


def art_transformar(t) -> str:
    """Três grafias da mesma cidade viram uma."""
    out = ""
    for i, errado in enumerate(["sao paulo", "S. Paulo", "SÃO PAULO"]):
        y = 24 + i * 21
        out += txt(86, y, errado, 13, t["sub"], anchor="middle")
    out += f'<path d="M86 74v10m-4-4l4 4 4-4" fill="none" stroke="{t["accent"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
    return out + box(36, 90, 100, 26, t["soft"], t["accent"], 6) + txt(86, 107.5, "São Paulo", 13, t["text"], 600, "middle")


def art_modelar(t) -> str:
    """Modelo estrela: a tabela de vendas no centro."""
    out = ""
    for x, y in ((34, 20), (138, 20), (34, 104), (138, 104)):
        out += f'<path d="M86 62L{x} {y}" stroke="{t["mute"]}" stroke-width="1.5"/>'
    for nome, x, y in (("Cliente", 34, 20), ("Produto", 138, 20), ("Cidade", 34, 104), ("Data", 138, 104)):
        out += box(x - 29, y - 12, 58, 24, t["bg"], t["mute"], 6) + txt(x, y + 4, nome, 11.5, t["sub"], 500, "middle")
    return out + box(52, 47, 68, 30, t["soft"], t["accent"], 6) + txt(86, 66.5, "Vendas", 13.5, t["text"], 700, "middle")


def art_mostrar(t) -> str:
    """O dashboard, com a resposta em destaque."""
    out = box(8, 8, 156, 108, t["bg"], t["mute"], 7) + txt(20, 28, "Vendas por cidade", 11.5, t["sub"], 500)
    for i, (nome, larg) in enumerate((("São Paulo", 72), ("Campinas", 46), ("Santos", 30))):
        y = 40 + i * 24
        out += txt(20, y + 11, nome, 11, t["text"] if i == 0 else t["sub"], 600 if i == 0 else 400)
        out += f'<rect x="80" y="{y}" width="{larg}" height="15" rx="3" fill="{t["accent"] if i == 0 else t["mute"]}"/>'
    return out


ARTES = [art_coletar, art_transformar, art_modelar, art_mostrar]


def etapas(t, mobile) -> str:
    # o tracejado corre no sentido do fluxo, para mostrar que os dados andam
    css = ("@keyframes f{to{stroke-dashoffset:-18}}.f{stroke-dasharray:5 4;animation:f 1.6s linear infinite}"
           "@media(prefers-reduced-motion:reduce){.f{animation:none}}")
    seta = f'fill="none" stroke="{t["accent"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"'
    body = ""
    if mobile:
        w, gap, y = MOB, 30, 24
        for i, (e, arte) in enumerate(zip(CFG["etapas"], ARTES)):
            desc, fim = para(28, y + 184, e["descricao"], 14.5, t["sub"], w - 56, 20)
            body += (box(24, y, w - 48, 136, t["panel"], t["edge"], 10) + f'<g transform="translate({w / 2 - 86} {y + 6})">{arte(t)}</g>'
                     + txt(28, y + 162, f'{i + 1}. {e["titulo"]}', 18, t["text"], 700) + desc)
            tx = 28
            for n in e["ferramentas"]:
                body += tool(tx, fim + 10, n, t, 14)
                tx += 44 + len(n) * 7.6
            y = fim + 26
            if i < 3:
                body += f'<path class="f" d="M{w / 2} {y}v{gap - 4}" {seta}/><path d="M{w / 2 - 5} {y + gap - 7}l5 5 5-5" {seta}/>'
                y += gap + 8
        y += 4
        body += f'<path d="M28 {y}H{w - 28}" stroke="{t["edge"]}"/>' + txt(28, y + 28, CFG["automacao"]["texto"], 14.5, t["sub"])
        tx = 28
        for n in CFG["automacao"]["ferramentas"]:
            body += tool(tx, y + 56, n, t, 14)
            tx += 44 + len(n) * 7.6
        h = y + 82
    else:
        w, h, pw, gap = W, 364, 172, 24
        x0 = (w - 4 * pw - 3 * gap) / 2
        for i, (e, arte) in enumerate(zip(CFG["etapas"], ARTES)):
            x = x0 + i * (pw + gap)
            desc, _ = para(x, 206, e["descricao"], 13.5, t["sub"], pw, 19)
            body += (box(x, 26, pw, 136, t["panel"], t["edge"], 10) + f'<g transform="translate({x:g} 32)">{arte(t)}</g>'
                     + txt(x, 185, f'{i + 1}. {e["titulo"]}', 16.5, t["text"], 700) + desc)
            for k, n in enumerate(e["ferramentas"]):
                body += tool(x, 258 + k * 22, n, t)
            if i < 3:
                body += f'<path class="f" d="M{x + pw + 3:g} 94h{gap - 7}" {seta}/><path d="M{x + pw + gap - 8:g} 89l5 5-5 5" {seta}/>'
        body += f'<path d="M{x0:g} 318H{w - x0:g}" stroke="{t["edge"]}"/>' + txt(x0, 342, CFG["automacao"]["texto"], 13.5, t["sub"])
        tx = x0 + pw + gap
        for n in CFG["automacao"]["ferramentas"]:
            body += tool(tx, 342, n, t)
            tx += 44 + len(n) * 7.2
    return svg(w, h, box(M, M, w - 2 * M, h - 2 * M, t["bg"], t["edge"]) + body, css)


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

    L = CFG["links"]
    mail = f'mailto:{L["email"]}'
    topo = figura("abertura", lambda t: abertura(t, False), W,
                  f'{CFG["nome"]}, {CFG["cargo"]}. {CFG["bio"]} {CFG["local"]}. '
                  + "; ".join(f'{f["destaque"]} {f["texto"]}' for f in CFG["fatos"]) + ".",
                  desenho_celular=lambda t: abertura(t, True))
    botoes = [figura(n, lambda t, r=r, p=p: botao(r, t, p), 40 + len(r) * 9.5, r, href)
              for n, r, href, p in (("botao-linkedin", "Falar no LinkedIn", L["linkedin"], True),
                                    ("botao-email", "Enviar e-mail", mail, False))]
    fluxo = figura("etapas", lambda t: etapas(t, False), W,
                   " ".join(f'{i}. {e["titulo"]}: {e["descricao"]} Com {", ".join(e["ferramentas"])}.'
                            for i, e in enumerate(CFG["etapas"], 1))
                   + f' {CFG["automacao"]["texto"]}: {", ".join(CFG["automacao"]["ferramentas"])}.',
                   desenho_celular=lambda t: etapas(t, True))
    cards = []
    for i, p in enumerate(CFG["projetos"][:3]):
        alt = f'{p["titulo"]}: {p["descricao"]} Imagem: {p["alt_imagem"]}.'
        pequeno = lambda t, p=p: projeto(p, t, False)
        if i == 0:
            cards.append(figura("projeto-1", lambda t, p=p: projeto(p, t, True), W, alt, p["link"], pequeno))
        else:
            cards.append(figura(f"projeto-{i + 1}", pequeno, HALF, alt, p["link"]))
    outros = "\n".join(f'- [**{p["titulo"]}**]({p["link"]}): {p["descricao"]}' for p in CFG["outros_projetos"])

    (ROOT / "README.md").write_text(f"""<!-- Gerado por scripts/build_profile.py. Não edite aqui: mude config/perfil.json
e o GitHub Action refaz o resto. -->
<div align="center">

{topo}

{botoes[0]}&nbsp;&nbsp;{botoes[1]}

</div>

## {CFG["etapas_titulo"]}

<div align="center">

{fluxo}

</div>

## Projetos

<div align="center">

{cards[0]}<br>{"".join(cards[1:])}

</div>

{outros}

[Ver todos os repositórios]({L["repositorios"]})

## Vamos conversar

{CFG["contato_texto"]} Me chame no [LinkedIn]({L["linkedin"]}) ou escreva para [{L["email"]}]({mail}).
""", encoding="utf-8")
    print("README.md e", len(list(CARDS.glob("*.svg"))), "imagens geradas")


if __name__ == "__main__":
    main()
