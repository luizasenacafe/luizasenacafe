"""Gera as artes SVG do README (tema: survival horror rural, paleta fria + âmbar).

O GitHub não carrega webfonts em SVG usado como <img>, então todo texto é
convertido em contornos. Requer `pip install fonttools` e, numa pasta de fontes
(argumento 1, padrão tools/fonts), os arquivos do Google Fonts:
  Cinzel.ttf, Oswald.ttf, JetBrainsMono.ttf (variáveis, OFL) e SpecialElite.ttf (Apache 2.0).

Uso: python tools/build_assets.py [pasta_das_fontes]
"""
import math
import random
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tools" / "fonts"
OUT = ROOT / "assets"

BG, PANEL, LINE = "#070a0b", "#0a0f11", "#1f2c2f"
STEEL, PALE, MID, DIM = "#7fa3a8", "#dce7e5", "#a3bcbe", "#5a7074"
AMBER, RED, GREEN = "#d4a94a", "#e0212f", "#86d17f"
GLYPHS = {}  # glifos reutilizados do SVG em construção


def n(v):
    return ("%.1f" % v).rstrip("0").rstrip(".") or "0"


class Font:
    def __init__(self, file, wght=None, reuse=None):
        self.reuse = reuse  # prefixo de id: glifos definidos uma vez em <defs> e repetidos com <use>
        f = TTFont(FONTS / file)
        if wght and "fvar" in f:
            f = instancer.instantiateVariableFont(f, {"wght": wght})
        self.gs, self.cmap = f.getGlyphSet(), f.getBestCmap()
        self.upm, self.hmtx = f["head"].unitsPerEm, f["hmtx"]

    def _glyphs(self, s):
        for ch in s:
            g = self.cmap.get(ord(ch))
            if g is None:
                raise KeyError(f"glifo ausente: {ch!r}")
            yield g

    def width(self, s, size, ls=0):
        sc = size / self.upm
        return sum(self.hmtx[g][0] * sc + ls for g in self._glyphs(s)) - (ls if s else 0)

    def d(self, s, x, y, size, ls=0, anchor="start"):
        w = self.width(s, size, ls)
        x -= {"start": 0, "middle": w / 2, "end": w}[anchor]
        sc = size / self.upm
        pen = SVGPathPen(self.gs, ntos=n)
        for g in self._glyphs(s):
            self.gs[g].draw(TransformPen(pen, (sc, 0, 0, -sc, x, y)))
            x += self.hmtx[g][0] * sc + ls
        return pen.getCommands()

    def t(self, s, x, y, size, fill, ls=0, anchor="start", extra=""):
        if self.reuse:
            x -= {"start": 0, "middle": 0.5, "end": 1}[anchor] * self.width(s, size, ls)
            sc, adv, uses = size / self.upm, 0, []
            for g in self._glyphs(s):
                gid = f"{self.reuse}{g}".replace(".", "_")
                if gid not in GLYPHS:
                    pen = SVGPathPen(self.gs, ntos=lambda v: str(int(round(v))))
                    self.gs[g].draw(TransformPen(pen, (1, 0, 0, -1, 0, 0)))
                    GLYPHS[gid] = pen.getCommands()
                if GLYPHS[gid]:
                    uses.append(f'<use href="#{gid}" x="{n(adv)}"/>')
                adv += self.hmtx[g][0] + ls / sc
            return f'<g transform="translate({n(x)} {n(y)}) scale({sc:.5f})" fill="{fill}"{extra}>{"".join(uses)}</g>'
        return f'<path d="{self.d(s, x, y, size, ls, anchor)}" fill="{fill}"{extra}/>'

    def wrap(self, s, size, maxw):
        lines, cur = [], ""
        for word in s.split():
            trial = f"{cur} {word}".strip()
            if cur and self.width(trial, size) > maxw:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        return lines + [cur]


CINZEL = Font("Cinzel.ttf", 700)
OSW = Font("Oswald.ttf", 500)
OSWB = Font("Oswald.ttf", 600)
OSWL = Font("Oswald.ttf", 400)
MONO = Font("JetBrainsMono.ttf", 500)
TYPE = Font("SpecialElite.ttf", reuse="t")

HALFTONE = ('<pattern id="ht" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
            '<circle cx="3" cy="3" r="1.1" fill="#a9d6dc" opacity=".075"/></pattern>')
RM = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(w, h, title, body, defs="", style=""):
    defs += "".join(f'<path id="{k}" d="{v}"/>' for k, v in GLYPHS.items() if v)
    GLYPHS.clear()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f"<title>{title}</title>\n<defs>{defs}</defs>\n<style>{style}{RM}</style>\n{body}\n</svg>\n")


def save(name, content):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8", newline="\n")
    print(f"{name}: {len(content) / 1024:.1f} KB")


def brackets(w, h, m=14, s=20, color="#3a4f53"):
    return (f'<g fill="none" stroke="{color}" stroke-width="1.5"><path d="M{m} {m + s} V{m} H{m + s}"/>'
            f'<path d="M{w - m - s} {m} H{w - m} V{m + s}"/><path d="M{m} {h - m - s} V{h - m} H{m + s}"/>'
            f'<path d="M{w - m - s} {h - m} H{w - m} V{h - m - s}"/></g>')


def diamond(x, y, r, **kw):
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
    return f'<path d="M{n(x)} {n(y - r)} l{r} {r} -{r} {r} -{r} -{r}z" {attrs}/>'


# ---------------------------------------------------------------- cenário
def pine(x, base, h, w):
    tiers, right = 5, []
    for i in range(1, tiers + 1):
        y = base - h + h * 0.9 * i / tiers
        wr = w / 2 * (0.25 + 0.75 * i / tiers)
        right += [(x + wr, y), (x + wr * 0.45, y - h * 0.015)]
    right = right[:-1]
    pts = [(x, base - h)] + right + [(x + w * 0.05, right[-1][1]), (x + w * 0.05, base + 4), (x - w * 0.05, base + 4),
                                     (x - w * 0.05, right[-1][1])] + [(2 * x - px, py) for px, py in reversed(right)]
    return "M" + " L".join(f"{n(px)} {n(py)}" for px, py in pts) + "Z"


def forest(rng, x0, x1, base, hmin, hmax, step):
    d, x = [], x0
    while x < x1:
        h = rng.uniform(hmin, hmax)
        d.append(pine(x, base + rng.uniform(-4, 6), h, h * rng.uniform(0.32, 0.44)))
        x += rng.uniform(step * 0.55, step * 1.35)
    return "".join(d)


def house(x, base, w, h, roof):
    return (f"M{n(x)} {n(base)} V{n(base - h)} L{n(x - 6)} {n(base - h)} L{n(x + w / 2)} {n(base - h - roof)} "
            f"L{n(x + w + 6)} {n(base - h)} L{n(x + w)} {n(base - h)} V{n(base)}Z")


def village(ox, base):
    """Silhueta original: casario de aldeia e torre de igreja com cruz."""
    d = [house(ox, base, 70, 34, 26), house(ox + 84, base, 54, 28, 22), house(ox + 250, base, 82, 38, 30),
         house(ox + 344, base, 50, 26, 20),
         f"M{ox + 20} {base - 58} v-22 h10 v22z", f"M{ox + 300} {base - 66} v-20 h9 v20z"]
    tx = ox + 168
    d += [house(tx - 26, base, 100, 52, 30),  # nave
          f"M{tx} {base} V{base - 128} h44 V{base}Z",  # torre
          f"M{tx - 5} {base - 128} L{tx + 22} {base - 190} L{tx + 49} {base - 128}Z",  # agulha
          f"M{tx + 20} {base - 214} h4 v10 h8 v4 h-8 v16 h-4 v-16 h-8 v-4 h8z"]  # cruz
    cut = f'<path d="M{tx + 14} {base - 104} a8 8 0 0 1 16 0 v18 h-16z" fill="#16262a"/>'  # vão do sino
    lights = "".join(f'<rect class="w" style="animation-delay:{dl}s" x="{ox + x}" y="{base - y}" width="{w}" height="{h}" fill="{AMBER}"/>'
                     for x, y, w, h, dl in [(14, 24, 7, 9, 0), (270, 28, 8, 10, 1.7), (358, 19, 6, 8, 3.1), (104, 20, 6, 8, 4.3)])
    return f'<path d="{"".join(d)}" fill="#04070a"/>{cut}{lights}'


def header():
    W, H = 1280, 420
    rng = random.Random(4)
    defs = (f'<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
            '<radialGradient id="sky" cx=".78" cy=".3" r=".8"><stop offset="0" stop-color="#1c3136"/>'
            '<stop offset=".4" stop-color="#0c1619"/><stop offset="1" stop-color="#050708"/></radialGradient>'
            f'<linearGradient id="nm" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3f8f7"/>'
            f'<stop offset=".6" stop-color="{PALE}"/><stop offset="1" stop-color="{STEEL}"/></linearGradient>'
            '<linearGradient id="vig" x1="0" x2="1"><stop offset="0" stop-color="#030506" stop-opacity=".9"/>'
            '<stop offset=".6" stop-color="#030506" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="gnd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030506" stop-opacity="0"/>'
            '<stop offset="1" stop-color="#030506"/></linearGradient>'
            f'<linearGradient id="lz" gradientUnits="userSpaceOnUse" x1="1300" y1="0" x2="880" y2="0">'
            f'<stop offset="0" stop-color="{RED}" stop-opacity=".1"/><stop offset="1" stop-color="{RED}" stop-opacity=".95"/></linearGradient>'
            f'<linearGradient id="rl" x1="0" x2="1"><stop offset="0" stop-color="{AMBER}"/><stop offset=".4" stop-color="{STEEL}" stop-opacity=".7"/>'
            f'<stop offset="1" stop-color="{STEEL}" stop-opacity="0"/></linearGradient>'
            '<filter id="b1" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="26"/></filter>'
            '<filter id="b2" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="5"/></filter>'
            + HALFTONE)
    style = (".f{animation:f 26s ease-in-out infinite alternate}.f2{animation-duration:38s;animation-direction:alternate-reverse}"
             "@keyframes f{from{transform:translateX(-70px)}to{transform:translateX(90px)}}"
             ".mo{animation:mo 9s ease-in-out infinite}@keyframes mo{50%{opacity:.5}}"
             ".lz{transform-origin:1300px 318px;animation:lz 11s ease-in-out infinite alternate}"
             "@keyframes lz{0%{transform:rotate(15deg)}35%{transform:rotate(19.5deg)}60%{transform:rotate(17deg)}100%{transform:rotate(23deg)}}"
             ".dt{animation:dt 2.2s ease-in-out infinite}@keyframes dt{50%{opacity:.55}}"
             ".w{animation:w 6s steps(1) infinite}@keyframes w{0%,100%{opacity:.85}47%{opacity:.5}50%{opacity:.9}53%{opacity:.35}56%{opacity:.85}}"
             ".a{opacity:0;animation:a linear infinite}@keyframes a{0%{transform:translate(0,0);opacity:0}15%{opacity:.7}85%{opacity:.4}100%{transform:translate(var(--dx),460px);opacity:0}}")
    ash = "".join(
        f'<circle class="a" style="--dx:{rng.randint(-120, 60)}px;animation-duration:{rng.uniform(11, 22):.1f}s;animation-delay:-{rng.uniform(0, 20):.1f}s" '
        f'cx="{rng.randint(20, W - 20)}" cy="-10" r="{rng.choice([1, 1.2, 1.6, 2])}" fill="#cfe3e4"/>' for _ in range(26))
    title = "HELLO, WORLD"
    size = 86
    tw = CINZEL.width(title, size, 4)
    body = f'''<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<circle class="mo" cx="1010" cy="118" r="120" fill="#9fc9cf" opacity=".3" filter="url(#b1)"/>
<circle cx="1010" cy="118" r="46" fill="#cfe6e8" opacity=".16"/>
<path d="{forest(rng, -20, W + 40, 372, 90, 170, 34)}" fill="#0b1619"/>
<g class="f"><ellipse cx="420" cy="330" rx="520" ry="46" fill="#8fb9bf" opacity=".13" filter="url(#b1)"/></g>
{village(800, 388)}
<path d="{forest(rng, -30, 760, 404, 60, 120, 46)}{forest(rng, 1150, W + 40, 404, 80, 150, 40)}" fill="#04070a"/>
<rect y="330" width="{W}" height="90" fill="url(#gnd)"/>
<g class="f f2"><ellipse cx="900" cy="392" rx="560" ry="38" fill="#a6cdd2" opacity=".16" filter="url(#b1)"/></g>
<rect width="{W}" height="{H}" fill="url(#vig)"/>
<rect width="{W}" height="{H}" fill="url(#ht)"/>
{ash}
<g class="lz"><rect x="880" y="317.4" width="420" height="1.2" fill="url(#lz)"/>
<circle class="dt" cx="880" cy="318" r="9" fill="{RED}" opacity=".75" filter="url(#b2)"/><circle cx="880" cy="318" r="2.6" fill="#ffd9dc"/></g>
{OSW.t("CAPÍTULO 1", 74, 128, 17, AMBER, ls=7)}
<rect x="{n(74 + OSW.width("CAPÍTULO 1", 17, 7) + 22)}" y="121" width="150" height="1" fill="{AMBER}" opacity=".45"/>
{CINZEL.t(title, 70, 222, size, "url(#nm)", ls=4)}
<rect x="74" y="248" width="{n(tw - 8)}" height="1.2" fill="url(#rl)"/>{diamond(74, 248.6, 4, fill=AMBER)}
{OSWL.t("ENGENHEIRA DE PROMPTS   ·   TREINADORA DE IA   ·   DESENVOLVEDORA", 74, 292, 20, PALE, ls=3.6)}
{MONO.t("COMPUTAÇÃO  //  INTELIGÊNCIA ARTIFICIAL  //  FÍSICA", 74, 327, 14, MID, ls=2.4)}
</g>
<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="#1b2a2d"/>
{brackets(W, H, 18, 22, "#42595d")}'''
    save("header.svg", svg(W, H, "Hello, World", body, defs, style))


def footer():
    W, H = 1280, 150
    rng = random.Random(11)
    defs = (f'<clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath>'
            '<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#050708"/>'
            '<stop offset="1" stop-color="#12252a"/></linearGradient>'
            '<filter id="b1" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="18"/></filter>' + HALFTONE)
    style = (".p{animation:p 1.8s steps(1) infinite}@keyframes p{50%{opacity:.2}}"
             ".f{animation:f 30s ease-in-out infinite alternate}@keyframes f{from{transform:translateX(-60px)}to{transform:translateX(60px)}}")
    line = "Game over? Nunca."
    cont = "CONTINUAR"
    cw = OSW.width(cont, 15, 6)
    body = f'''<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#g)"/>
<path d="{forest(rng, -20, 470, 150, 50, 118, 30)}{forest(rng, 810, W + 30, 150, 50, 118, 30)}" fill="#04070a"/>
<g class="f"><ellipse cx="640" cy="140" rx="620" ry="26" fill="#a6cdd2" opacity=".2" filter="url(#b1)"/></g>
<rect width="{W}" height="{H}" fill="url(#ht)"/>
{TYPE.t(line, 640, 66, 30, PALE, anchor="middle")}
<g class="p"><path d="M{n(640 - cw / 2 - 22)} 93 l10 6 -10 6z" fill="{AMBER}"/>{OSW.t(cont, 640, 105, 15, AMBER, ls=6, anchor="middle")}</g>
</g><rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="#1b2a2d"/>'''
    save("footer.svg", svg(W, H, "Game over? Nunca. Continuar.", body, defs, style))


# ---------------------------------------------------------------- títulos
def title(name, num, text, tag):
    W, H = 880, 58
    x = 22
    parts = [OSWB.t(num, x, 37, 21, AMBER, ls=1)]
    x += OSWB.width(num, 21, 1) + 12
    parts.append(f'<path d="M{n(x + 7)} 19 l-7 21 M{n(x + 15)} 19 l-7 21" stroke="{DIM}" stroke-width="1.6" fill="none"/>')
    x += 30
    parts.append(CINZEL.t(text, x, 37.5, 22, PALE, ls=3.2))
    x += CINZEL.width(text, 22, 3.2) + 24
    tagw = MONO.width(tag, 10.5, 2.6)
    tx = W - 24 - tagw
    parts.append(MONO.t(tag, tx, 33, 10.5, DIM, ls=2.6))
    parts.append(diamond(tx - 16, 29.5, 3.5, fill="none", stroke=AMBER, stroke_width=1.2))
    x1 = tx - 34
    span = x1 - x
    defs = (f'<linearGradient id="l" x1="0" x2="1"><stop offset="0" stop-color="{STEEL}" stop-opacity=".75"/>'
            f'<stop offset="1" stop-color="{STEEL}" stop-opacity=".12"/></linearGradient>'
            f'<linearGradient id="s" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#eaf6f6"/>'
            '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
    style = (f".s{{opacity:0;animation:s 6s ease-in-out infinite}}@keyframes s{{0%,100%{{transform:translateX(0);opacity:0}}"
             f"10%{{opacity:1}}60%{{transform:translateX({n(span - 70)}px);opacity:0}}}}")
    body = (f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="7" fill="{PANEL}" stroke="{LINE}"/>'
            f'<rect x="0" y="12" width="3" height="34" fill="{AMBER}"/>' + "".join(parts) +
            f'<rect x="{n(x)}" y="29" width="{n(span)}" height="1" fill="url(#l)"/>'
            f'<rect class="s" x="{n(x)}" y="28.5" width="70" height="2" fill="url(#s)"/>')
    save(f"titles/{name}.svg", svg(W, H, f"{num} / {text}", body, defs, style))


def epigraph(name, text):
    W, H = 880, 46
    tw = TYPE.width(text, 17)
    x0, x1 = 440 - tw / 2 - 26, 440 + tw / 2 + 26
    defs = (f'<linearGradient id="a" x1="0" x2="1"><stop offset="0" stop-color="{STEEL}" stop-opacity="0"/><stop offset="1" stop-color="{STEEL}" stop-opacity=".7"/></linearGradient>'
            f'<linearGradient id="b" x1="0" x2="1"><stop offset="0" stop-color="{STEEL}" stop-opacity=".7"/><stop offset="1" stop-color="{STEEL}" stop-opacity="0"/></linearGradient>')
    body = (f'<rect width="{W}" height="{H}" rx="7" fill="{BG}"/>'
            f'<rect x="60" y="22.5" width="{n(x0 - 60)}" height="1" fill="url(#a)"/><rect x="{n(x1)}" y="22.5" width="{n(W - 60 - x1)}" height="1" fill="url(#b)"/>'
            + diamond(x0, 23, 3.5, fill=AMBER) + diamond(x1, 23, 3.5, fill=AMBER) + TYPE.t(text, 440, 29, 17, MID, anchor="middle"))
    save(f"titles/{name}.svg", svg(W, H, text, body, defs))


def intro():
    W, H = 880, 64
    text = "transformando prompts, código e física em coisas que funcionam"
    size = 18.5
    pw = MONO.width(">_", 17) + 14
    tw = TYPE.width(text, size)
    x0 = (W - pw - tw) / 2
    tx = x0 + pw
    steps = len(text)
    style = (f".cv{{transform:translateX({n(tw + 6)}px);animation:ty 16s steps({steps}) infinite}}"
             f"@keyframes ty{{0%{{transform:translateX(0)}}22%,100%{{transform:translateX({n(tw + 6)}px)}}}}"
             ".cur{animation:bl 1s steps(1) infinite}@keyframes bl{50%{opacity:0}}")
    defs = f'<clipPath id="c"><rect x="{n(tx - 2)}" y="10" width="{n(tw + 22)}" height="44"/></clipPath>'
    body = (f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="7" fill="{PANEL}" stroke="{LINE}"/>'
            + MONO.t(">_", x0, 38, 17, AMBER) + TYPE.t(text, tx, 38.5, size, PALE) +
            f'<g clip-path="url(#c)"><g class="cv"><rect x="{n(tx - 2)}" y="12" width="{n(tw + 30)}" height="40" fill="{PANEL}"/>'
            f'<rect class="cur" x="{n(tx)}" y="22" width="10" height="20" fill="{AMBER}"/></g></g>')
    save("titles/intro.svg", svg(W, H, ">_ " + text, body, defs, style))


def divider():
    W, H = 880, 24
    defs = (f'<linearGradient id="d" x1="0" x2="1"><stop offset="0" stop-color="{STEEL}" stop-opacity="0"/><stop offset=".5" stop-color="{STEEL}"/>'
            f'<stop offset="1" stop-color="{STEEL}" stop-opacity="0"/></linearGradient>')
    body = (f'<rect y="11.5" width="{W}" height="1" fill="url(#d)"/>' + diamond(440, 12, 8, fill=BG, stroke=AMBER, stroke_width=1.5)
            + diamond(419, 12, 4, fill=STEEL) + diamond(461, 12, 4, fill=STEEL))
    save("divider.svg", svg(W, H, "divisor", body, defs))


# ---------------------------------------------------------------- dossiê
ECG = "M0 0 h34 l6 -7 6 7 h12 l5 9 7 -46 8 56 5 -19 h16 l9 -10 10 10 h34 l6 -7 6 7 h12 l5 9 7 -46 8 56 5 -19 h16 l9 -10 10 10 h20"


def about():
    W = 880
    intro_txt = ("Sou engenheira de prompts e treinadora de IA. Avalio respostas de grandes modelos de linguagem, "
                 "anoto dados e documento critérios técnicos. Fora do expediente, construo aplicações e estudo "
                 "o que faz o universo funcionar.")
    fields = [("AGENTE", "engenheira de prompts e treinadora de IA"),
              ("MISSÃO", "crio e testo prompts, reviso respostas e caço padrões de falha e vieses em IA"),
              ("OFICINA", "aplicações web e desktop, com foco em IA local e privacidade"),
              ("ARQUIVOS", "Ciência da Computação, IA e Aprendizado de Máquina, Física"),
              ("OBJETIVO", "IA para descoberta científica, física computacional e computação quântica"),
              ("ITENS DE CURA", "café, animes e boss fights contra questões de cálculo")]
    parts = [MONO.t("ARQUIVO Nº 01  //  DOSSIÊ DA AGENTE", 40, 52, 11, DIM, ls=2.6),
             f'<rect x="40" y="66" width="800" height="1" fill="{LINE}"/>']
    y = 104
    for ln in TYPE.wrap(intro_txt, 17, 500):
        parts.append(TYPE.t(ln, 40, y, 17, PALE))
        y += 28
    # monitor de condição
    mx, my, mw, mh = 588, 86, 252, 158
    parts.append(f'<rect x="{mx}.5" y="{my}.5" width="{mw}" height="{mh}" rx="6" fill="#060b0a" stroke="#22352f"/>'
                 f'<path d="M{mx} {my + 79} h{mw} M{mx + 63} {my} v{mh} M{mx + 126} {my} v{mh} M{mx + 189} {my} v{mh}" stroke="#12201c" fill="none"/>'
                 + MONO.t("CONDIÇÃO", mx + 16, my + 26, 10, DIM, ls=2.6)
                 + f'<circle class="dot" cx="{mx + mw - 20}" cy="{my + 22}" r="3.5" fill="{GREEN}"/>'
                 f'<path class="ecg" pathLength="100" transform="translate({mx + 10} {my + 86})" d="{ECG}" fill="none" stroke="{GREEN}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" filter="url(#g)"/>'
                 f'<path class="ecg" pathLength="100" transform="translate({mx + 10} {my + 86})" d="{ECG}" fill="none" stroke="#d8f5d4" stroke-width="1" stroke-linejoin="round"/>'
                 + OSWB.t("FINE", mx + 16, my + mh - 16, 24, GREEN, ls=3)
                 + MONO.t("CAFÉ EM DIA", mx + mw - 16, my + mh - 18, 9.5, DIM, ls=2, anchor="end"))
    y = max(y, my + mh + 20) + 8
    parts.append(f'<rect x="40" y="{y - 22}" width="800" height="1" fill="{LINE}"/>')
    y += 12
    for label, value in fields:
        parts.append(diamond(44, y - 5, 3.5, fill=AMBER) + OSW.t(label, 58, y, 12.5, AMBER, ls=2.8))
        for ln in TYPE.wrap(value, 15.5, 630):
            parts.append(TYPE.t(ln, 208, y, 15.5, PALE))
            y += 24
        parts.append(f'<path d="M40 {y - 8} H840" stroke="{LINE}" stroke-dasharray="2 5"/>')
        y += 16
    H = int(y + 44)
    # carimbo
    sx, sy = 742, H - 44
    stamp = (f'<g transform="rotate(-9 {sx} {sy})" opacity=".8"><rect x="{sx - 84}" y="{sy - 21}" width="168" height="42" rx="4" fill="{PANEL}" stroke="{AMBER}" stroke-width="2"/>'
             f'<rect x="{sx - 79}" y="{sy - 16}" width="158" height="32" rx="2" fill="none" stroke="{AMBER}" stroke-width=".8"/>'
             + OSWB.t("ACESSO LIBERADO", sx, sy + 6, 15, AMBER, ls=2.4, anchor="middle") + "</g>")
    defs = HALFTONE + '<filter id="g" x="-20%" y="-80%" width="140%" height="260%"><feGaussianBlur stdDeviation="3"/></filter>'
    style = (".ecg{stroke-dasharray:100;animation:e 3.4s linear infinite}@keyframes e{from{stroke-dashoffset:100}to{stroke-dashoffset:-100}}"
             ".dot{animation:b 1.7s steps(1) infinite}@keyframes b{50%{opacity:.15}}")
    body = (f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="12" fill="{PANEL}" stroke="{LINE}"/>'
            f'<rect width="{W}" height="{H}" rx="12" fill="url(#ht)"/>' + brackets(W, H) + "".join(parts) + stamp)
    save("about-card.svg", svg(W, H, "Dossiê", body, defs, style))


# ---------------------------------------------------------------- maleta
def case():
    W, C, COLS, ROWS = 880, 54, 14, 6
    gx, gy = (W - C * COLS) // 2, 106
    H = gy + C * ROWS + 40
    items = [  # nome, rótulo menor, col, lin, larg, alt
        ("PYTHON", "LINGUAGEM", 0, 0, 5, 2), ("JAVASCRIPT", "LINGUAGEM", 5, 0, 5, 2), ("TYPESCRIPT", "LINGUAGEM", 10, 0, 4, 2),
        ("REACT", "INTERFACE", 0, 2, 4, 2), ("ELECTRON", "DESKTOP", 4, 2, 4, 2), ("HTML", "", 8, 2, 3, 1), ("CSS", "", 11, 2, 3, 1),
        ("C", "", 8, 3, 2, 1), ("C++", "", 10, 3, 2, 1), ("VITE", "", 12, 3, 2, 1),
        ("SQLITE", "BANCO", 0, 4, 3, 2), ("MYSQL", "BANCO", 3, 4, 3, 2), ("GIT", "VERSÃO", 6, 4, 2, 2), ("GITHUB", "REMOTO", 8, 4, 3, 2),
        ("LINUX", "", 11, 4, 3, 1), ("CAFÉ", "", 11, 5, 3, 1)]
    assert sum(w * h for *_, w, h in items) == COLS * ROWS
    N, SLOT = len(items), 1.3
    parts = []
    # corpo da maleta
    parts.append(f'<path d="M370 40 v-14 a12 12 0 0 1 12 -12 h116 a12 12 0 0 1 12 12 v14" fill="none" stroke="#2c3f43" stroke-width="7" stroke-linecap="round"/>'
                 f'<rect x="1" y="38" width="{W - 2}" height="{H - 39}" rx="14" fill="url(#bd)" stroke="#2c3f43" stroke-width="2"/>'
                 f'<rect x="10" y="47" width="{W - 20}" height="{H - 57}" rx="8" fill="none" stroke="#182326"/>'
                 f'<rect width="{W}" height="{H}" rx="14" fill="url(#ht)"/>')
    for lx in (200, W - 244):  # fechos
        parts.append(f'<rect x="{lx}" y="31" width="44" height="16" rx="3" fill="#121c1f" stroke="#3a4f53"/><rect x="{lx + 16}" y="35" width="12" height="8" rx="1.5" fill="{AMBER}" opacity=".8"/>')
    parts.append(MONO.t("MALETA  //  TAM. L", gx, 84, 11, MID, ls=2.6))
    parts.append(MONO.t(f"{COLS * ROWS}/{COLS * ROWS} ESPAÇOS", gx + C * COLS, 84, 11, AMBER, ls=2.6, anchor="end"))
    # grade
    grid = "".join(f"M{gx + i * C} {gy} v{C * ROWS}" for i in range(COLS + 1)) + "".join(f"M{gx} {gy + j * C} h{C * COLS}" for j in range(ROWS + 1))
    parts.append(f'<rect x="{gx}" y="{gy}" width="{C * COLS}" height="{C * ROWS}" fill="#060a0b"/><path d="{grid}" stroke="#15201f" fill="none"/>')
    for i, (name, sub, c, r, w, h) in enumerate(items):
        x, y, iw, ih = gx + c * C + 3, gy + r * C + 3, w * C - 6, h * C - 6
        herb = name == "CAFÉ"
        col = GREEN if herb else PALE
        parts.append(f'<rect x="{x}" y="{y}" width="{iw}" height="{ih}" rx="3" fill="url(#it)" stroke="{"#2f5a3a" if herb else "#2d4145"}"/>'
                     f'<path d="M{x + 5} {y + 13} v-8 h8" fill="none" stroke="{GREEN if herb else STEEL}" stroke-width="1.3"/>'
                     f'<path d="M{x + iw - 13} {y + ih - 5} h8 v-8" fill="none" stroke="#2d4145" stroke-width="1.3"/>')
        cx = x + iw / 2
        if h == 2:
            size = 25 if w >= 4 else (21 if w == 3 else 19)
            parts.append(OSWB.t(name, cx, y + ih / 2 + 5, size, col, ls=2.6, anchor="middle"))
            parts.append(MONO.t(sub, cx, y + ih / 2 + 27, 8.5, DIM, ls=2.4, anchor="middle"))
        elif herb:
            parts.append(OSWB.t("CAFÉ", cx - 20, y + ih / 2 + 6.5, 16, col, ls=2.2, anchor="middle")
                         + MONO.t("x99", cx + 38, y + ih / 2 + 5.5, 11, GREEN, ls=1, anchor="middle"))
        else:
            parts.append(OSWB.t(name, cx, y + ih / 2 + 6.5, 16, col, ls=2.2, anchor="middle"))
        parts.append(f'<rect class="sel" style="animation-delay:{n(i * SLOT)}s" x="{x - 1}" y="{y - 1}" width="{iw + 2}" height="{ih + 2}" rx="4" fill="{AMBER}" fill-opacity=".07" stroke="{AMBER}" stroke-width="1.6"/>')
    parts.append(MONO.t("TUDO ORGANIZADO. NADA SOBRANDO.", W / 2, H - 16, 9.5, DIM, ls=3, anchor="middle"))
    pct = 100 / N
    style = f".sel{{opacity:0;animation:sel {n(N * SLOT)}s steps(1) infinite}}@keyframes sel{{0%{{opacity:1}}{pct:.2f}%,100%{{opacity:0}}}}"
    defs = ('<linearGradient id="bd" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0e1618"/><stop offset="1" stop-color="#080c0d"/></linearGradient>'
            '<linearGradient id="it" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#131d20"/><stop offset="1" stop-color="#0b1214"/></linearGradient>' + HALFTONE)
    save("case.svg", svg(W, H, "Maleta de equipamentos", "".join(parts), defs, style))


if __name__ == "__main__":
    header()
    intro()
    for args in [("about", "01", "SOBRE", "DOSSIÊ DA AGENTE"), ("skills", "02", "ARSENAL", "MALETA"),
                 ("projects", "03", "MISSÕES", "PEDIDOS DO MERCADOR"), ("learning", "04", "FORMAÇÃO", "APRIMORAMENTOS"),
                 ("stats", "05", "STATUS", "CONDIÇÃO"), ("arcade", "06", "GALERIA DE TIRO", "ARCADE"),
                 ("contact", "07", "CONTATO", "RÁDIO")]:
        title(*args)
    epigraph("epi-skills", "Cada ferramenta no seu espaço da maleta")
    epigraph("epi-projects", "O que vai levar, forasteiro?")
    epigraph("epi-learning", "Três aprimoramentos em andamento")
    epigraph("epi-contact", "Canal aberto. Câmbio.")
    about()
    case()
    divider()
    footer()
