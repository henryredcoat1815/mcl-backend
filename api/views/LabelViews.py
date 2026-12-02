from io import BytesIO

from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from api.Models.EtiquetaModels import EtiquetaReactivo, EtiquetaSol
from api.serializers.LabelSerializer import (
    EtiquetaReactivoSerializer,
    EtiquetaSolSerializer,
    ExportPDFSerializer,
)
from api.serializers.LabelSerializer import EtiquetaReactivoSerializer, EtiquetaSolSerializer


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

class ExportLabelsPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ExportPDFSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if data["tipo"] == "reactivo":
            etiqueta = get_object_or_404(
                EtiquetaReactivo,
                pk=data["etiqueta_id"],
                usuario=request.user,
            )
            etiqueta_data = EtiquetaReactivoSerializer(etiqueta).data
            nombre = etiqueta_data["nombre_reactivo"]
            tipo_texto = "REACTIVO"
            datos_extra = [
                f'CAS: {etiqueta_data.get("num_cas") or "-"}',
                f'Concentración: {etiqueta_data["concentracion"]} {etiqueta_data["unidad"]}',
                f'Responsable: {etiqueta_data["responsable"]}',
            ]
        else:
            etiqueta = get_object_or_404(
                EtiquetaSol,
                pk=data["etiqueta_id"],
                usuario=request.user,
            )
            etiqueta_data = EtiquetaSolSerializer(etiqueta).data
            nombre = etiqueta_data["nombre_sol"]
            tipo_texto = "SOLUCIÓN"
            datos_extra = [
                f'Concentración: {etiqueta_data["concentracion"]} {etiqueta_data["unidad"]}',
                f'Sustancias: {etiqueta_data["sustancias"]}',
                f'Recomendaciones: {etiqueta_data["recomendaciones"]}',
            ]

        label = {
            "name": nombre,
            "formula": etiqueta_data.get("formula") or "",
            "sampleId": f'MCL-{etiqueta_data["id"]:04d}',
            "preparedDate": str(etiqueta_data["fecha_creacion"]),
            "datos_extra": datos_extra,
        }
        quantity = data["quantity"]

        page_size = A4 if data["paper"] == "A4" else letter
        page_width, page_height = page_size
        label_width = 90 * mm
        label_height = 40 * mm
        gap_x = (page_width - 2 * label_width) / 3
        gap_y = (page_height - 6 * label_height) / 7

        buffer = BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=page_size)

        for page_start in range(0, quantity, 12):
            labels_on_page = min(12, quantity - page_start)

            for index in range(labels_on_page):
                column = index % 2
                row = index // 2

                x = gap_x + column * (label_width + gap_x)
                y = page_height - gap_y - label_height - row * (label_height + gap_y)

                pdf.rect(x, y, label_width, label_height)

                pdf.setFont("Helvetica-Bold", 7)
                pdf.drawString(
                    x + 4 * mm,
                    y + 35 * mm,
                    f'{tipo_texto} | {label["sampleId"]}',
                )

                pdf.setFont("Helvetica-Bold", 13)
                pdf.drawString(x + 4 * mm, y + 27 * mm, label["name"][:28])

                formula = label["formula"].translate(
                    str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")
                )
                formula = formula.encode("cp1252", errors="replace").decode("cp1252")

                pdf.setFont("Helvetica", 8)
                pdf.drawString(x + 4 * mm, y + 21 * mm, f"Fórmula: {formula[:30]}")

                pdf.setFont("Helvetica", 6)
                pdf.drawString(
                    x + 4 * mm,
                    y + 15 * mm,
                    f'Preparado: {label["preparedDate"]}',
                )

                for detail_index, detail in enumerate(label["datos_extra"]):
                    pdf.drawString(
                        x + 4 * mm,
                        y + (10 - detail_index * 4) * mm,
                        str(detail)[:55],
                    )

            pdf.showPage()

        pdf.save()
        buffer.seek(0)

        response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="etiquetas.pdf"'
        return response