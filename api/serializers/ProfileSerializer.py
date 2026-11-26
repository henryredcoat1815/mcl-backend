from rest_framework import serializers
from api.Models import Usuario

class PerfilUsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = '__all__'