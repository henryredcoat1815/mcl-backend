from rest_framework import generics
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from api.serializers.ProfileSerializer import *

class ProfileView(generics.RetrieveUpdateAPIView):
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        # GET devuelve el perfil; PUT/PATCH usan el serializador de actualización
        if self.request.method in ("PUT", "PATCH"):
            return PerfilActualizarSerializer
        return PerfilUsuarioSerializer

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        usuario = self.get_object()
        serializer = self.get_serializer(usuario, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        cambios = serializer.campos_cambiados
        return Response({
            "message": "Perfil actualizado" if cambios else "No hay cambios",
            "cambios": cambios,
            "perfil": PerfilUsuarioSerializer(usuario).data,
        })

class RegisterUserView(generics.CreateAPIView):
    serializer_class = RegisterUsuarioSerializer
    permission_classes = [AllowAny]
    
