from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken


class EliminarCuentaView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        usuario = request.user

        # Invalida el refresh token de la sesión actual
        refresh_token = request.COOKIES.get('refresh_token')
        if refresh_token:
            try:
                RefreshToken(refresh_token).blacklist()
            except TokenError:
                pass

        # Borra la cuenta; sus etiquetas se eliminan en cascada (on_delete=CASCADE)
        usuario.delete()

        response = Response({'detail': 'Cuenta eliminada'}, status=status.HTTP_200_OK)
        response.delete_cookie('refresh_token', samesite="None")
        response.delete_cookie('access_token', samesite="None")
        return response
