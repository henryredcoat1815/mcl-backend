import html
import re

import requests
from django.conf import settings

CAS_BASE_URL = "https://commonchemistry.cas.org/direct-api"
CAS_ORIGIN = "https://commonchemistry.cas.org/api-overview"
TIMEOUT_SEGUNDOS = 10


class CasServiceError(Exception):
    """No se pudo consultar la API de CAS (configuración, red o respuesta inesperada)."""


class CasNoEncontrado(CasServiceError):
    """CAS no encontró el compuesto, o no tiene imagen de su estructura."""


def limpiar_formula(formula):
    """
    CAS puede devolver la fórmula con HTML (p. ej. C<sub>6</sub>H<sub>12</sub>O<sub>6</sub>).
    Se quitan las etiquetas, se decodifican entidades y se eliminan los espacios: queda C6H12O6.
    """
    sin_etiquetas = re.sub(r"<[^>]+>", "", formula or "")
    sin_entidades = html.unescape(sin_etiquetas)
    return re.sub(r"\s+", "", sin_entidades)


def _get(ruta, params):
    if not settings.API_KEY_CAS:
        raise CasServiceError("API_KEY_CAS no está configurada en el .env")

    try:
        respuesta = requests.get(
            f"{CAS_BASE_URL}/{ruta}",
            params=params,
            # CAS exige x-origin; sin esta cabecera responde 401 aunque la clave sea válida
            headers={
                "X-API-KEY": settings.API_KEY_CAS,
                "x-origin": CAS_ORIGIN,
            },
            timeout=TIMEOUT_SEGUNDOS,
        )
    except requests.RequestException as e:
        raise CasServiceError(str(e)) from e

    if respuesta.status_code == 404:
        raise CasNoEncontrado()
    if respuesta.status_code != 200:
        raise CasServiceError(f"CAS respondió con HTTP {respuesta.status_code}")

    return respuesta.json()


def buscar_compuesto_por_nombre(nombre):
    """
    Busca por nombre (search) y pide el detalle del primer resultado (detail).
    Devuelve el número CAS, el nombre y la fórmula molecular.
    """
    resultados = _get("search", {"q": nombre}).get("results", [])
    if not resultados:
        raise CasNoEncontrado()

    rn = resultados[0]["rn"]
    detalle = _get("detail", {"cas_rn": rn})

    return {
        "rn": detalle.get("rn", rn),
        "name": detalle.get("name", ""),
        "molecularFormula": limpiar_formula(detalle.get("molecularFormula", "")),
    }


def obtener_estructura(rn):
    """
    Devuelve el SVG de la estructura química del número CAS dado.
    Lanza CasNoEncontrado si CAS no tiene imagen para ese compuesto.
    """
    detalle = _get("detail", {"cas_rn": rn})

    # CAS devuelve la imagen como lista en "images" (y en versiones antiguas como texto en "image")
    imagenes = detalle.get("images") or []
    imagen = imagenes[0] if imagenes else detalle.get("image", "")
    if not imagen:
        raise CasNoEncontrado()

    return imagen
