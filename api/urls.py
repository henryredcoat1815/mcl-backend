from django.urls import path,include
from rest_framework.routers import DefaultRouter
from api.views.AuthViews import *
router = DefaultRouter()
urlpatterns = [
    path('',include(router.urls)),
    path('login/', obtenerParTokenView.as_view(), name='login'),
    path('logout/',LogoutView.as_view(),name="logout"),
]