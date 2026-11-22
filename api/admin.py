from django.contrib import admin
from api.Models.EtiquetaModels import Pictograma
# Register your models here.

class PictogramaAdmin(admin.ModelAdmin):
    list_display = ['nombre']

admin.site.register(Pictograma, PictogramaAdmin)