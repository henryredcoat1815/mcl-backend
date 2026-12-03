import logging

from django.utils.decorators import method_decorator
from django_ratelimit.decorators import ratelimit
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from api.services.cas_service import (
    CasNoEncontrado,
    CasServiceError,
    buscar_compuesto_por_nombre,
    obtener_estructura,
)

logger = logging.getLogger(__name__)


# El decorador de ratelimit va sobre dispatch (no sobre la clase), para que la clase siga siendo una APIView
@method_decorator(ratelimit(key='ip', rate='1/s', block=False), name='dispatch')
class BuscarCasView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if getattr(request, 'limited', False):
            return Response({'error': 'Demasiadas solicitudes. Intenta más tarde.'}, status=429)

        nombre = request.query_params.get("nombre", "").strip()
        if not nombre:
            return Response({'error': 'El nombre es requerido'}, status=400)

        try:
            compuesto = buscar_compuesto_por_nombre(nombre)
        except CasNoEncontrado:
            return Response({'error': 'No se encontró ningún compuesto con ese nombre.'}, status=404)
        except CasServiceError as e:
            logger.error("Falla al consultar CAS para '%s': %s", nombre, e)
            return Response({'error': 'No se pudo consultar CAS. Intenta más tarde.'}, status=502)

        return Response(compuesto)


@method_decorator(ratelimit(key='ip', rate='1/s', block=False), name='dispatch')
class EstructuraCasView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if getattr(request, 'limited', False):
            return Response({'error': 'Demasiadas solicitudes. Intenta más tarde.'}, status=429)

        rn = request.query_params.get("rn", "").strip()
        if not rn:
            return Response({'error': 'El número CAS es requerido'}, status=400)

        try:
            imagen = obtener_estructura(rn)
        except CasNoEncontrado:
            return Response({'error': 'No hay imagen disponible de la estructura química.'}, status=404)
        except CasServiceError as e:
            logger.error("Falla al consultar la estructura CAS para '%s': %s", rn, e)
            return Response({'error': 'No se pudo consultar CAS. Intenta más tarde.'}, status=502)

        return Response({'rn': rn, 'image': imagen})
