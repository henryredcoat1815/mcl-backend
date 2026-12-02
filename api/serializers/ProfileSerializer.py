from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from api.models import Usuario

class PerfilUsuarioSerializer(serializers.ModelSerializer):
    class Meta:
        model = Usuario
        fields = '__all__'

class RegisterUsuarioSerializer(serializers.ModelSerializer):
    correoElectronico = serializers.EmailField(
        validators=[
            UniqueValidator(
                queryset=Usuario.objects.all(),
                message="Ya existe una cuenta registrada con este correo electrónico.",
            )
        ],
    )

    class Meta:
        model = Usuario
        fields = ["correoElectronico", "nombre", "password"]
        extra_kwargs = {"password": {"write_only": True}}

    def create(self, validated_data):
        # create_user aplica set_password, así la contraseña se guarda hasheada
        return Usuario.objects.create_user(
            nombre=validated_data["nombre"],
            correoElectronico=validated_data["correoElectronico"],
            password=validated_data["password"],
        )