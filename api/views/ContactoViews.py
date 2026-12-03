from django_ratelimit.decorators import ratelimit
from rest_framework import serializers
from rest_framework.decorators import api_view
from rest_framework.response import Response

from api.services.email_service import EmailServiceError, enviar_correo

# Cuenta que recibe los mensajes del formulario de contacto
DESTINATARIO_CONTACTO = "omar.guzman7831@alumnos.udg.mx"


class ContactoSerializer(serializers.Serializer):
    nombre = serializers.CharField(max_length=128)
    correo = serializers.EmailField()
    asunto = serializers.CharField(max_length=150)
    mensaje = serializers.CharField(max_length=2000)

    def validate_asunto(self, valor):
        # Un asunto de correo no puede tener saltos de línea
        return " ".join(valor.split())


@ratelimit(key='ip', rate='1/m', block=False)
@api_view(['POST'])
def enviar_contacto(request):
    if getattr(request, 'limited', False):
        return Response({'error': 'Demasiadas solicitudes. Intenta más tarde.'}, status=429)

    serializer = ContactoSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    datos = serializer.validated_data

    try:
        enviar_correo(
            to=DESTINATARIO_CONTACTO,
            subject=datos['asunto'],
            html=None,  # texto plano, sin formato HTML
            text=f"Mensaje de: {datos['nombre']}\n{datos['mensaje']}",
            reply_to=[datos['correo']],
        )
    except EmailServiceError:
        return Response({'error': 'No se pudo enviar el mensaje. Intenta más tarde.'}, status=502)

    return Response({'message': 'Mensaje enviado'})
