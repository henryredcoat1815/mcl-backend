import datetime
from io import BytesIO

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from reportlab.graphics import renderPDF
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from rest_framework import generics, serializers
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from svglib.svglib import svg2rlg

from api.Models.EtiquetaModels import EtiquetaReactivo, EtiquetaSol
from api.serializers.LabelSerializer import (
    EtiquetaReactivoSerializer,
    EtiquetaSolSerializer,
    ExportPDFDatosSerializer,
    ExportPDFSerializer,
    PrevisualizarDatosSerializer,
    validar_datos_etiqueta,
)
from api.services.etiqueta_svg import generar_etiqueta, medidas_etiqueta


class PrevisualizarEtiquetaSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=["reactivo", "solucion"])
    etiqueta_id = serializers.IntegerField(min_value=1)


class CrearEtiquetaReactivoView(generics.ListCreateAPIView):
    serializer_class = EtiquetaReactivoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EtiquetaReactivo.objects.filter(usuario=self.request.user)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


class CrearEtiquetaSolView(generics.ListCreateAPIView):
    serializer_class = EtiquetaSolSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EtiquetaSol.objects.filter(usuario=self.request.user)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


class EtiquetaReactivoDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EtiquetaReactivoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EtiquetaReactivo.objects.filter(usuario=self.request.user)


class EtiquetaSolDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EtiquetaSolSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EtiquetaSol.objects.filter(usuario=self.request.user)

def _formato_fecha(valor):
    # La API devuelve las fechas como "AAAA-MM-DD"; en la etiqueta se muestran como DD-MM-AAAA
    return datetime.date.fromisoformat(str(valor)[:10]).strftime("%d-%m-%Y")


def _texto_en_linea(texto):
    # Las recomendaciones pueden tener saltos de línea; en la etiqueta caben en una sola línea
    return " ".join(str(texto or "").split())


def _label_desde_etiqueta_data(tipo, etiqueta_data):
    """
    Arma (tipo_texto, label) con los datos que se dibujan en la etiqueta.
    etiqueta_data trae los campos del modelo (de la base o validados desde la petición).
    """
    hoy = datetime.date.today()
    if tipo == "reactivo":
        nombre = etiqueta_data["nombre_reactivo"]
        tipo_texto = "REACTIVO"
        fecha_texto = "Ingreso"
        fecha_valor = etiqueta_data.get("fecha_ingreso") or hoy
        datos_extra = [
            f'CAS: {etiqueta_data.get("num_cas") or "-"}',
            f'Cantidad: {etiqueta_data.get("cantidad", 0)} {etiqueta_data.get("unidad", "")}',
            f'Responsable: {etiqueta_data.get("responsable", "")}',
        ]
    else:
        nombre = etiqueta_data["nombre_sol"]
        tipo_texto = "SOLUCIÓN"
        fecha_texto = "Preparado"
        fecha_valor = etiqueta_data.get("fecha_preparacion") or hoy
        datos_extra = [
            f'Concentración: {etiqueta_data.get("concentracion", 0)} {etiqueta_data.get("unidad", "")}',
            f'Sustancias: {etiqueta_data.get("sustancias", "")}',
        ]

    # El rombo se guarda en rombo_seg: objeto si estaba activo, [] si no
    rombo_seg = etiqueta_data.get("rombo_seg")
    label = {
        "name": nombre,
        "formula": etiqueta_data.get("formula") or "",
        "sampleId": f'MCL-{int(etiqueta_data["id"]):04d}',
        "fechaTexto": fecha_texto,  # "Ingreso" en reactivos, "Preparado" en soluciones
        "preparedDate": _formato_fecha(fecha_valor),
        "caducidad": _formato_fecha(etiqueta_data.get("fecha_caducidad") or hoy),
        "datos_extra": datos_extra,
        "recomendaciones": _texto_en_linea(etiqueta_data.get("recomendaciones")),
        "pictogramas": etiqueta_data.get("pictogramas") or [],
        "rombo": rombo_seg if isinstance(rombo_seg, dict) else None,
        "imagen": etiqueta_data.get("image") or "",  # solo reactivos tienen estructura
    }
    return tipo_texto, label


def obtener_datos_etiqueta(usuario, tipo, etiqueta_id):
    """
    Etiqueta guardada en la base (con sesión). Lo usan el PDF y la previsualización.
    """
    if tipo == "reactivo":
        etiqueta = get_object_or_404(EtiquetaReactivo, pk=etiqueta_id, usuario=usuario)
        etiqueta_data = EtiquetaReactivoSerializer(etiqueta).data
    else:
        etiqueta = get_object_or_404(EtiquetaSol, pk=etiqueta_id, usuario=usuario)
        etiqueta_data = EtiquetaSolSerializer(etiqueta).data
    return _label_desde_etiqueta_data(tipo, etiqueta_data)


def obtener_datos_desde_payload(tipo, datos):
    """
    Etiqueta sin sesión: los datos llegan en la petición y no se guardan.
    """
    validados = validar_datos_etiqueta(tipo, datos)
    return _label_desde_etiqueta_data(tipo, validados)


class PrevisualizarEtiquetaView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = PrevisualizarEtiquetaSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        tipo_texto, label = obtener_datos_etiqueta(
            request.user, data["tipo"], data["etiqueta_id"]
        )
        # Además del SVG, devuelve el tamaño físico de la etiqueta (ancho_mm, alto_mm)
        svg, ancho, alto = generar_etiqueta(tipo_texto, label)
        return Response({"svg": svg, **medidas_etiqueta(ancho, alto)})


class PrevisualizarDatosEtiquetaView(APIView):
    # Sin sesión: los datos vienen en la petición. Se limita por IP porque cada llamada dibuja.
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        serializer = PrevisualizarDatosSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        tipo_texto, label = obtener_datos_desde_payload(data["tipo"], data["datos"])
        svg, ancho, alto = generar_etiqueta(tipo_texto, label)
        return Response({"svg": svg, **medidas_etiqueta(ancho, alto)})


# Disposición en la hoja (igual que PrintPreview.jsx). Todo en mm.
MARGEN_MM = 5  # margen de la hoja
SEPARACION_MM = 4  # espacio entre etiquetas


def disposicion_hoja(ancho_hoja, alto_hoja, ancho_celda, alto_celda):
    """
    Cuántas celdas caben en la hoja y dónde empieza la primera.
    Devuelve (columnas, filas, x0, y0); x0 y y0 en mm desde la esquina superior izquierda.
    """
    columnas = max(1, int((ancho_hoja - 2 * MARGEN_MM + SEPARACION_MM) // (ancho_celda + SEPARACION_MM)))
    filas = max(1, int((alto_hoja - 2 * MARGEN_MM + SEPARACION_MM) // (alto_celda + SEPARACION_MM)))
    ancho_grid = columnas * ancho_celda + (columnas - 1) * SEPARACION_MM
    alto_grid = filas * alto_celda + (filas - 1) * SEPARACION_MM
    return columnas, filas, (ancho_hoja - ancho_grid) / 2, (alto_hoja - alto_grid) / 2


def _dibujo_svg(svg_texto):
    """Convierte el SVG de la etiqueta en un dibujo vectorial de reportlab."""
    return svg2rlg(BytesIO(svg_texto.encode("utf-8")))


def _dibujo_y_medidas(tipo_texto, label):
    svg, ancho, alto = generar_etiqueta(tipo_texto, label)
    return _dibujo_svg(svg), medidas_etiqueta(ancho, alto)


def _definir_formulario(pdf, nombre, dibujo):
    """
    Dibuja la etiqueta una sola vez como formulario reutilizable del PDF.
    Sin esto, cada celda vuelve a incrustar las imágenes de los pictogramas (9 s y 13 MB por 240 etiquetas).
    """
    pdf.beginForm(nombre, 0, 0, dibujo.width, dibujo.height)
    renderPDF.draw(dibujo, pdf, 0, 0)
    pdf.endForm()


def _dibujar_formulario(pdf, nombre, dibujo, x, y, ancho, alto):
    """Coloca el formulario dentro de la celda, centrado y sin deformarse."""
    escala = min(ancho / dibujo.width, alto / dibujo.height)
    desplazamiento_x = x + (ancho - dibujo.width * escala) / 2
    desplazamiento_y = y + (alto - dibujo.height * escala) / 2

    pdf.saveState()
    pdf.translate(desplazamiento_x, desplazamiento_y)
    pdf.scale(escala, escala)
    pdf.doForm(nombre)
    pdf.restoreState()


def _respuesta_pdf(paper, dibujos_por_cantidad):
    """
    Dibuja las etiquetas en hojas. dibujos_por_cantidad: lista de (dibujo, medidas, cantidad).
    """
    # Lista plana en el orden de impresión: (dibujo, medidas)
    orden = [
        (dibujo, medidas)
        for dibujo, medidas, cantidad in dibujos_por_cantidad
        for _ in range(cantidad)
    ]

    page_size = A4 if paper == "A4" else letter
    page_width, page_height = page_size

    # Celda = la etiqueta más grande de la impresión; cuántas caben depende de la hoja
    celda_ancho = max(medidas["ancho_mm"] for _, medidas in orden)
    celda_alto = max(medidas["alto_mm"] for _, medidas in orden)
    columnas, filas, x0_mm, y0_mm = disposicion_hoja(
        page_width / mm, page_height / mm, celda_ancho, celda_alto
    )
    por_pagina = columnas * filas

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=page_size)

    # Cada etiqueta distinta se define una vez; las celdas solo la reutilizan
    nombres = {}
    for indice, (dibujo, _, _) in enumerate(dibujos_por_cantidad):
        nombres[id(dibujo)] = f"etiqueta{indice}"
        _definir_formulario(pdf, nombres[id(dibujo)], dibujo)

    for page_start in range(0, len(orden), por_pagina):
        for index, (dibujo, medidas) in enumerate(orden[page_start:page_start + por_pagina]):
            column = index % columnas
            row = index // columnas

            etiqueta_ancho = medidas["ancho_mm"] * mm
            etiqueta_alto = medidas["alto_mm"] * mm

            # Celda medida desde arriba (mm), convertida a coordenadas del PDF (desde abajo)
            celda_x = (x0_mm + column * (celda_ancho + SEPARACION_MM)) * mm
            celda_arriba = y0_mm + row * (celda_alto + SEPARACION_MM)
            celda_y = page_height - (celda_arriba + celda_alto) * mm

            # La etiqueta se centra dentro de su celda
            x = celda_x + (celda_ancho * mm - etiqueta_ancho) / 2
            y = celda_y + (celda_alto * mm - etiqueta_alto) / 2
            _dibujar_formulario(pdf, nombres[id(dibujo)], dibujo, x, y, etiqueta_ancho, etiqueta_alto)

        pdf.showPage()

    pdf.save()
    buffer.seek(0)

    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="etiquetas.pdf"'
    return response


class ExportLabelsPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ExportPDFSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        dibujos_por_cantidad = []
        for item in data["lista"]:
            tipo_texto, label = obtener_datos_etiqueta(
                request.user, item["tipo"], item["etiqueta_id"]
            )
            dibujo, medidas = _dibujo_y_medidas(tipo_texto, label)
            dibujos_por_cantidad.append((dibujo, medidas, item["quantity"]))

        return _respuesta_pdf(data["paper"], dibujos_por_cantidad)


class ExportLabelsPDFDatosView(APIView):
    # Sin sesión: las etiquetas llegan en la petición. Se limita por IP porque cada llamada dibuja.
    permission_classes = [AllowAny]
    throttle_classes = [AnonRateThrottle]

    def post(self, request):
        serializer = ExportPDFDatosSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        dibujos_por_cantidad = []
        for item in data["etiquetas"]:
            tipo_texto, label = obtener_datos_desde_payload(item["tipo"], item["datos"])
            dibujo, medidas = _dibujo_y_medidas(tipo_texto, label)
            dibujos_por_cantidad.append((dibujo, medidas, item["quantity"]))

        return _respuesta_pdf(data["paper"], dibujos_por_cantidad)
