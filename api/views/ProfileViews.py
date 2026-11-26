from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from api.serializers.ProfileSerializer import PerfilUsuarioSerializer

class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = PerfilUsuarioSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user