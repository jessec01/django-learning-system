from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.infrastructure.container import check_database_health


class HomeView(APIView):
    """Endpoint de página principal del API."""

    authentication_classes = ()
    permission_classes = ()

    def get(self, request: Request) -> Response:
        return Response(
            {
                "service": "django-learning-system",
                "status": "running",
                "version": "v1",
                "endpoints": {
                    "health": "/api/v1/health",
                    "register": "/api/v1/auth/register",
                    "login": "/api/v1/auth/login",
                    "profile": "/api/v1/profile",
                    "persons": "/api/v1/persons",
                },
            },
            status=status.HTTP_200_OK,
        )


class HealthCheckView(APIView):
    """Endpoint de salud para verificar disponibilidad del servidor y BD."""

    authentication_classes = ()
    permission_classes = ()

    def get(self, request: Request) -> Response:
        health = check_database_health()
        return Response(health, status=status.HTTP_200_OK)
