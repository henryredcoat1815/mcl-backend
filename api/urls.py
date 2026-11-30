from django.urls import path,include
from rest_framework.routers import DefaultRouter
from api.views.AuthViews import *
from api.views.LabelViews import (CrearEtiquetaReactivoView, CrearEtiquetaSolView, EtiquetaReactivoDetailView, EtiquetaSolDetailView, etiquetaSolDetailView)
from api.views.ProfileViews import ProfileView
router = DefaultRouter()
urlpatterns = [
    path('',include(router.urls)),
    path('login/', obtenerParTokenView.as_view(), name='login'),
    path('refresh/',RefreshCookieTokenView.as_view(), name='refresh'),
    path('logout/',LogoutView.as_view(),name="logout"),
    path("etiquetas/reactivos/", CrearEtiquetaReactivoView.as_view()),
    path("etiquetas/soluciones/", CrearEtiquetaSolView.as_view()),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('etiquetas/reactivos/<int:pk>/', EtiquetaReactivoDetailView.as_view(), name='etiqueta-reactivo-detail'),
    path('etiquetas/soluciones/<int:pk>/', EtiquetaSolDetailView.as_view(), name='etiqueta-sol-detail'),
]