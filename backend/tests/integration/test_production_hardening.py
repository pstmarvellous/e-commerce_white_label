import uuid

import pytest
from django.conf import settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.common.middleware import RequestIDLogFilter


@pytest.mark.django_db
def test_request_id_middleware_generates_uuid_header():
    """Verify that every HTTP response receives a unique X-Request-ID header."""
    client = APIClient()
    response = client.get("/api/v1/health/")
    assert response.status_code == status.HTTP_200_OK
    assert "X-Request-ID" in response
    req_id = response["X-Request-ID"]
    assert len(req_id) > 0
    # Must be valid UUID format
    assert uuid.UUID(req_id)


@pytest.mark.django_db
def test_request_id_middleware_propagates_incoming_header():
    """Verify that a client-provided X-Request-ID header is preserved and returned."""
    client = APIClient()
    custom_trace_id = "trace-e2e-custom-client-uuid-999"
    response = client.get("/api/v1/health/", HTTP_X_REQUEST_ID=custom_trace_id)
    assert response.status_code == status.HTTP_200_OK
    assert response["X-Request-ID"] == custom_trace_id


def test_request_id_log_filter_formatting():
    """Verify that RequestIDLogFilter injects request_id attribute into LogRecord."""
    log_filter = RequestIDLogFilter()
    import logging

    record = logging.LogRecord(
        name="test_logger",
        level=logging.INFO,
        pathname=__file__,
        lineno=10,
        msg="Test message",
        args=(),
        exc_info=None,
    )
    assert log_filter.filter(record) is True
    assert hasattr(record, "request_id")
    assert record.request_id == "-"


def test_production_throttling_rates_configured():
    """Verify that DRF throttling classes and rates are properly configured in settings."""
    throttle_rates = settings.REST_FRAMEWORK.get("DEFAULT_THROTTLE_RATES", {})
    assert "anon" in throttle_rates
    assert "user" in throttle_rates
    assert "auth" in throttle_rates
    assert "payments" in throttle_rates


@pytest.mark.django_db
def test_health_check_readiness_and_component_status():
    """Verify that health check reports DB and Cache readiness."""
    client = APIClient()
    response = client.get("/api/v1/health/")
    assert response.status_code == status.HTTP_200_OK
    payload = response.json()
    assert payload["success"] is True
    assert payload["data"]["status"] == "healthy"
    assert payload["data"]["components"]["database"] == "connected"
    assert payload["data"]["components"]["cache"] == "connected"
