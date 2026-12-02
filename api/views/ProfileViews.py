from rest_framework import generics
from rest_framework.permissions import IsAuthenticated, AllowAny
from api.serializers.ProfileSerializer import *

class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = PerfilUsuarioSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user

class RegisterUserView(generics.CreateAPIView):
    serializer_class = RegisterUsuarioSerializer
    permission_classes = [AllowAny]
    
