#!/usr/bin/env python3
"""Aplica el sistema visual «Ultramar» a los HTML autocontenidos de static/refutaciones/.

Uso:
  python _proyecto/scripts/redisenar_dossieres.py                 # todos los dossieres protegidos
  python _proyecto/scripts/redisenar_dossieres.py <slug> [...]    # solo esos
  python _proyecto/scripts/redisenar_dossieres.py --archivo X.html # un HTML nuevo, in situ

Los dossieres protegidos se leen siempre del commit base, de modo que el resultado es reproducible
y ejecutar el guion dos veces no acumula cambios.

Solo cambia la presentación: el contenido de <style>, los atributos style="", los colores de los SVG
y la carga de fuentes y hojas de estilo. `esqueleto()` elimina exactamente esas partes; manifest.py lo
usa para exigir que todo lo demás (texto, marcado, id, clases, enlaces y scripts) siga idéntico.

Cada color se traduce según la FUNCIÓN que cumple (texto, superficie, borde, relleno), no por parecido:
así cualquier texto cae sobre cualquier superficie con contraste AA. Los valores viven en
static/css/dossier.css.
"""
import json, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CARPETA = "static/refutaciones/"
CABECERA = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:ital,opsz,wght@0,14..32,400..700;1,14..32,400..700'
    '&family=JetBrains+Mono:wght@400;500;600&family=Noto+Naskh+Arabic:wght@400;600&family=Noto+Serif+Hebrew:wght@400;600'
    '&family=Source+Serif+4:ital,opsz,wght@0,8..60,400..700;1,8..60,400..700&display=swap">\n'
    '<link rel="stylesheet" href="../css/dossier.css">\n'
)

# Dossieres cuyo texto nombra el dorado como clave de lectura («resaltadas en dorado»).
ORO_LITERAL = {"surah-4-82-falacia"}

# Dossieres cuyo tono principal era el azul y el dorado, el secundario: el azul pasa a ser el acento.
AZUL_PRINCIPAL = {"canon-biblia-quran", "dilema-mesianico", "jeremias-88-refutacion", "josias-refutacion",
                  "isaias-53-dossier", "de-assumptione-dossier", "refutacion-coran-increado", "angel-del-senor-yahve"}

NOMBRES = {
    "white": "#ffffff", "black": "#000000", "gold": "#ffd700", "red": "#ff0000", "gray": "#808080",
    "grey": "#808080", "silver": "#c0c0c0", "crimson": "#dc143c", "navy": "#000080", "ivory": "#fffff0",
    "goldenrod": "#daa520", "darkred": "#8b0000", "green": "#008000", "blue": "#0000ff", "orange": "#ffa500",
}
RE_COLOR = re.compile(r"#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3,4}\b|(?:rgb|hsl)a?\([^()]*\)|(?<![\w-])(?:"
                      + "|".join(NOMBRES) + r")(?![\w-])", re.I)
RE_VAR = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,\s*((?:[^()]|\([^()]*\))*))?\)")

DECORATIVO = re.compile(r"progress|pbar|prog\b|fill|(?:^|[-_.\s])(?:bar|dot|line|rule|hr|track|marker|node|arrow)(?:$|[-_:\s])|hbars|(?<!part-)divider|thumb|dots?(?:$|[.:])", re.I)
VELO = re.compile(r"overlay|scrim|backdrop|#ov\b|#nov|#nover|toc-ov|\.modal$", re.I)
LATERAL = re.compile(r"side|nav|toc|indice|índice|#sb\b|\.sb\b|sb-|menu|topbar|tabs?\b|migas|bread|kbd|btn|button|toggle", re.I)
FLOTANTE = re.compile(r"toc-panel|dropdown|modal|popup|tooltip|back|bttop|btop|btt\b|volver|toggle|btn|hamburger|kbd|drawer|#toc\b", re.I)
TITULO = re.compile(r"(?:^|[\s>+~])h[1-4](?:[.#:][\w-]+)*$|[-_](?:title|titulo|h1|h2|h3)$|\.(?:title|titulo|ht|htitle|h-title)$", re.I)
PORTADA = re.compile(r"hero|cover|portada|master|banner|header|\.ht\b|\.htitle|(?:^|\s)h1", re.I)
CITA = re.compile(r"verse|quote|cita|scripture|padre-text|patristic|hadith|quran|blockquote|(?:^|[\s.])(?:qt|qb|gr|gk|greek|la|latin|lat|epigraph|epigrafe|gr-lg|padre-block)(?:$|[\s.:,-])", re.I)
CUERPO = re.compile(r"(?:^|[.#\-_])(?:p|td|dd|li|lead|lede|intro|sub|subtitle|subtitulo|desc|description|text|txt|texto|body|summary|resumen)$", re.I)
CTA = re.compile(r"(?:^|[\s.#-])(?:cta|btn|start-btn|hero-btn|cta-btn|btn-primary|start|comenzar)(?:$|[:.])", re.I)
PLENO = re.compile(r"(?:^|[\s,>])(?:html|body|main|section|header|footer|nav|aside|td|th|tr|table|thead|tbody|a|p|span|li|ul|ol)(?:$|[.:#\s])|hero|cover|side|nav|toc|section|main|content|wrap|page|layout|container|footer|header|bar\b|overlay|::", re.I)


# ── Color ────────────────────────────────────────────────────────────────
def leer_color(t):
    """'#abc' | 'rgba(…)' | 'gold' → (h, s, l, alfa, croma_oklab, L_oklab)."""
    t = t.strip().lower()
    t = NOMBRES.get(t, t)
    a = 1.0
    if t.startswith("#"):
        x = t[1:]
        if len(x) in (3, 4):
            x = "".join(c * 2 for c in x)
        r, g, b = (int(x[i:i + 2], 16) / 255 for i in (0, 2, 4))
        if len(x) == 8:
            a = int(x[6:8], 16) / 255
    else:
        n = re.findall(r"-?[\d.]+%?", t[t.index("(") + 1:])
        def num(v, base=1.0):
            return float(v[:-1]) / 100 if v.endswith("%") else float(v) / base
        if len(n) > 3:
            a = num(n[3])
        if t.startswith("rgb"):
            r, g, b = (num(v, 255) for v in n[:3])
        else:
            h, s, l = float(n[0].rstrip("%")) % 360, num(n[1], 100), num(n[2], 100)
            c = (1 - abs(2 * l - 1)) * s
            x, m = c * (1 - abs((h / 60) % 2 - 1)), l - c / 2
            r, g, b = [(c, x, 0), (x, c, 0), (0, c, x), (0, x, c), (x, 0, c), (c, 0, x)][int(h // 60)]
            r, g, b = r + m, g + m, b + m
    mx, mn = max(r, g, b), min(r, g, b)
    d, l = mx - mn, (mx + mn) / 2
    s = 0 if d == 0 else d / (1 - abs(2 * l - 1) or 1)
    h = 0 if d == 0 else 60 * (((g - b) / d) % 6 if mx == r else (b - r) / d + 2 if mx == g else (r - g) / d + 4)
    li = [(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4) for v in (r, g, b)]
    L, M, S = (max(0, k[0] * li[0] + k[1] * li[1] + k[2] * li[2]) ** (1 / 3) for k in (
        (.4122214708, .5363325363, .0514459929), (.2119034982, .6806995451, .1073969566), (.0883024619, .2817188376, .6299787005)))
    ok = .2104542553 * L + .793617785 * M - .0040720468 * S
    ka = 1.9779984951 * L - 2.428592205 * M + .4505937099 * S
    kb = .0259040371 * L + .7827717662 * M - .808675766 * S
    return h, s, l, a, (ka * ka + kb * kb) ** .5, ok


class Dossier:
    def __init__(self, slug, css):
        self.slug = slug
        self.vars = {}
        for m in re.finditer(r"(--[\w-]+)\s*:\s*([^;{}]+)", css):
            self.vars.setdefault(m.group(1), m.group(2).strip())
        self.zona = False  # navegaci?n, portada y etiquetas: siempre con el acento
        self.propio = None
        ac = self.vars.get("--accent")
        if ac and RE_COLOR.fullmatch(self.resolver(ac)):
            self.propio = self.resolver(ac).lower()

    def resolver(self, v, prof=0):
        """Sustituye var(--x) cuando guarda color, fuente o sombra; deja las variables de medidas."""
        def rep(m):
            val = self.vars.get(m.group(1), m.group(2))
            if val is None:
                return m.group(0)
            val = self.resolver(val, prof + 1) if prof < 8 else val
            if RE_COLOR.search(val) or re.search(r"serif|sans|mono|georgia|transparent|gradient|cursive", val, re.I):
                return val
            return m.group(0)
        return RE_VAR.sub(rep, v)

    def familia(self, txt):
        """Familia semántica: '' (neutro), accent, red, green, sky, violet, teal o amber."""
        h, s, l, a, c, L = leer_color(txt)
        if c < (.055 if L > .9 or L < .3 else .07 if L > .76 else .042):
            return ""
        if self.propio == txt.strip().lower():
            return "accent"
        if h < 14 or h >= 325:
            return "red"
        if h < 33 and s > .6 and L > .5:
            return "amber"
        if h < 75:
            if self.slug in ORO_LITERAL or (self.slug in AZUL_PRINCIPAL and not self.zona):
                return "amber"
            return "accent"
        if h < 165:
            return "green"
        if h < 190:
            return "teal"
        if h < 250:
            return "accent" if self.slug in AZUL_PRINCIPAL else "sky"
        return "violet"

    # ── papeles ──
    def texto(self, txt, sel="", tam=None):
        h, s, l, a, c, L = leer_color(txt)
        if a == 0:
            return "transparent"
        if a < .22:
            return "var(--ds-ghost)"  # marcas de agua: siguen siendo casi imperceptibles
        ult = re.split(r"[\s>+~]+", sel.strip())[-1] if sel else ""
        f = self.familia(txt)
        if re.match(r"a(?:$|\.)", ult) and LATERAL.search(sel) and not re.search(r"active|hover|\.act\b|\.on\b|current", sel):
            return "var(--ds-text-2)"  # enlaces de índice en reposo; el acento queda para el activo
        if CTA.search(ult) and L < .4 and not re.search(r"nav|toc|tab|menu|side", sel, re.I):
            return "#ffffff"
        if f and (tam and tam >= 22 or re.search(r"eyebrow|hero|cover|portada|\bh[12]\b[^,]*\s|title\s", sel, re.I)) and f in ("red", "sky", "amber", "teal", "violet") \
                and self.slug not in ORO_LITERAL:
            f = "accent"  # portadas y texto grande usan siempre el acento
        if f and CUERPO.search(ult):
            f = ""
            if L > .76 or L < .4:
                return "var(--ds-text-2)"
        if f and (TITULO.search(sel) or re.match(r"(?:strong|b|em|i)(?:$|[.:])", ult)):
            f = ""
            if not LATERAL.search(sel):
                return "var(--ds-text)"
        if f:
            return f"var(--ds-{f}-text)"
        if a < .55:
            return "var(--ds-text-3)"
        if (L > .86 or L < .36) and a >= .8:
            return "var(--ds-text)"
        if L > .72 or L < .5:
            return "var(--ds-text-2)"
        return "var(--ds-text-3)"

    def relleno(self, txt, sel=""):
        if re.search(r"prog|pbar", sel, re.I):
            return "var(--ds-accent-solid)" if self.familia(txt) else "var(--ds-border)"
        h, s, l, a, c, L = leer_color(txt)
        f = self.familia(txt)
        if f and re.search(r"dot", sel, re.I) and "active" not in sel and L < .45:
            return "var(--ds-border-strong)"
        if f:
            return f"var(--ds-{f}-solid)"
        return "var(--ds-border-strong)"

    def fondo(self, txt, sel, decls):
        h, s, l, a, c, L = leer_color(txt)
        if a == 0:
            return "transparent"
        if VELO.search(sel):
            return "var(--ds-scrim)"
        alto = re.match(r"([\d.]+)px", decls.get("height", "") or decls.get("width", ""))
        ult = re.split(r"[\s>+~]+", sel.strip())[-1] if sel else ""
        if ((DECORATIVO.search(ult) or "hbars" in sel) and "padding" not in decls and not re.search(r"(?:top|nav|side|tool|title)-?bar", sel, re.I)) or (alto and float(alto.group(1)) <= 14):
            return self.relleno(txt, sel)
        if re.match(r"(?:html|body|main|#main|\.main|\.page|\.wrap|\.container|\.content|#content|\.layout|#app)(?:$|[.:])", ult):
            return "var(--ds-bg)"
        if re.search(r"^[.#]?(?:cover|portada)$", ult, re.I):
            return "var(--ds-bg)"
        if re.search(r"^(?:header)?[.#]?(?:hero|header|page-header|topbar|top-bar|navbar|topnav)$", ult, re.I):
            return "var(--ds-surface)"
        f = self.familia(txt)
        if CTA.search(ult) and not re.search(r"nav|toc|tab|menu|side", sel, re.I) and f and a > .6 and .4 < L < .93:
            return "var(--ds-accent-solid)"
        if re.search(r"(?:^|\s)(?:th|thead)\b", sel):
            return "var(--ds-surface-2)"
        if re.search(r":hover|\.active|\.is-active|\.on\b", sel) and not f:
            return "var(--ds-surface-2)"
        if f:
            grande = re.search(r"side|hero|cover|header|footer|toc|(?:^|\s)nav|#sb\b|\.section|(?:^|\s)section|card|panel|group|bar", sel, re.I)
            if grande and (L < .42 or L > .94 or a < .12) and not re.search(r"active|hover|badge|label", sel):
                return "var(--ds-surface)"
            if not re.search(r"red|green|blue|fail|pass|warn|danger|heres", sel) and L < .3:
                return "var(--ds-surface)"
            return f"var(--ds-{f}-tint)"
        if re.match(r"#?(?:fff|ffffff)$", txt.strip().lstrip("#"), re.I):
            return "var(--ds-bg)"
        return "var(--ds-surface)"

    def borde(self, txt, ancho):
        h, s, l, a, c, L = leer_color(txt)
        if a == 0:
            return "transparent"
        f = self.familia(txt)
        if not f:
            return "var(--ds-border)"
        return f"var(--ds-{f}-solid)" if ancho >= 2 and a > .3 else f"var(--ds-{f}-line)"


# ── Análisis CSS ─────────────────────────────────────────────────────────
def partir(txt, sep):
    """Divide por `sep` fuera de paréntesis y cadenas."""
    out, niv, com, ini = [], 0, None, 0
    i = 0
    while i < len(txt):
        ch = txt[i]
        if ch == "\\":
            i += 2
            continue
        if com:
            if ch == com:
                com = None
        elif ch in "\"'":
            com = ch
        elif ch == "(":
            niv += 1
        elif ch == ")":
            niv -= 1
        elif ch == sep and niv == 0:
            out.append(txt[ini:i])
            ini = i + 1
        i += 1
    out.append(txt[ini:])
    return out


def sin_comentarios(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def analizar(css):
    """Árbol [(preludio, hijos | texto_declaraciones)]."""
    out, i, n = [], 0, len(css)
    ini = 0
    com = None
    par = 0
    while i < n:
        ch = css[i]
        if ch == "\\":
            i += 2
            continue
        if com:
            if ch == com:
                com = None
        elif ch in "\"'":
            com = ch
        elif ch == "(":
            par += 1
        elif ch == ")":
            par = max(0, par - 1)
        elif ch == ";" and not par:
            regla = css[ini:i].strip()
            if regla:
                out.append((regla, None))
            ini = i + 1
        elif ch == "{" and not par:
            pre = css[ini:i].strip()
            j, d, q = i + 1, 1, None
            while j < n and d:
                cj = css[j]
                if cj == "\\":
                    j += 2
                    continue
                if q:
                    if cj == q:
                        q = None
                elif cj in "\"'":
                    q = cj
                elif cj == "{":
                    d += 1
                elif cj == "}":
                    d -= 1
                j += 1
            cuerpo = css[i + 1:j - 1]
            anida = re.match(r"@(?:media|supports|(?:-\w+-)?keyframes|layer|container)", pre)
            out.append((pre, analizar(cuerpo) if anida else cuerpo))
            i = j
            ini = j
            continue
        i += 1
    return out


def declaraciones(txt):
    out = []
    for d in partir(txt, ";"):
        if ":" in d:
            p, v = d.split(":", 1)
            p = p.strip()
            out.append((p if p.startswith("--") else p.lower(), " ".join(v.split())))
    return out


def px(v):
    m = re.fullmatch(r"(-?[\d.]+)(px|rem|em|pt)?", v.strip())
    if not m:
        return None
    return float(m.group(1)) * {"px": 1, None: 1, "rem": 16, "em": 16, "pt": 1.333}[m.group(2)]


def tipografia(v, sel):
    b = v.lower()
    if "mono" in b or "courier" in b:
        return "var(--ds-mono)"
    if re.search(r"hebrew|frank|ruhl|sbl|ezra|david", b) and (not TITULO.search(sel) or re.search(r"he[b-]", sel)):
        return "var(--ds-hebrew)"
    if re.search(r"arab|amiri|naskh|scheher", b):
        return "var(--ds-arabic)"
    if v.strip() == "inherit":
        return v
    if CITA.search(sel) and not re.search(r"ref|src|source|fuente|label|lbl|note|name|autor|author|title", sel, re.I):
        return "var(--ds-serif)"
    return "var(--ds-sans)"


def transformar(ds, sel, decls):
    """Devuelve la nueva lista de declaraciones de una regla."""
    mapa = {p: ds.resolver(v) for p, v in decls}
    es_raiz = sel.strip().endswith(":root")
    lateral = bool(LATERAL.search(sel))
    ds.zona = lateral or bool(re.search(r"hero|cover|portada|header|eyebrow|tag|chip|badge|pill|meta|prog|section|part|cap", sel, re.I))
    titulo = bool(TITULO.search(sel)) and not lateral
    pseudo = "::" in sel or re.search(r":(?:before|after)", sel)
    tam = mapa.get("font-size", "").replace("!important", "").strip()
    tpx = px(tam)
    grande = tpx if tpx else 40 if "clamp" in tam else None
    rtl = mapa.get("direction") == "rtl" or re.search(r"(?:^|[.\-_])(?:he|heb|hebrew|hebreo|ar|arab|arabic|arabe)(?:$|[-_:])", sel, re.I)
    fondo_v = mapa.get("background", "") or mapa.get("background-color", "")
    con_fondo = bool(RE_COLOR.search(fondo_v))
    recorte = "text" in mapa.get("background-clip", "") or "text" in mapa.get("-webkit-background-clip", "")
    out = []

    for p, v0 in decls:
        v = ds.resolver(v0)
        imp = " !important" if "!important" in v else ""
        v = v.replace("!important", "").strip()

        if p.startswith("--"):
            # Tras resolver los usos en CSS, estas variables solo las leen los scripts, siempre como color de texto.
            if RE_COLOR.fullmatch(v):
                v = ds.texto(v)
            elif RE_COLOR.search(v):
                v = "none"
            elif re.search(r"serif|sans|mono", v, re.I):
                v = tipografia(v, p)
            out.append((p, v))
            continue
        if p in ("text-shadow", "-webkit-text-stroke", "-webkit-text-fill-color", "background-clip", "-webkit-background-clip"):
            continue
        if p in ("filter", "-webkit-filter") and "shadow" in v:
            continue
        if p == "background-size" or (p == "background-position" and "gradient" in fondo_v):
            continue
        if pseudo and p == "border" and "inset" in mapa and mapa.get("content", "") in ("''", '""'):
            continue  # marcos ornamentales
        if p == "font-style" and rtl and "italic" in v:
            v = "normal"  # el hebreo y el árabe no tienen cursiva
        if p == "box-shadow":
            if v == "none":
                out.append((p, v + imp))
            elif FLOTANTE.search(sel) and not re.search(r"panel|drawer|side|#toc\b", sel, re.I) and not re.search(r"\sa\b", sel):
                out.append((p, "var(--ds-shadow)" + imp))
            continue
        if p in ("color", "caret-color", "text-decoration-color"):
            if recorte:
                continue
            v = RE_COLOR.sub(lambda m: ds.texto(m.group(0), sel, grande), v)
        elif p in ("background", "background-color", "background-image"):
            if recorte:
                continue
            if "gradient" in v:
                if DECORATIVO.search(sel) or (px(mapa.get("height", "x")) or 99) <= 14:
                    cols = [c for c in RE_COLOR.findall(v) if leer_color(c)[3] > .3 and ds.familia(c)]
                    v = ds.relleno(cols[0], sel) if cols else "var(--ds-border)"
                elif pseudo or p == "background-image":
                    v = "none"
                else:
                    cols = [c for c in RE_COLOR.findall(v) if leer_color(c)[3] > .5]
                    if cols:
                        v = ds.fondo(cols[-1], sel, mapa)
                    else:
                        # Sin color opaco es un halo: solo cuenta si es una caja con relleno propio.
                        cols = [c for c in RE_COLOR.findall(v) if ds.familia(c)] if "padding" in mapa else []
                        v = ds.fondo(cols[0], sel, mapa) if cols else "none"
            elif "url(" in v:
                v = "none"
            else:
                v = RE_COLOR.sub(lambda m: ds.fondo(m.group(0), sel, mapa), v)
        elif p.startswith("border") and "radius" not in p and p not in ("border-collapse", "border-spacing"):
            am = re.search(r"([\d.]+)px", v if not p.endswith("color") else mapa.get(p.replace("-color", ""), "1px"))
            ancho = float(am.group(1)) if am else 1
            barra = p in ("border-left", "border-right", "border-inline-start", "border-left-color")
            if p.endswith("-color") and barra:
                ancho = 2
            v = RE_COLOR.sub(lambda m: ds.borde(m.group(0), ancho), v)
            v = re.sub(r"\b(?:double|groove|ridge)\b", "solid", v)
            if ancho > 2:
                v = re.sub(r"[\d.]+px", "2px" if barra else "1px", v, count=1)
                if not barra:
                    v = re.sub(r"-solid\)", "-line)", v)
            elif not barra and p in ("border", "border-top", "border-bottom") and not lateral:
                v = re.sub(r"(?<=\b)(?:1\.5|2)px", "1px", v)
                v = re.sub(r"-solid\)", "-line)", v)
        elif p in ("outline", "outline-color"):
            v = RE_COLOR.sub("var(--ds-accent-solid)", v)
        elif p in ("fill", "stroke", "stop-color"):
            v = RE_COLOR.sub(lambda m: ds.relleno(m.group(0)), v)
        elif p == "scrollbar-color":
            v = "var(--ds-border-strong) transparent"
        elif p == "font-family":
            v = tipografia(v, sel)
        elif p == "font":
            v = re.sub(r"(\S*(?:px|rem|em)\S*)\s+.+$", lambda m: m.group(1) + " " + tipografia(v, sel), v)
        elif p == "font-size":
            if titulo and "brand" not in sel and (tpx is None and "clamp" in v or (tpx or 0) >= 18):
                nivel = "h2" if re.search(r"(?:^|\s)h1$", sel) and tpx and tpx < 28 else "h1" if PORTADA.search(sel) and (tpx is None or tpx >= 28) and not re.search(r"\bh[23]\b|section|sec-", sel) else (
                    "h3" if re.search(r"\bh[34]\b|sub|card|h3", sel) or (tpx or 99) < 20 else "h2")
                v = f"var(--ds-{nivel})"
            elif tpx is not None:
                rel = v.endswith("em") and not v.endswith("rem")
                if tpx < 12 and not rel and not pseudo:
                    v = "12px"
                elif tpx > 64 and not pseudo:
                    v = "clamp(2.25rem, 5vw, 3.5rem)"
        elif p == "letter-spacing":
            e = px(v)
            if e is not None and e > 0:
                em = v.endswith("em") and not v.endswith("rem")
                if titulo:
                    v = "-.018em"
                elif (em and e / 16 > .05) or (not em and e > .6):
                    v = ".04em"
        elif p == "text-transform":
            if v == "uppercase" and (titulo or tpx is None or tpx > 13):
                v = "none"
        elif p in ("font-variant", "font-variant-caps"):
            if "small-caps" in v:
                v = "normal"
        elif p == "font-weight":
            if v in ("800", "900", "bold", "700", "bolder"):
                v = "650" if titulo else "600"
            elif v in ("100", "200", "300", "lighter"):
                v = "400"
            if titulo and v in ("400", "500"):
                v = "600"
        elif p == "text-align":
            if v == "justify":
                v = "start"
        elif p == "border-radius":
            r = px(v)
            if r is not None:
                if 0 < r <= 6:
                    v = "var(--ds-r-s)"
                elif 6 < r < 40:
                    v = "var(--ds-r-m)"
            elif "%" not in v and "0" in v.split():
                v = "var(--ds-r-m)"
        elif p == "opacity":
            # Atenuar texto con opacidad rompe el contraste; el tono apagado ya lo da su color.
            o = px(v)
            if o is not None and .3 <= o < 1 and ({"color", "font-size", "letter-spacing"} & set(mapa) or CUERPO.search(sel)) and not pseudo:
                v = "1"
        elif p == "animation" and "infinite" in v:
            v = "none"
        out.append((p, v + imp))

    nombres = {p for p, _ in out}
    if recorte:
        out.append(("color", "var(--ds-accent-text)"))
    # Una superficie con barra lateral gruesa pasa a tener contorno completo del mismo tono.
    izq = mapa.get("border-left") or mapa.get("border-inline-start")
    if con_fondo and izq and not lateral and not pseudo and re.search(r"[2-9](?:\.\d)?px", izq) and "padding" in nombres:
        c = RE_COLOR.search(izq)
        if c:
            out = [(p, v) for p, v in out if p not in ("border-left", "border-inline-start", "border")]
            out.append(("border", "1px solid " + ds.borde(c.group(0), 1)))
            nombres.add("border")
    if ("border" in nombres or con_fondo) and "padding" in nombres and "border-radius" not in nombres \
            and "none" not in mapa.get("border", "") and not PLENO.search(sel) and not es_raiz:
        r = px((mapa["padding"].split() or ["0"])[0]) or 0
        out.append(("border-radius", "var(--ds-r-m)" if r >= 10 else "var(--ds-r-s)"))
    return out


def css_nuevo(ds, arbol, sangria=""):
    out = []
    for pre, cuerpo in arbol:
        if cuerpo is None:
            if not pre.startswith("@import"):
                out.append(f"{sangria}{pre};")
        elif isinstance(cuerpo, list):
            out.append(f"{sangria}{pre} {{\n{css_nuevo(ds, cuerpo, sangria + '  ')}\n{sangria}}}")
        elif ":first-letter" in pre:
            continue
        else:
            sel = " ".join(pre.split())
            grupos = {}
            # Un grupo de selectores puede mezclar papeles (p. ej. «.card, strong»): se traduce cada uno.
            for s in partir(sel, ","):
                d = tuple(transformar(ds, s.strip(), declaraciones(cuerpo)))
                grupos.setdefault(d, []).append(s.strip())
            for d, sels in grupos.items():
                if d:
                    out.append(f"{sangria}{', '.join(sels)} {{ " + "; ".join(f"{p}: {v}" for p, v in d) + "; }")
    return "\n".join(out)


HEX = {"accent": "#2f49c8", "red": "#c02b3c", "green": "#1f7a48", "sky": "#0e6f9f", "violet": "#7540b8",
       "teal": "#0f7573", "amber": "#a8650f", "": "#c4cad4"}


def _estilo_inline(ds, m):
    q, v = m.group(1), m.group(2)
    cruda = v.replace("&quot;", '"').replace("&#39;", "'")
    d = transformar(ds, "", declaraciones(cruda))
    return f"style={q}" + ";".join(f"{p}:{x}" for p, x in d).replace(q, "'" if q == '"' else '"') + q


RE_SCRIPT = re.compile(r"(<script\b.*?</script>)", re.S | re.I)
RE_FUENTE = re.compile(r'[ \t]*<link\b[^>]*fonts\.g(?:oogleapis|static)\.com[^>]*>[ \t]*\n?', re.I)
RE_INLINE = re.compile(r"""\bstyle=(["'])(.*?)\1""", re.S)
RE_SVG = re.compile(r'\b(fill|stroke|stop-color)="(#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|var\([^)]*\))"')


def redisenar(html, slug):
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I))
    ds = Dossier(slug, sin_comentarios(css))
    partes = RE_SCRIPT.split(html)
    for i, t in enumerate(partes):
        if i % 2:
            continue
        t = re.sub(r"(<style[^>]*>)(.*?)(</style>)",
                   lambda m: f"{m.group(1)}\n{css_nuevo(ds, analizar(sin_comentarios(m.group(2))))}\n{m.group(3)}", t, flags=re.S | re.I)
        t = RE_FUENTE.sub("", t)
        t = RE_INLINE.sub(lambda m: _estilo_inline(ds, m), t)

        def svg(m):
            c = ds.resolver(m.group(2))
            return f'{m.group(1)}="{HEX[ds.familia(c)]}"' if RE_COLOR.fullmatch(c) else m.group(0)
        t = RE_SVG.sub(svg, t)
        partes[i] = t
    html = "".join(partes)
    return html.replace("</head>", CABECERA + "</head>", 1)


def esqueleto(html):
    """El documento sin su presentación; debe ser idéntico antes y después del rediseño."""
    partes = RE_SCRIPT.split(html)
    for i in range(0, len(partes), 2):
        t = re.sub(r"(<style[^>]*>).*?(</style>)", r"\1\2", partes[i], flags=re.S | re.I)
        t = RE_FUENTE.sub("", t)
        t = t.replace('<link rel="stylesheet" href="../css/dossier.css">\n', "")
        t = RE_INLINE.sub('style=""', t)
        partes[i] = RE_SVG.sub(r'\1=""', t)
    return "".join(partes)


def base_commit():
    with open(os.path.join(ROOT, "_proyecto", "PROTECTED_FILES.json"), encoding="utf-8") as f:
        return json.load(f)


def main():
    args = sys.argv[1:]
    if args[:1] == ["--archivo"]:
        for ruta in args[1:]:
            with open(ruta, encoding="utf-8", newline="") as f:
                src = f.read()
            if "../css/dossier.css" in src:
                print("ya rediseñado:", ruta)
                continue
            with open(ruta, "w", encoding="utf-8", newline="") as f:
                f.write(redisenar(src, os.path.basename(ruta)[:-5]))
        return
    prot = base_commit()
    rutas = [p for p in prot["ESTRICTO"] if p.startswith(CARPETA) and (not args or os.path.basename(p)[:-5] in args)]
    for p in rutas:
        src = subprocess.run(["git", "-C", ROOT, "show", f"{prot['base_commit']}:{p}"], capture_output=True, check=True).stdout.decode("utf-8")
        nuevo = redisenar(src, os.path.basename(p)[:-5])
        if esqueleto(nuevo) != esqueleto(src):
            sys.exit(f"{p}: el rediseño alteraría algo más que la presentación; no se escribe nada")
        with open(os.path.join(ROOT, p.replace("/", os.sep)), "w", encoding="utf-8", newline="") as f:
            f.write(nuevo)
    print(f"{len(rutas)} dossieres rediseñados")


if __name__ == "__main__":
    main()
