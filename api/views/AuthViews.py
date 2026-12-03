from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError,InvalidToken
from rest_framework.views import APIView
from rest_framework.generics import GenericAPIView
from rest_framework.permissions import IsAuthenticated,AllowAny
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils import timezone
from datetime import timedelta
from api.serializers.AuthSerializers import serializadorObtenerParToken

@method_decorator(ensure_csrf_cookie, name='dispatch')
class obtenerParTokenView(GenericAPIView):
    # GenericAPIView + serializer_class permite que el Browsable API de DRF
    # renderice el formulario (correo, contraseña, recordar)
    serializer_class = serializadorObtenerParToken
    permission_classes = (AllowAny,)
    authentication_classes = [SessionAuthentication]
    def get(self, request):
          return Response(status=status.HTTP_200_OK)
    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        remember = serializer.validated_data.get("remember", False)
        user = serializer.user
        lastLogin =  user.last_login
        if lastLogin is not None and (timezone.now() - lastLogin) > timedelta(seconds=30) or lastLogin is None:
            user.last_login = timezone.now()
            user.save()
            # Crear token manualmente
            refresh = RefreshToken.for_user(user)

            # Ajustar la expiración si "remember" está activado
            if remember:
                refresh.set_exp(lifetime=timedelta(days=7))
            else:
                refresh.set_exp(lifetime=timedelta(hours=1))

            access_token = str(refresh.access_token)
            refresh_token = str(refresh)

            response = Response({
                "detail": "Inicio de sesión exitoso",
            }, status=200)

            response.set_cookie(
                key='access_token',
                value=access_token,
                httponly=True,
                secure=True,
                samesite='None',
                max_age=600  # 10 minutos para el access
            )
            response.set_cookie(
                key='refresh_token',
                value=refresh_token,
                httponly=True,
                secure=True,
                samesite='None',
                max_age=7*24*60*60 # 7 días
            )
            return response
        else:
            return Response({"detail": "Demasiadas peticiones"}, status=400)
@method_decorator(ensure_csrf_cookie, name='dispatch')    
class CambiarDuracionSesionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        remember = request.data.get("remember", False)
        user = request.user

        refresh = RefreshToken.for_user(user)
        if remember:
            refresh.set_exp(lifetime=timedelta(days=7))
        else:
            refresh.set_exp(lifetime=timedelta(hours=1))

        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        response = Response({"detail": "Duración de sesión actualizada", "estado":remember}, status=200)

        response.set_cookie(
            key='access_token',
            value=access_token,
            httponly=True,
            secure=True,
            samesite='None',
            max_age=600  # 10 min
        )
        response.set_cookie(
            key='refresh_token',
            value=refresh_token,
            httponly=True,
            secure=True,
            samesite='None',
            max_age=7*24*60*60
        )

        return response


@method_decorator(ensure_csrf_cookie, name='dispatch') 
class LogoutView(APIView):
    authentication_classes = [SessionAuthentication]
    def post(self, request):
        refresh_token = request.COOKIES.get('refresh_token')

        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except TokenError:
                pass  # Token ya expirado o inválido, ignoramos

        response = Response({'detail': 'Sesión cerrada'}, status=status.HTTP_200_OK)
        response.delete_cookie('refresh_token',samesite="None")
        response.delete_cookie('access_token',samesite="None")
        return response
@method_decorator(ensure_csrf_cookie, name='dispatch')    
class RefreshCookieTokenView(APIView):
    authentication_classes = [SessionAuthentication]
    def post(self, request):
        refresh_token = request.COOKIES.get('refresh_token')
        if not refresh_token:
            return Response({"detail": "Sin autorización"}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            token = RefreshToken(refresh_token)
            access_token = str(token.access_token)
            response = Response({"detail": "Token renovado","access":access_token,"refresh":refresh_token}, status=200)
            response.set_cookie(
                key='access_token',
                value=access_token,
                httponly=True,
                secure=True,
                samesite='None',
                max_age=600
            )
            response.set_cookie(
                key='refresh_token',
                value=refresh_token,
                httponly=True,
                secure=True,
                samesite='None',
                max_age=7*24*60*60
            )
            return response
        except (TokenError, InvalidToken):
            return Response({"detail": "Token inválido."}, status=status.HTTP_401_UNAUTHORIZED)

@method_decorator(ensure_csrf_cookie, name='dispatch')       
class VerificarSesionView(APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        return Response(status=status.HTTP_200_OK)

