"""Estratégia concreta: checker de saúde via HTTP GET.

Determina a saúde de uma ferramenta emitindo uma requisição GET e avaliando
tanto o código de status HTTP quanto a latência de resposta em relação ao
timeout configurado.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Dict, List

import requests
from requests.exceptions import ConnectionError as ReqConnectionError, Timeout, RequestException

from app.models.health import HealthResult, HealthStatus
from app.services.health_check.base import HealthCheckStrategy


class HttpHealthChecker(HealthCheckStrategy):
    """Checker de saúde que usa HTTP GET para sondar a disponibilidade de uma ferramenta.

    Lógica de status:
        - **Online**: Resposta recebida com código de status esperado e
          latência < 80% do timeout configurado.
        - **Degradado**: Resposta recebida, mas código de status inesperado, OU
          latência >= 80% do timeout configurado (lento, mas acessível).
        - **Offline**: ``ConnectionError``, ``Timeout`` ou qualquer outra
          ``RequestException`` é lançada.
    """

    # 80% do timeout aciona Degradado — escolhido porque sinaliza que a ferramenta
    # está sob pressão sem ser agressivo a ponto de causar falsos positivos por
    # instabilidade transitória de rede.
    _DEGRADED_LATENCY_RATIO = 0.80

    def check(self, tool_config: Dict[str, Any]) -> HealthResult:
        """Executa a sonda HTTP GET.

        Args:
            tool_config: Dict com as chaves ``name``, ``url``, ``timeout`` (segundos)
                e ``expected_status_codes`` (lista de inteiros).

        Retorna:
            Um ``HealthResult`` refletindo o resultado da sonda.
        """
        name: str = tool_config["name"]
        url: str = tool_config["url"]
        timeout: int = tool_config.get("timeout", 5)
        expected_codes: List[int] = tool_config.get("expected_status_codes", [200])
        checked_at = datetime.now(timezone.utc).isoformat()

        try:
            start = time.perf_counter()
            response = requests.get(url, timeout=timeout, allow_redirects=True)
            elapsed_ms = (time.perf_counter() - start) * 1000

            status_code = response.status_code
            degraded_threshold_ms = timeout * 1000 * self._DEGRADED_LATENCY_RATIO

            if status_code not in expected_codes:
                return HealthResult(
                    tool_name=name,
                    status=HealthStatus.DEGRADED,
                    response_time_ms=round(elapsed_ms, 2),
                    http_status_code=status_code,
                    message=f"HTTP {status_code} inesperado (esperado: {expected_codes})",
                    checked_at=checked_at,
                )

            if elapsed_ms >= degraded_threshold_ms:
                return HealthResult(
                    tool_name=name,
                    status=HealthStatus.DEGRADED,
                    response_time_ms=round(elapsed_ms, 2),
                    http_status_code=status_code,
                    message=f"Resposta lenta ({elapsed_ms:.0f}ms ≥ {degraded_threshold_ms:.0f}ms)",
                    checked_at=checked_at,
                )

            return HealthResult(
                tool_name=name,
                status=HealthStatus.ONLINE,
                response_time_ms=round(elapsed_ms, 2),
                http_status_code=status_code,
                message=url,
                checked_at=checked_at,
            )

        except Timeout:
            return HealthResult(
                tool_name=name,
                status=HealthStatus.OFFLINE,
                message=f"Timeout após {timeout}s",
                checked_at=checked_at,
            )
        except ReqConnectionError as exc:
            # Falha de resolução DNS ou conexão recusada — ferramenta inacessível.
            return HealthResult(
                tool_name=name,
                status=HealthStatus.OFFLINE,
                message=f"Falha de conexão: {type(exc).__name__}",
                checked_at=checked_at,
            )
        except RequestException as exc:
            # Captura qualquer outro erro da biblioteca requests (SSL, muitos
            # redirecionamentos, etc.) para que uma ferramenta com falha nunca
            # derrube o endpoint inteiro.
            return HealthResult(
                tool_name=name,
                status=HealthStatus.OFFLINE,
                message=f"Erro de requisição: {type(exc).__name__}",
                checked_at=checked_at,
            )
