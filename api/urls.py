from django.urls import path,include
from rest_framework.routers import DefaultRouter
from api.views.AuthViews import *
from api.views.LabelViews import (CrearEtiquetaReactivoView, CrearEtiquetaSolView)
router = DefaultRouter()
urlpatterns = [
    path('',include(router.urls)),
    path('login/', obtenerParTokenView.as_view(), name='login'),
    path('refresh/',RefreshCookieTokenView.as_view(), name='refresh'),
    path('logout/',LogoutView.as_view(),name="logout"),
    path("etiquetas/reactivos/", CrearEtiquetaReactivoView.as_view()),
    path("etiquetas/soluciones/", CrearEtiquetaSolView.as_view()),
]