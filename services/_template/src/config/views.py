from django.conf import settings
from django.db import connection
from django.http import JsonResponse


def health(request):
    """Liveness and database check used by CI, Docker and the gateway."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        database = "ok"
    except Exception:  # noqa: BLE001 - any database error means "not healthy"
        database = "unavailable"
    status = 200 if database == "ok" else 503
    return JsonResponse(
        {
            "service": settings.SERVICE_ID,
            "status": "ok" if status == 200 else "degraded",
            "database": database,
        },
        status=status,
    )
