"""Genera app/static/css/movil.css: en el celular agranda los textos pequeños de styles.css.

El diseño de escritorio copia las proporciones del póster (textos de 8 a 11 px). En una pantalla de
celular eso queda ilegible, así que aquí se recorre cada regla con un tamaño de letra menor de 12 px
y se escribe una versión más grande dentro de @media (max-width: 600px). Después de este bloque
automático va el bloque escrito a mano (MANUAL) con los arreglos de diseño para el celular.

Uso:  python tools/generar_css_movil.py
"""
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ORIGEN = RAIZ / "app/static/css/styles.css"
DESTINO = RAIZ / "app/static/css/movil.css"
MANUAL = RAIZ / "tools/movil_manual.css"


def reglas_de_primer_nivel(css):
    """Devuelve (selector, cuerpo) de las reglas que no están dentro de @media u otros @bloques."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    i, nivel, inicio, salida = 0, 0, 0, []
    selector = ""
    while i < len(css):
        c = css[i]
        if c == "{":
            if nivel == 0:
                selector = css[inicio:i].strip()
                cuerpo_ini = i + 1
            nivel += 1
        elif c == "}":
            nivel -= 1
            if nivel == 0:
                if not selector.startswith("@"):
                    salida.append((selector, css[cuerpo_ini:i]))
                inicio = i + 1
        i += 1
    return salida


def nuevo_tamano(px):
    return max(11.0, round(px * 1.22, 1))


def main():
    lineas = []
    for selector, cuerpo in reglas_de_primer_nivel(ORIGEN.read_text(encoding="utf-8")):
        m = re.search(r"font-size:\s*([\d.]+)px", cuerpo)
        if not m:
            continue
        px = float(m.group(1))
        if px >= 12:
            continue
        sel = " ".join(selector.split())
        lineas.append(f"  {sel} {{ font-size: {nuevo_tamano(px):g}px; }}")
    texto = ("/* Archivo generado por tools/generar_css_movil.py: no editar a mano (editar tools/movil_manual.css). */\n"
             "@media (max-width: 600px) {\n" + "\n".join(lineas) + "\n}\n\n" + MANUAL.read_text(encoding="utf-8"))
    DESTINO.write_text(texto, encoding="utf-8")
    print(f"{len(lineas)} reglas de texto agrandadas -> {DESTINO.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
