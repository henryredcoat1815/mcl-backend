from rest_framework import serializers
from api.Models.EtiquetaModels import EtiquetaReactivo, EtiquetaSol

class EtiquetaReactivoSerializer(serializers.ModelSerializer):
    class Meta:
        model = EtiquetaReactivo
        fields = '__all__'

class EtiquetaSolSerializer(serializers.ModelSerializer):
    class Meta:
        model = EtiquetaSol
        fields = '__all__'