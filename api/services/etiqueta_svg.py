import base64
import io
import logging
import os
import textwrap
from functools import lru_cache
from xml.sax.saxutils import escape

from django.conf import settings
from lxml import etree
from PIL import Image

logger = logging.getLogger(__name__)

# Proporción de la etiqueta real: 90 mm x 40 mm (2.25 : 1)
ANCHO = 900  # con columna derecha (rombo, pictogramas o estructura)
ANCHO_SIN_COLUMNA = 500  # sin nada a la derecha, la etiqueta no se queda con espacio vacío
ALTO = 400
MM_POR_PX = 0.1  # 900 px = 90 mm
ALTO_ETIQUETA_MM = 40

# Columna derecha: estructura arriba; rombo a la izquierda y pictogramas a la derecha, abajo
ESTRUCTURA_X, ESTRUCTURA_Y, ESTRUCTURA_ANCHO, ESTRUCTURA_ALTO = 640, 18, 230, 100
ROMBO_X, ROMBO_Y, ROMBO_ESCALA = 470, 128, 0.95  # rombo de 200 unidades -> 190 px
PICTOS_X, PICTOS_Y = 668, 140  # 668: a la derecha del rombo (que llega hasta x=660)
PICTO_TAMANO, PICTO_PASO = 70, 74
PICTOS_COLUMNAS, PICTOS_MAX = 3, 9

# Pictograma (id del frontend) -> archivo en MEDIA_ROOT (mismo orden que el catálogo del frontend)
PICTOGRAMAS_ARCHIVOS = {
    "toxico": "image7.png",
    "peligro-salud": "image2.png",
    "flamable": "image3.png",
    "medio-ambiente": "image4.png",
    "grave-salud": "image5.png",
    "corrosivo": "image6.png",
    "oxidante": "image1.png",
    "gas-presion": "image8.png",
    "explosivo": "image9.png",
}

# Riesgos específicos del rombo -> abreviatura (igual que en el frontend)
ABREVIATURA_ESPECIFICA = {
    "radioactivo": "R",
    "corrosivo": "COR",
    "biologico": "BIO",
    "epidemiologico": "Xn Nocivo",
    "reacciona-agua": "W",
    "oxidante": "OX",
    "acido": "ACID",
    "criogenico": "CRYO",
    "asfixiante": "SA",
}

FUENTE = "Helvetica, Arial, sans-serif"


def recortar_texto(texto, maximo):
    """Recorta el texto a `maximo` caracteres, en el último espacio si es posible, con «…»."""
    texto = str(texto)
    if len(texto) <= maximo:
        return texto
    corte = texto[: maximo - 1]
    espacio = corte.rfind(" ")
    if espacio > maximo * 0.6:
        corte = corte[:espacio]
    return corte.rstrip(" ,.;:") + "…"


def _formula_legible(formula):
    # Los subíndices Unicode se pasan a dígitos normales, igual que en el PDF
    return formula.translate(str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789"))


@lru_cache(maxsize=16)
def _pictograma_data_uri(pictograma_id):
    """Lee la imagen de MEDIA_ROOT, la reduce a 256 px y la devuelve como data URI PNG."""
    archivo = PICTOGRAMAS_ARCHIVOS.get(pictograma_id)
    if not archivo:
        return None

    ruta = os.path.join(settings.MEDIA_ROOT, archivo)
    try:
        with Image.open(ruta) as img:
            img = img.convert("RGBA")
            img.thumbnail((300, 300), Image.LANCZOS)
            # Se aplana sobre blanco: el PDF no respeta la transparencia y saldría negro
            fondo = Image.new("RGBA", img.size, (255, 255, 255, 255))
            fondo.alpha_composite(img)
            buffer = io.BytesIO()
            fondo.convert("RGB").save(buffer, format="PNG", optimize=True)
    except OSError:
        logger.warning("No se encontró el pictograma %s en %s", pictograma_id, ruta)
        return None

    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")


def _nivel(valor):
    try:
        return max(0, min(4, int(valor)))
    except (TypeError, ValueError):
        return "–"


CENTRO_ESPECIFICOS = 155  # el bloque de riesgos se centra un poco abajo del cuadrante blanco
SEPARACION_ESPECIFICOS = 6  # espacio entre abreviaturas de una misma fila
ANCHO_LETRA = 0.72  # ancho estimado de una letra en negrita, en múltiplos del tamaño


def _disposicion_especificos(especiales):
    """
    Calcula la letra y la posición de cada riesgo específico dentro del cuadrante blanco.
    Cada fila se mide con sus propias abreviaturas, según el ancho real del rombo en esa altura.
    Con 1 o 2 riesgos van en una columna; con más, en dos columnas.
    Devuelve (tamaño_letra, [(x, y, texto), ...]).
    """
    n = len(especiales)
    if n == 0:
        return 0, []

    cols = 1 if n <= 2 else 2
    filas = [especiales[i:i + cols] for i in range(0, n, cols)]

    def ajustar(tamano):
        separacion = tamano * 1.15
        inicio = CENTRO_ESPECIFICOS - (len(filas) * separacion) / 2 + tamano * 0.8
        for indice, fila in enumerate(filas):
            y = inicio + indice * separacion
            # Semiancho del rombo en la parte alta y baja de la fila
            semiancho = 50 - max(abs(y - 150), abs(y - 0.7 * tamano - 150))
            anchos = [ANCHO_LETRA * tamano * len(texto) for texto in fila]
            total = sum(anchos) + (SEPARACION_ESPECIFICOS if len(fila) > 1 else 0)
            if total > 2 * (semiancho - 1):
                return None
        return inicio, separacion

    tamano = 19.0
    ajuste = None
    while tamano >= 6:
        ajuste = ajustar(tamano)
        if ajuste:
            break
        tamano -= 0.5
    if not ajuste:
        tamano = 6.0
        ajuste = ajustar(tamano) or (
            CENTRO_ESPECIFICOS - (len(filas) * tamano * 1.15) / 2 + tamano * 0.8,
            tamano * 1.15,
        )

    inicio, separacion = ajuste
    posiciones = []
    for indice, fila in enumerate(filas):
        y = inicio + indice * separacion
        anchos = [ANCHO_LETRA * tamano * len(texto) for texto in fila]
        total = sum(anchos) + (SEPARACION_ESPECIFICOS if len(fila) > 1 else 0)
        x = 100 - total / 2
        for texto, ancho in zip(fila, anchos):
            posiciones.append((x + ancho / 2, y, texto))
            x += ancho + SEPARACION_ESPECIFICOS
    return tamano, posiciones


def _texto_especificos(especiales):
    tamano, posiciones = _disposicion_especificos(especiales)
    return "".join(
        f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="middle" font-family="{FUENTE}" '
        f'font-size="{tamano:.1f}" font-weight="700" fill="#111111">{escape(texto)}</text>'
        for x, y, texto in posiciones
    )


def _rombo_svg(valores):
    """
    Rombo NFPA 704 dibujado en un cuadro de 200 unidades, escalado a 140 px.
    Misma geometría que el RomboSVG del frontend.
    """
    especiales = [
        ABREVIATURA_ESPECIFICA[i]
        for i in valores.get("especial", [])
        if i in ABREVIATURA_ESPECIFICA
    ]

    def poligono(cx, cy):
        return f"{cx},{cy - 50} {cx + 50},{cy} {cx},{cy + 50} {cx - 50},{cy}"

    cuadrantes = [
        # (cx, cy, color, color_texto, nombre, nivel)
        (100, 50, "#dc2626", "#ffffff", "Inflamabilidad", _nivel(valores.get("inflamabilidad"))),
        (50, 100, "#1d4ed8", "#ffffff", "Salud", _nivel(valores.get("salud"))),
        (150, 100, "#facc15", "#111111", "Reactividad", _nivel(valores.get("reactividad"))),
    ]

    partes = []
    for cx, cy, color, color_texto, nombre, nivel in cuadrantes:
        partes.append(
            f'<polygon points="{poligono(cx, cy)}" fill="{color}" stroke="#111111" stroke-width="3"/>'
            f'<text x="{cx}" y="{cy - 8}" text-anchor="middle" font-family="{FUENTE}" '
            f'font-size="8" font-weight="600" fill="{color_texto}">{escape(nombre)}</text>'
            f'<text x="{cx}" y="{cy + 18}" text-anchor="middle" font-family="{FUENTE}" '
            f'font-size="26" font-weight="700" fill="{color_texto}">{nivel}</text>'
        )

    # Riesgos específicos (blanco, abajo) en dos columnas
    partes.append(
        f'<polygon points="{poligono(100, 150)}" fill="#ffffff" stroke="#111111" stroke-width="3"/>'
    )
    partes.append(_texto_especificos(especiales))

    partes.append(
        '<polygon points="100,0 200,100 100,200 0,100" fill="none" stroke="#111111" stroke-width="3"/>'
    )

    return (
        f'<g transform="translate({ROMBO_X},{ROMBO_Y}) scale({ROMBO_ESCALA})">'
        + "".join(partes)
        + "</g>"
    )


def _pictogramas_svg(pictogramas):
    """Hasta 9 pictogramas en cuadrícula de 3 columnas, de 64 px cada uno."""
    partes = []
    for indice, pictograma_id in enumerate(pictogramas[:PICTOS_MAX]):
        data_uri = _pictograma_data_uri(pictograma_id)
        if not data_uri:
            continue
        columna = indice % PICTOS_COLUMNAS
        fila = indice // PICTOS_COLUMNAS
        x = PICTOS_X + columna * PICTO_PASO
        y = PICTOS_Y + fila * PICTO_PASO
        partes.append(
            f'<image x="{x}" y="{y}" width="{PICTO_TAMANO}" height="{PICTO_TAMANO}" '
            f'preserveAspectRatio="xMidYMid meet" xlink:href="{data_uri}"/>'
        )
    return "".join(partes)


SVG_NS = "{http://www.w3.org/2000/svg}"
# Atributos del <svg> raíz que la etiqueta controla (no se copian al grupo)
_ATRIBUTOS_DE_CAJA = {"width", "height", "viewBox", "x", "y", "preserveAspectRatio", "transform"}


def _numero(valor, por_defecto):
    try:
        return float(str(valor).replace("px", "").strip())
    except (TypeError, ValueError):
        return por_defecto


def _transformacion_de_caja(x, y, ancho, alto, viewbox):
    """Transformación SVG que lleva el contenido de un <svg> anidado a su caja (escala uniforme, centrada)."""
    if viewbox:
        minx, miny, vw, vh = (float(v) for v in viewbox.replace(",", " ").split())
    else:
        minx, miny, vw, vh = 0.0, 0.0, ancho, alto
    if vw <= 0 or vh <= 0 or ancho <= 0 or alto <= 0:
        return f"translate({x:.3f},{y:.3f})"
    escala = min(ancho / vw, alto / vh)
    dx = x + (ancho - vw * escala) / 2
    dy = y + (alto - vh * escala) / 2
    return f"translate({dx:.3f},{dy:.3f}) scale({escala:.6f}) translate({-minx:.3f},{-miny:.3f})"


def _aplanar_svgs_anidados(elemento):
    """
    svglib no dibuja bien los <svg> dentro de otros <svg> (que trae el SVG de CAS).
    Cada uno pasa a ser un <g> con la transformación de su caja, para dejar un solo nivel.
    """
    for hijo in list(elemento):
        if not isinstance(hijo.tag, str):
            continue
        if hijo.tag == SVG_NS + "svg":
            vista = hijo.get("viewBox")
            vw = float(vista.replace(",", " ").split()[2]) if vista and len(vista.split()) >= 4 else 0.0
            vh = float(vista.replace(",", " ").split()[3]) if vista and len(vista.split()) >= 4 else 0.0
            transformacion = _transformacion_de_caja(
                _numero(hijo.get("x"), 0.0),
                _numero(hijo.get("y"), 0.0),
                _numero(hijo.get("width"), vw),
                _numero(hijo.get("height"), vh),
                vista,
            )
            existente = hijo.get("transform")
            hijo.tag = SVG_NS + "g"
            hijo.set("transform", f"{transformacion} {existente}" if existente else transformacion)
            for atributo in ("x", "y", "width", "height", "viewBox", "preserveAspectRatio"):
                hijo.attrib.pop(atributo, None)
        _aplanar_svgs_anidados(hijo)


def _estructura_svg(svg_estructura):
    """
    La estructura de CAS (SVG) se dibuja dentro de la columna derecha de la etiqueta:
    sus <svg> anidados se aplanan a grupos con transform, escalados y centrados en la caja.
    Así se ve igual en el navegador y en el PDF.
    """
    try:
        raiz = etree.fromstring(svg_estructura.strip().encode("utf-8"))
    except etree.XMLSyntaxError:
        logger.warning("La estructura química no es un SVG válido; no se dibuja.")
        return ""
    if raiz.tag != SVG_NS + "svg":
        return ""

    vista = raiz.get("viewBox")
    partes = vista.replace(",", " ").split() if vista else []
    if len(partes) == 4:
        minx, miny, vw, vh = (float(v) for v in partes)
    else:
        minx, miny = 0.0, 0.0
        vw, vh = _numero(raiz.get("width"), 0.0), _numero(raiz.get("height"), 0.0)
    if vw <= 0 or vh <= 0:
        return ""

    _aplanar_svgs_anidados(raiz)

    # Los estilos del <svg> raíz (stroke, fill, fuente) van a un grupo contenedor.
    estilos = " ".join(
        f'{nombre}="{valor}"'
        for nombre, valor in raiz.attrib.items()
        if nombre not in _ATRIBUTOS_DE_CAJA and not nombre.startswith("{") and nombre != "xmlns"
    )
    transformacion = _transformacion_de_caja(
        ESTRUCTURA_X, ESTRUCTURA_Y, ESTRUCTURA_ANCHO, ESTRUCTURA_ALTO, f"{minx} {miny} {vw} {vh}"
    )
    contenido = "".join(etree.tostring(hijo, encoding="unicode") for hijo in raiz)
    return f'<g transform="{transformacion}" {estilos}>{contenido}</g>'


def _bloque_recomendaciones(texto, y_inicio, ancho):
    """
    Recomendaciones completas, ajustadas en líneas bajo los datos.
    Devuelve (svg, y de la última línea). Ocupa el ancho disponible de la etiqueta
    (con 900 px caben 110 caracteres por línea).
    """
    caracteres_por_linea = max(20, int((ancho - 72) / 7.53))
    lineas = textwrap.wrap(texto, width=caracteres_por_linea) or [""]
    partes = [
        f'<text x="36" y="{y_inicio}" font-family="{FUENTE}" font-size="16" '
        f'font-weight="700" fill="#374151">Recomendaciones:</text>'
    ]
    for indice, linea in enumerate(lineas):
        y = y_inicio + 24 + indice * 17
        partes.append(
            f'<text x="36" y="{y}" font-family="{FUENTE}" font-size="14" '
            f'fill="#374151">{escape(linea)}</text>'
        )
    return "".join(partes), y_inicio + 24 + (len(lineas) - 1) * 17


def generar_etiqueta(tipo_texto, label):
    """
    Dibuja la etiqueta como SVG: datos a la izquierda; rombo, pictogramas y
    estructura (si existe) a la derecha. Las recomendaciones van completas bajo
    los datos y la etiqueta crece en alto si no caben.
    Devuelve (svg, ancho_px, alto_px).
    """
    nombre = escape(label["name"][:18])
    formula = escape(f'Fórmula: {_formula_legible(label["formula"])[:24]}')
    encabezado = escape(f'{tipo_texto} | {label["sampleId"]}')
    preparado = escape(f'{label["fechaTexto"]}: {label["preparedDate"]}')
    caduca = escape(f'Caduca: {label.get("caducidad", "")}')

    lineas_extra = []
    for indice, detalle in enumerate(label["datos_extra"][:4]):
        y = 292 + indice * 30
        lineas_extra.append(
            f'<text x="36" y="{y}" font-family="{FUENTE}" font-size="17" fill="#374151">'
            f'{escape(recortar_texto(detalle, 44))}</text>'
        )

    partes_derecha = []
    if label.get("imagen"):
        partes_derecha.append(_estructura_svg(label["imagen"]))
    if label.get("rombo"):
        partes_derecha.append(_rombo_svg(label["rombo"]))
    if label.get("pictogramas"):
        partes_derecha.append(_pictogramas_svg(label["pictogramas"]))

    # Sin rombo, pictogramas ni estructura no hay columna derecha: la etiqueta es más angosta
    ancho = ANCHO if partes_derecha else ANCHO_SIN_COLUMNA

    bloque_recomendaciones = ""
    alto = ALTO
    if label.get("recomendaciones"):
        y_inicio = 292 + len(lineas_extra) * 30 + 10
        bloque_recomendaciones, ultima_linea = _bloque_recomendaciones(
            label["recomendaciones"], y_inicio, ancho
        )
        alto = max(ALTO, int(ultima_linea + 30))

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'viewBox="0 0 {ancho} {alto}" width="{ancho}" height="{alto}">'
        f'<rect x="2" y="2" width="{ancho - 4}" height="{alto - 4}" rx="8" '
        f'fill="#ffffff" stroke="#111827" stroke-width="3"/>'
        f'<text x="36" y="58" font-family="{FUENTE}" font-size="17" font-weight="700" '
        f'fill="#166534">{encabezado}</text>'
        f'<text x="36" y="125" font-family="{FUENTE}" font-size="29" font-weight="700" '
        f'fill="#111827">{nombre}</text>'
        f'<text x="36" y="172" font-family="{FUENTE}" font-size="24" fill="#111827">{formula}</text>'
        f'<text x="36" y="210" font-family="{FUENTE}" font-size="17" fill="#6b7280">{preparado}</text>'
        f'<text x="36" y="240" font-family="{FUENTE}" font-size="17" fill="#6b7280">{caduca}</text>'
        f'<line x1="36" y1="258" x2="440" y2="258" stroke="#e5e7eb" stroke-width="2"/>'
        + "".join(lineas_extra)
        + bloque_recomendaciones
        + "".join(partes_derecha)
        + "</svg>"
    )
    return svg, ancho, alto


def generar_svg_etiqueta(tipo_texto, label):
    """Solo el SVG (lo que usa la previsualización)."""
    svg, _, _ = generar_etiqueta(tipo_texto, label)
    return svg


def medidas_etiqueta(ancho_px, alto_px):
    """
    Tamaño físico de la etiqueta: 0.1 mm por píxel del SVG (900 px = 90 mm),
    con la altura limitada a 40 mm para que quepa en la hoja. El ancho se ajusta
    a la misma proporción.
    """
    alto_mm = min(alto_px * MM_POR_PX, ALTO_ETIQUETA_MM)
    ancho_mm = ancho_px * alto_mm / alto_px
    return {
        "ancho_px": ancho_px,
        "alto_px": alto_px,
        "ancho_mm": round(ancho_mm, 2),
        "alto_mm": round(alto_mm, 2),
    }
