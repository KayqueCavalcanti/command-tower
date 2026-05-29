"""Unit tests for the health-check service layer.

All network I/O is mocked via ``pytest-mock`` so tests run offline and fast.
The goal is to verify the *business logic* of ``HttpHealthChecker`` —
specifically, the status-classification rules — not the requests library itself.
"""

from __future__ import annotations

import pytest
from unittest.mock import MagicMock, patch

from app.exceptions import HealthCheckError
from app.models.health import HealthStatus
from app.services.health_check.factory import HealthCheckerFactory
from app.services.health_check.http_checker import HttpHealthChecker


TOOL_CONFIG = {
    "name": "TestTool",
    "url": "http://test.internal",
    "timeout": 5,
    "type": "http",
    "expected_status_codes": [200],
}


class TestHttpHealthChecker:
    """Tests for the HTTP Strategy's status-classification logic."""

    def _mock_response(self, status_code: int) -> MagicMock:
        """Constrói um requests.Response falso com status_code controlado."""
        mock = MagicMock()
        mock.status_code = status_code
        return mock

    def test_returns_online_for_expected_status_fast_response(self):
        """ONLINE when status code matches and latency is within safe range."""
        checker = HttpHealthChecker()

        with patch("app.services.health_check.http_checker.requests.get") as mock_get, \
             patch("app.services.health_check.http_checker.time.perf_counter",
                   side_effect=[0.0, 0.1]):  # 100 ms — well under 80% of 5 s
            mock_get.return_value = self._mock_response(200)
            result = checker.check(TOOL_CONFIG)

        assert result.status == HealthStatus.ONLINE
        assert result.http_status_code == 200
        assert result.response_time_ms == pytest.approx(100.0, abs=1)

    def test_returns_degraded_for_unexpected_status_code(self):
        """DEGRADED when the server responds with an unexpected status code."""
        checker = HttpHealthChecker()

        with patch("app.services.health_check.http_checker.requests.get") as mock_get, \
             patch("app.services.health_check.http_checker.time.perf_counter",
                   side_effect=[0.0, 0.1]):
            mock_get.return_value = self._mock_response(503)
            result = checker.check(TOOL_CONFIG)

        assert result.status == HealthStatus.DEGRADED
        assert "503" in result.message

    def test_returns_degraded_for_slow_response(self):
        """DEGRADED when latency >= 80 % of the configured timeout."""
        checker = HttpHealthChecker()

        # timeout=5 s → degraded_threshold = 4000 ms; simulate 4500 ms latency
        with patch("app.services.health_check.http_checker.requests.get") as mock_get, \
             patch("app.services.health_check.http_checker.time.perf_counter",
                   side_effect=[0.0, 4.5]):  # 4500 ms
            mock_get.return_value = self._mock_response(200)
            result = checker.check(TOOL_CONFIG)

        assert result.status == HealthStatus.DEGRADED
        assert "lenta" in result.message.lower()

    def test_returns_offline_on_timeout(self):
        """OFFLINE when the request exceeds the configured timeout."""
        from requests.exceptions import Timeout

        checker = HttpHealthChecker()

        with patch("app.services.health_check.http_checker.requests.get",
                   side_effect=Timeout()):
            result = checker.check(TOOL_CONFIG)

        assert result.status == HealthStatus.OFFLINE
        assert "Timeout" in result.message

    def test_returns_offline_on_connection_error(self):
        """OFFLINE when the host is unreachable (DNS failure, refused connection)."""
        from requests.exceptions import ConnectionError as RequestsConnectionError

        checker = HttpHealthChecker()

        with patch("app.services.health_check.http_checker.requests.get",
                   side_effect=RequestsConnectionError()):
            result = checker.check(TOOL_CONFIG)

        assert result.status == HealthStatus.OFFLINE

    def test_result_is_immutable(self):
        """HealthResult is a frozen dataclass and must not be mutatable."""
        checker = HttpHealthChecker()

        with patch("app.services.health_check.http_checker.requests.get") as mock_get, \
             patch("app.services.health_check.http_checker.time.perf_counter",
                   side_effect=[0.0, 0.05]):
            mock_get.return_value = self._mock_response(200)
            result = checker.check(TOOL_CONFIG)

        with pytest.raises((AttributeError, TypeError)):
            result.status = HealthStatus.OFFLINE  # type: ignore[misc]


class TestHealthCheckerFactory:
    """Tests for the Factory's registration and error handling."""

    def test_creates_http_checker(self):
        checker = HealthCheckerFactory.create("http")
        assert isinstance(checker, HttpHealthChecker)

    def test_raises_for_unknown_type(self):
        with pytest.raises(HealthCheckError) as exc_info:
            HealthCheckerFactory.create("grpc")
        assert "grpc" in str(exc_info.value).lower()

    def test_register_and_create_custom_strategy(self):
        from app.services.health_check.base import HealthCheckStrategy
        from app.models.health import HealthResult

        class DummyChecker(HealthCheckStrategy):
            def check(self, tool_config):
                return HealthResult(
                    tool_name=tool_config["name"],
                    status=HealthStatus.ONLINE,
                )

        HealthCheckerFactory.register("dummy", DummyChecker)
        try:
            checker = HealthCheckerFactory.create("dummy")
            assert isinstance(checker, DummyChecker)
        finally:
            # Garante limpeza mesmo se o assert falhar, evitando poluição entre testes.
            del HealthCheckerFactory._registry["dummy"]
