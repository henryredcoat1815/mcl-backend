from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from api.Models.EtiquetaModels import EtiquetaReactivo, EtiquetaSol
from api.serializers.LabelSerializer import (
    EtiquetaReactivoSerializer,
    EtiquetaSolSerializer,
)

class CrearEtiquetaReactivoView(generics.ListCreateAPIView):
    serializer_class = EtiquetaReactivoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EtiquetaReactivo.objects.filter(usuario=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)


class CrearEtiquetaSolView(generics.ListCreateAPIView):
    serializer_class = EtiquetaSolSerializer
    permission_classes = [IsAuthenticated]
    def get_queryset(self):
        return EtiquetaSol.objects.filter(usuario=self.request.user)
    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)