from rest_framework import serializers
from api.Models.EtiquetaModels import EtiquetaReactivo, EtiquetaSol

# "usuario" lo asigna la vista desde request.user (perform_create),
# por eso no se pide en el body y es solo lectura.
class EtiquetaReactivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = EtiquetaReactivo
        fields = '__all__'
        read_only_fields = ['usuario']

class EtiquetaSolSerializer(serializers.ModelSerializer):
    class Meta:
        model = EtiquetaSol
        fields = '__all__'
        read_only_fields = ['usuario']



class EtiquetaPDFSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=["reactivo", "solucion"])
    etiqueta_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1, max_value=240)


MAX_ETIQUETAS_PDF = 240


class ExportPDFSerializer(serializers.Serializer):
    """
    Dos formas de pedir el PDF:
      - Una sola etiqueta: tipo, etiqueta_id y quantity.
      - Varias etiquetas: etiquetas = [{tipo, etiqueta_id, quantity}, ...].
    """
    paper = serializers.ChoiceField(choices=["A4", "LETTER"])
    tipo = serializers.ChoiceField(choices=["reactivo", "solucion"], required=False)
    etiqueta_id = serializers.IntegerField(min_value=1, required=False)
    quantity = serializers.IntegerField(min_value=1, max_value=240, required=False)
    etiquetas = EtiquetaPDFSerializer(many=True, required=False)

    def validate(self, data):
        if "etiquetas" in data:
            lista = data["etiquetas"]
        elif {"tipo", "etiqueta_id", "quantity"} <= data.keys():
            lista = [
                {
                    "tipo": data["tipo"],
                    "etiqueta_id": data["etiqueta_id"],
                    "quantity": data["quantity"],
                }
            ]
        else:
            raise serializers.ValidationError(
                "Indica una etiqueta (tipo, etiqueta_id, quantity) o una lista en 'etiquetas'."
            )

        if not lista:
            raise serializers.ValidationError("La lista de etiquetas está vacía.")

        total = sum(item["quantity"] for item in lista)
        if total > MAX_ETIQUETAS_PDF:
            raise serializers.ValidationError(
                f"No se pueden imprimir más de {MAX_ETIQUETAS_PDF} etiquetas a la vez."
            )

        data["lista"] = lista
        return data

# ---------- Etiquetas sin sesión: los datos llegan en la petición, no se guardan ----------

MAX_LONGITUD_IMAGEN = 300_000  # caracteres de la estructura (SVG en texto)


def validar_datos_etiqueta(tipo, datos):
    """
    Valida los datos de una etiqueta con los mismos serializers que la base de datos.
    No guarda nada. Devuelve un dict con los datos validados y el "id" local (solo para el código MCL).
    """
    if not isinstance(datos, dict):
        raise serializers.ValidationError("Los datos de la etiqueta deben ser un objeto.")

    serializer_cls = EtiquetaReactivoSerializer if tipo == "reactivo" else EtiquetaSolSerializer
    serializer = serializer_cls(data=datos)
    serializer.is_valid(raise_exception=True)
    validados = dict(serializer.validated_data)

    imagen = validados.get("image") or ""
    if len(imagen) > MAX_LONGITUD_IMAGEN:
        raise serializers.ValidationError("La estructura química es demasiado grande.")

    try:
        validados["id"] = max(0, int(datos.get("id") or 0))
    except (TypeError, ValueError):
        raise serializers.ValidationError("El id local de la etiqueta no es válido.")
    return validados


class PrevisualizarDatosSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=["reactivo", "solucion"])
    datos = serializers.JSONField()


class EtiquetaDatosPDFSerializer(serializers.Serializer):
    tipo = serializers.ChoiceField(choices=["reactivo", "solucion"])
    datos = serializers.JSONField()
    quantity = serializers.IntegerField(min_value=1, max_value=240)


class ExportPDFDatosSerializer(serializers.Serializer):
    paper = serializers.ChoiceField(choices=["A4", "LETTER"])
    etiquetas = EtiquetaDatosPDFSerializer(many=True)

    def validate_etiquetas(self, lista):
        if not lista:
            raise serializers.ValidationError("La lista de etiquetas está vacía.")
        if sum(item["quantity"] for item in lista) > MAX_ETIQUETAS_PDF:
            raise serializers.ValidationError(
                f"No se pueden imprimir más de {MAX_ETIQUETAS_PDF} etiquetas a la vez."
            )
        return lista
