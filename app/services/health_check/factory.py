"""Factory para instâncias de HealthCheckStrategy.

POR QUE uma Factory aqui?
    Os handlers de rota não devem saber qual classe de estratégia concreta
    instanciar — esse conhecimento pertence a um único lugar. A Factory
    centraliza o mapeamento tipo→classe, tornando trivial registrar novos
    tipos de checker (TCP, ICMP, etc.) sem alterar nenhum outro módulo.
    Isso satisfaz o Princípio da Inversão de Dependência (DIP): o código
    de alto nível depende da abstração ``HealthCheckStrategy``, não de
    classes concretas.
"""

from __future__ import annotations

from typing import Dict, Type

from app.exceptions import HealthCheckError
from app.services.health_check.base import HealthCheckStrategy
from app.services.health_check.http_checker import HttpHealthChecker


class HealthCheckerFactory:
    """Produz instâncias de ``HealthCheckStrategy`` a partir de uma chave de tipo string.

    O registro interno é um dict de nível de classe para que novas estratégias
    possam ser registradas em tempo de importação por código externo, se necessário.

    Uso::

        checker = HealthCheckerFactory.create("http")
        resultado = checker.check(tool_config)
    """

    _registry: Dict[str, Type[HealthCheckStrategy]] = {
        "http": HttpHealthChecker,
    }

    @classmethod
    def create(cls, check_type: str) -> HealthCheckStrategy:
        """Instancia a estratégia registrada sob ``check_type``.

        Args:
            check_type: O valor ``type`` da entrada de configuração de uma ferramenta
                (ex.: ``"http"``).

        Retorna:
            Uma instância concreta de ``HealthCheckStrategy``.

        Lança:
            HealthCheckError: Se ``check_type`` não tiver estratégia registrada,
                para que os chamadores recebam um erro significativo em vez de
                um ``KeyError``.
        """
        strategy_class = cls._registry.get(check_type)
        if strategy_class is None:
            supported = list(cls._registry.keys())
            raise HealthCheckError(
                tool_name="desconhecido",
                reason=f"Tipo '{check_type}' não suportado. Suportados: {supported}",
            )
        return strategy_class()

    @classmethod
    def register(cls, check_type: str, strategy_class: Type[HealthCheckStrategy]) -> None:
        """Registra um novo tipo de estratégia em tempo de execução (ponto de extensão).

        Args:
            check_type: Chave string a associar com a estratégia.
            strategy_class: Classe (não instância) da nova estratégia.
        """
        cls._registry[check_type] = strategy_class
