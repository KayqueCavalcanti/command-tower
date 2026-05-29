"""Classe base abstrata para o padrão Strategy aplicado aos health checks.

POR QUE Strategy aqui?
    Cada tipo de ferramenta (HTTP, TCP, ping de banco de dados) possui um
    mecanismo de execução diferente. O padrão Strategy permite adicionar novos
    tipos de checker (ex.: um futuro ``TcpHealthChecker``) sem modificar o
    código existente — satisfazendo o Princípio Aberto/Fechado (OCP).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, Any

from app.models.health import HealthResult


class HealthCheckStrategy(ABC):
    """Contrato que todo checker de saúde concreto deve cumprir.

    As estratégias concretas recebem um dict de configuração bruto da ferramenta
    para permanecerem independentes de como a configuração é armazenada ou carregada.
    """

    @abstractmethod
    def check(self, tool_config: Dict[str, Any]) -> HealthResult:
        """Executa o health check e retorna um resultado.

        Args:
            tool_config: Uma entrada do array ``health_checks`` no ``config.json``.
                As chaves esperadas dependem da estratégia concreta
                (ex.: ``url``, ``timeout`` para HTTP).

        Retorna:
            Um objeto de valor ``HealthResult`` completamente preenchido.
        """
        ...
