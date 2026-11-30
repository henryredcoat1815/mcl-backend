from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from api.Models.EtiquetaModels import EtiquetaReactivo, EtiquetaSol
from api.views.LabelViews import (
    CrearEtiquetaReactivoView,
    CrearEtiquetaSolView,
    EtiquetaReactivoDetailView,
    EtiquetaSolDetailView,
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

class EtiquetaReactivoDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EtiquetaReactivoSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EtiquetaReactivo.objects.filter(usuario=self.request.user)


class EtiquetaSolDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = EtiquetaSolSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EtiquetaSol.objects.filter(usuario=self.request.user)