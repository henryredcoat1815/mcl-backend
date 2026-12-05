from rest_framework import serializers
from rest_framework.validators import UniqueValidator
from api.models import Usuario

class PerfilUsuarioSerializer(serializers.ModelSerializer):
    # Solo lectura de datos del perfil; no expone password ni banderas de permisos
    class Meta:
        model = Usuario
        fields = ["nombre", "correoElectronico"]

class PerfilActualizarSerializer(serializers.Serializer):
    # Ambos campos son opcionales: solo se cambia lo que realmente sea distinto
    correoElectronico = serializers.EmailField(
        required=False,
        validators=[
            UniqueValidator(
                queryset=Usuario.objects.all(),
                message="Ya existe una cuenta registrada con este correo electrónico.",
            )
        ],
    )
    password = serializers.CharField(
        write_only=True, required=False, min_length=8, trim_whitespace=False,
    )

    def update(self, instance, validated_data):
        cambios = []

        nuevo_correo = validated_data.get("correoElectronico")
        if nuevo_correo and nuevo_correo.lower() != instance.correoElectronico.lower():
            instance.correoElectronico = nuevo_correo
            cambios.append("correoElectronico")

        nueva_password = validated_data.get("password")
        # check_password evita cambiar la contraseña si es la misma que ya tiene
        if nueva_password and not instance.check_password(nueva_password):
            instance.set_password(nueva_password)
            cambios.append("password")

        if cambios:
            instance.save(update_fields=cambios)
        self.campos_cambiados = cambios
        return instance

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