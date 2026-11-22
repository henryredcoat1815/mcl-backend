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
