from django.core.cache import cache
from django.db import connection
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    """Health check endpoint verifying database and cache connectivity."""

    authentication_classes = []
    permission_classes = []

    def get(self, request):
        db_healthy = True
        cache_healthy = True

        # Check DB
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
        except Exception:
            db_healthy = False

        # Check Cache
        try:
            cache.set("health_check_ping", "pong", 10)
            cache_healthy = cache.get("health_check_ping") == "pong"
        except Exception:
            cache_healthy = False

        is_healthy = db_healthy and cache_healthy
        http_status = status.HTTP_200_OK if is_healthy else status.HTTP_503_SERVICE_UNAVAILABLE

        return Response(
            {
                "success": is_healthy,
                "data": {
                    "status": "healthy" if is_healthy else "unhealthy",
                    "components": {
                        "database": "connected" if db_healthy else "disconnected",
                        "cache": "connected" if cache_healthy else "disconnected",
                    },
                },
                "message": "System is operational" if is_healthy else "System is degraded",
            },
            status=http_status,
        )
