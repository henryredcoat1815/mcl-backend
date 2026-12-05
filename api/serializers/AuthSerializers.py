from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework.exceptions import AuthenticationFailed

#serializador para autenticación
class serializadorObtenerParToken(TokenObtainPairSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Etiquetas en español para el formulario de DRF
        self.fields[self.username_field].label = "Correo electrónico"
        self.fields["password"].label = "Contraseña"
        self.fields["remember"] = serializers.BooleanField(
            required=False, default=False, label="Recordar sesión"
        )

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        return token

    def validate(self, attrs):
        remember = attrs.get("remember", False)
        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            raise AuthenticationFailed("Usuario o contraseña incorrectos")
        # simplejwt no devuelve los campos extra, así que los agregamos aquí
        data["remember"] = remember
        return data