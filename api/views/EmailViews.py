import logging
import os
from django.conf import settings
from django.template.loader import render_to_string
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.core.cache import cache
from django_ratelimit.decorators import ratelimit
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from api.models import Usuario
from api.services.email_service import enviar_correo
import secrets
import threading

logger = logging.getLogger(__name__)
@ratelimit(key='ip', rate='1/5min', block=False)
@api_view(['POST'])
def send_reset_code(request):
    if getattr(request, 'limited', False):
        return Response({'error': 'Demasiadas solicitudes. Intenta más tarde.'}, status=429)
    email = request.data.get('email')
    if not email:
        return Response({'error': 'Email es requerido'}, status=400)
    if not Usuario.objects.filter(correoElectronico=email).exists():
        return Response({'error': 'Usuario no existe, favor de registrarse'}, status=400)
    
    rango_min = 10**(5)
    rango_max = (10**6) - 1
    codigo = str(secrets.randbelow(rango_max - rango_min + 1) + rango_min)
    cache.set(f"reset_code_{email}", codigo, timeout=600)
    #Enviar el correo de reestablecimiento
    threading.Thread(target=send_reset_email, args=(email, codigo)).start()
    return Response({'message': 'Correo enviado'})

def send_reset_email(email, codigo):
    # Se ejecuta en un hilo: los errores se registran en el log (no se puede devolver Response aquí).
    try:
        # Brevo no soporta imágenes incrustadas (cid:), así que el logo se carga desde su URL pública
        logo_url = f"{settings.PUBLIC_BASE_URL}/static/email/logo_email.png"
        html_content = render_to_string('email/reset_password.html', {'codigo': codigo, 'logo_url': logo_url})
        enviar_correo(
            to=email,
            subject='Código de restablecimiento seguro',
            html=html_content,
            text=f'Tu código de verificación es: {codigo}',
        )
    except Exception:
        logger.exception("No se pudo enviar el correo de restablecimiento a %s", email)

@ratelimit(key='ip', rate='5/h', block=False)
@api_view(['POST'])
def verify_reset_code(request):
    if getattr(request, 'limited', False):
        return Response({'error': 'Demasiadas solicitudes. Intenta más tarde.'}, status=429)
    email = request.data.get('email')
    codigo_enviado = request.data.get('code')

    if not email or not codigo_enviado:
        return Response({'error': 'Email y código son requeridos'}, status=400)

    codigo_cache = cache.get(f"reset_code_{email}")

    if codigo_cache is None:
        return Response({'error': 'Código expirado'}, status=400)

    if codigo_enviado == codigo_cache:
        cache.delete(f"reset_code_{email}")
        cache.set(f"reset_verified_{email}", True, timeout=600)
        return Response({'message': 'Código válido'})
    else:
        return Response({'error': 'Código incorrecto'}, status=400)

@api_view(['POST'])
def cambiar_contrasena_reset(request):
    # Solo permite cambiar la contraseña si el correo pasó la verificación del código
    email = request.data.get('email')
    password = request.data.get('password')

    if not email or not password:
        return Response({'error': 'Email y contraseña son requeridos'}, status=400)
    if len(password) < 8:
        return Response({'error': 'La contraseña debe tener al menos 8 caracteres'}, status=400)
    if not cache.get(f"reset_verified_{email}"):
        return Response({'error': 'Debes verificar tu código antes de cambiar la contraseña'}, status=403)

    try:
        usuario = Usuario.objects.get(correoElectronico=email)
    except Usuario.DoesNotExist:
        return Response({'error': 'Usuario no existe'}, status=400)

    usuario.set_password(password)
    usuario.save(update_fields=['password'])
    cache.delete(f"reset_verified_{email}")  # de un solo uso
    return Response({'message': 'Contraseña actualizada'})
