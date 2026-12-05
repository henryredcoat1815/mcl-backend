from django.urls import path,include
from rest_framework.routers import DefaultRouter
from api.views.AuthViews import *
from api.views.LabelViews import (
    CrearEtiquetaReactivoView,
    CrearEtiquetaSolView,
    EtiquetaReactivoDetailView,
    EtiquetaSolDetailView,
    ExportLabelsPDFView,
    ExportLabelsPDFDatosView,
    PrevisualizarDatosEtiquetaView,
)
from api.views.LabelViews import (CrearEtiquetaReactivoView, CrearEtiquetaSolView, EtiquetaReactivoDetailView, EtiquetaSolDetailView)
from api.views.ProfileViews import ProfileView, RegisterUserView
from api.views.EmailViews import send_reset_code, verify_reset_code, cambiar_contrasena_reset
from api.views.ContactoViews import enviar_contacto
from api.views.CuentaViews import EliminarCuentaView
from api.views.CasViews import BuscarCasView, EstructuraCasView
from api.views.LabelViews import PrevisualizarEtiquetaView


router = DefaultRouter()
urlpatterns = [
    path('',include(router.urls)),
    path('login/', obtenerParTokenView.as_view(), name='login'),
    path('refresh/',RefreshCookieTokenView.as_view(), name='refresh'),
    path('logout/',LogoutView.as_view(),name="logout"),
    path("verificar-sesion/",VerificarSesionView.as_view(),name="verificar-sesion"),
    path("register/", RegisterUserView.as_view(), name="registrar-usuario"),
    path("cambiar-duracion-sesion", CambiarDuracionSesionView.as_view(), name="cambiar-duracion"),
    path("etiquetas/reactivos/", CrearEtiquetaReactivoView.as_view()),
    path("etiquetas/soluciones/", CrearEtiquetaSolView.as_view()),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('etiquetas/reactivos/<int:pk>/', EtiquetaReactivoDetailView.as_view(), name='etiqueta-reactivo-detail'),
    path('etiquetas/soluciones/<int:pk>/', EtiquetaSolDetailView.as_view(), name='etiqueta-sol-detail'),
    path('reset/enviar-codigo/', send_reset_code, name='reset-enviar-codigo'),
    path('reset/verificar-codigo/', verify_reset_code, name='reset-verificar-codigo'),
    path('reset/cambiar-contrasena/', cambiar_contrasena_reset, name='reset-cambiar-contrasena'),
    path('etiquetas/exportar-pdf/', ExportLabelsPDFView.as_view(), name='exportar-etiquetas-pdf'),
    path('contacto/', enviar_contacto, name='contacto'),
    path('eliminar-cuenta/', EliminarCuentaView.as_view(), name='eliminar-cuenta'),
    path('cas/buscar/', BuscarCasView.as_view(), name='cas-buscar'),
    path('cas/estructura/', EstructuraCasView.as_view(), name='cas-estructura'),
    path('etiquetas/previsualizar/', PrevisualizarEtiquetaView.as_view(), name='etiqueta-previsualizar'),
    path('etiquetas/previsualizar-datos/', PrevisualizarDatosEtiquetaView.as_view(), name='etiqueta-previsualizar-datos'),
    path('etiquetas/exportar-pdf-datos/', ExportLabelsPDFDatosView.as_view(), name='exportar-etiquetas-pdf-datos'),
]