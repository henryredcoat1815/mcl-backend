from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from api.Models.EtiquetaModels import EtiquetaReactivo, EtiquetaSol
from api.serializers.LabelSerializer import (
    EtiquetaReactivoSerializer,
    EtiquetaSolSerializer,
)

class CrearEtiquetaReactivoView(generics.CreateAPIView):
    serializer_class = EtiquetaReactivoSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


class CrearEtiquetaSolView(generics.CreateAPIView):
    serializer_class = EtiquetaSolSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)