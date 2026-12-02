from django.db import models
from api.models import Usuario
from datetime import date
from decimal import Decimal

class EtiquetaReactivo(models.Model):
    usuario = models.ForeignKey(Usuario, on_delete=models.CASCADE, related_name='etiquetas_reactivos')
    nombre_reactivo = models.CharField(max_length=500)
    formula = models.CharField(max_length=500, null= True, blank=True,default=None)
    fecha_creacion = models.DateField(auto_now_add=True)
    fecha_caducidad = models.DateField(null = False, blank=False, default=date.today)
    cantidad = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal(0.0))
    unidad = models.CharField(max_length=10, default="")
    responsable = models.TextField(max_length=1000)
    num_cas = models.CharField(max_length=12, blank=True , null=True, default=None)
    pictogramas = models.JSONField(default=list, blank=True)
    rombo_seg = models.JSONField(default=list, blank=True)

class EtiquetaSol(models.Model):
    usuario = models.ForeignKey(Usuario,on_delete=models.CASCADE, related_name='etiquetas_soluciones')
    nombre_sol = models.CharField(max_length=500)
    formula = models.CharField(max_length=500, null= True, blank=True,default=None)
    fecha_creacion = models.DateField(auto_now_add=True)
    fecha_caducidad = models.DateField(null = False, blank=False, default=date.today)
    concentracion = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal(0.0))
    unidad = models.CharField(max_length=10, default="")
    responsable = models.TextField(max_length=1000)
    sustancias = models.TextField(max_length=1000)
    recomendaciones = models.TextField(max_length=2000)
    pictogramas = models.JSONField(default=list, blank=True)
    rombo_seg = models.JSONField(default=list, blank=True)

class Pictograma(models.Model):
    nombre = models.CharField(max_length=200)
    image = models.ImageField()


