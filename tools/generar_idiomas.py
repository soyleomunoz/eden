#!/usr/bin/env python3
"""Genera las versiones en inglés (/en/) y portugués (/pt/) del sitio.

index.html (español) es la única fuente. Este script toma sus textos del objeto
I18N y escribe en/index.html y pt/index.html ya traducidos, para que Google vea
cada idioma en su propia dirección:

    https://campingeleden.cl/      español
    https://campingeleden.cl/en/   inglés
    https://campingeleden.cl/pt/   portugués

Uso (desde la raíz del repo):  python3 tools/generar_idiomas.py
Con --revisar solo comprueba que en/ y pt/ estén al día (sale con error si no).

Después de cambiar index.html hay que volver a correrlo. La acción
"Generar idiomas" de GitHub lo hace sola en cada push a main.
Necesita Node.js para leer el objeto I18N.
"""
import html
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SITIO = "https://campingeleden.cl"
IDIOMAS = {
    "en": {"lang": "en", "og": "en_US"},
    "pt": {"lang": "pt-BR", "og": "pt_BR"},
}
OG_ES = "es_CL"
VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
          "meta", "param", "source", "track", "wbr"}


def leer_i18n(fuente):
    """Extrae el objeto I18N de index.html y lo evalúa con Node."""
    ini = fuente.index("var I18N = {")
    i = fuente.index("{", ini)
    # Busca la llave que cierra el objeto, sin contar llaves dentro de textos.
    nivel, j, comilla = 0, i, None
    while j < len(fuente):
        c = fuente[j]
        if comilla:
            if c == "\\":
                j += 2
                continue
            if c == comilla:
                comilla = None
        elif c in "\"'`":
            comilla = c
        elif c == "{":
            nivel += 1
        elif c == "}":
            nivel -= 1
            if nivel == 0:
                break
        j += 1
    objeto = fuente[i:j + 1]
    salida = subprocess.run(
        ["node", "-e", "process.stdout.write(JSON.stringify(" + objeto + "))"],
        capture_output=True, text=True, check=True)
    return json.loads(salida.stdout)


class Mapa(HTMLParser):
    """Ubica cada elemento con data-i / data-ia y dónde empieza y termina."""

    def __init__(self, fuente):
        super().__init__(convert_charrefs=False)
        self.lineas = [0]
        for m in re.finditer("\n", fuente):
            self.lineas.append(m.end())
        self.pila = []
        self.textos = []   # (ini_contenido, fin_contenido, clave)
        self.atributos = []  # (ini_tag, fin_tag, "attr:clave,...")

    def pos(self):
        linea, col = self.getpos()
        return self.lineas[linea - 1] + col

    def handle_starttag(self, tag, attrs):
        ini = self.pos()
        fin = ini + len(self.get_starttag_text())
        d = dict(attrs)
        if d.get("data-ia"):
            self.atributos.append((ini, fin, d["data-ia"]))
        if tag in VACIOS:
            return
        self.pila.append((tag, fin, d.get("data-i")))

    def handle_startendtag(self, tag, attrs):
        ini = self.pos()
        d = dict(attrs)
        if d.get("data-ia"):
            self.atributos.append((ini, ini + len(self.get_starttag_text()), d["data-ia"]))

    def handle_endtag(self, tag):
        if tag in VACIOS:
            return
        for k in range(len(self.pila) - 1, -1, -1):
            if self.pila[k][0] == tag:
                _, fin_ini, clave = self.pila[k]
                del self.pila[k:]
                if clave:
                    self.textos.append((fin_ini, self.pos(), clave))
                return


def traducir_cuerpo(fuente, dic):
    m = Mapa(fuente)
    m.feed(fuente)
    m.close()
    cambios = []
    # Textos: si un elemento traducido contiene otro, manda el de afuera (igual que en el navegador).
    hechos = []
    for ini, fin, clave in sorted(m.textos, key=lambda t: (t[0], -t[1])):
        if any(a <= ini and fin <= b for a, b in hechos):
            continue
        if dic.get(clave) is not None:
            cambios.append((ini, fin, dic[clave]))
            hechos.append((ini, fin))
    for ini, fin, pares in m.atributos:
        if any(a <= ini and fin <= b for a, b in hechos):
            continue
        tag = fuente[ini:fin]
        for par in pares.split(","):
            attr, clave = par.split(":")
            if dic.get(clave) is None:
                continue
            valor = atributo(dic[clave])
            tag, n = re.subn(r'(\s%s=")[^"]*(")' % re.escape(attr),
                             lambda x: x.group(1) + valor + x.group(2), tag, count=1)
            if n == 0:
                tag = tag[:-1].rstrip("/") + ' %s="%s">' % (attr, valor)
        cambios.append((ini, fin, tag))
    for ini, fin, nuevo in sorted(cambios, key=lambda t: t[0], reverse=True):
        fuente = fuente[:ini] + nuevo + fuente[fin:]
    return fuente


def atributo(texto):
    return html.escape(texto, quote=False).replace('"', "&quot;")


def reemplazar(fuente, patron, nuevo, obligatorio=True):
    resultado, n = re.subn(patron, lambda _: nuevo, fuente, count=1)
    if obligatorio and n == 0:
        raise SystemExit("No encontré en index.html: " + patron)
    return resultado


def sin_etiquetas(texto):
    return html.unescape(re.sub(r"<[^>]+>", "", texto)).strip()


def faq_json(dic):
    preguntas = []
    n = 1
    while dic.get("q%d" % n) and dic.get("a%d" % n):
        preguntas.append({"@type": "Question", "name": sin_etiquetas(dic["q%d" % n]),
                          "acceptedAnswer": {"@type": "Answer",
                                             "text": sin_etiquetas(dic["a%d" % n])}})
        n += 1
    return preguntas


def generar(fuente, codigo, dic):
    info = IDIOMAS[codigo]
    url = "%s/%s/" % (SITIO, codigo)
    titulo = atributo(dic["meta_title"])
    desc = atributo(dic["meta_desc"])
    cab, sep, cuerpo = fuente.partition("</head>")
    cab = reemplazar(cab, r'<html lang="[^"]*">', '<html lang="%s">' % info["lang"])
    cab = reemplazar(cab, r"<title>[^<]*</title>", "<title>%s</title>" % titulo)
    cab = reemplazar(cab, r'<meta name="description" content="[^"]*">',
                     '<meta name="description" content="%s">' % desc)
    cab = reemplazar(cab, r'<meta name="keywords" content="[^"]*">\n', "", obligatorio=False)
    cab = reemplazar(cab, r'<link rel="canonical" href="[^"]*">',
                     '<link rel="canonical" href="%s">' % url)
    cab = reemplazar(cab, r'<meta property="og:url" content="[^"]*">',
                     '<meta property="og:url" content="%s">' % url)
    for prop in ("og:title", "twitter:title"):
        cab = reemplazar(cab, r'<meta (property|name)="%s" content="[^"]*">' % prop,
                         '<meta %s="%s" content="%s">' % (
                             "property" if prop.startswith("og") else "name", prop, titulo))
    for prop in ("og:description", "twitter:description"):
        cab = reemplazar(cab, r'<meta (property|name)="%s" content="[^"]*">' % prop,
                         '<meta %s="%s" content="%s">' % (
                             "property" if prop.startswith("og") else "name", prop, desc))
    otros = [OG_ES] + [v["og"] for k, v in IDIOMAS.items() if k != codigo]
    locales = '<meta property="og:locale" content="%s">\n' % info["og"] + "".join(
        '<meta property="og:locale:alternate" content="%s">\n' % o for o in otros)
    cab = reemplazar(cab, r'<meta property="og:locale" content="[^"]*">\n'
                          r'(<meta property="og:locale:alternate" content="[^"]*">\n)*', locales)
    cab = reemplazar(cab, r'var IDIOMA_PAGINA = "es";', 'var IDIOMA_PAGINA = "%s";' % codigo)

    # Datos estructurados en el idioma de la página.
    def ld(m):
        datos = json.loads(m.group(1))
        for nodo in datos.get("@graph", []):
            if nodo.get("@type") == "Campground":
                nodo["description"] = dic["meta_desc"]
            if nodo.get("@type") == "FAQPage":
                preguntas = faq_json(dic)
                if preguntas:
                    nodo["mainEntity"] = preguntas
        return ('<script type="application/ld+json">\n'
                + json.dumps(datos, ensure_ascii=False, indent=2) + "\n</script>")
    cab = re.sub(r'<script type="application/ld\+json">(.*?)</script>', ld, cab,
                 count=1, flags=re.S)

    cuerpo = traducir_cuerpo(cuerpo, dic)
    # Botones de idioma: marca el de esta página.
    cuerpo = re.sub(r'(<button class="idioma"[^>]*data-lang="(\w+)"[^>]*aria-pressed=")(true|false)"',
                    lambda m: m.group(1) + ("true" if m.group(2) == codigo else "false") + '"',
                    cuerpo)
    # Contenido solo para español (correo, etc.).
    cuerpo = re.sub(r'(<[a-z]+)( [^>]*data-solo="es")', r"\1 hidden\2", cuerpo)
    aviso = ("<!-- Archivo generado por tools/generar_idiomas.py a partir de index.html. "
             "No lo edites a mano: cambia index.html y vuelve a generarlo. -->\n")
    cab = cab.replace("<meta charset=\"UTF-8\">\n", "<meta charset=\"UTF-8\">\n" + aviso, 1)
    return cab + sep + cuerpo


def main():
    fuente = (RAIZ / "index.html").read_text(encoding="utf-8")
    i18n = leer_i18n(fuente)
    revisar = "--revisar" in sys.argv
    distintos = []
    for codigo in IDIOMAS:
        nuevo = generar(fuente, codigo, i18n[codigo])
        destino = RAIZ / codigo / "index.html"
        actual = destino.read_text(encoding="utf-8") if destino.exists() else None
        if actual == nuevo:
            continue
        distintos.append(str(destino.relative_to(RAIZ)))
        if not revisar:
            destino.parent.mkdir(exist_ok=True)
            destino.write_text(nuevo, encoding="utf-8")
    if revisar and distintos:
        print("Desactualizados: " + ", ".join(distintos))
        sys.exit(1)
    print(("Actualizados: " + ", ".join(distintos)) if distintos else "Todo al día.")


if __name__ == "__main__":
    main()
