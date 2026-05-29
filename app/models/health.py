"""Objetos de Transferência de Dados (DTOs) para resultados de health check."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class HealthStatus(str, Enum):
    """Conjunto canônico de estados de saúde para uma ferramenta monitorada.

    Herdar de ``str`` permite serialização JSON sem encoder customizado:
    ``json.dumps(status)`` produz uma string simples, não a representação do Enum.
    """

    ONLINE = "Online"
    DEGRADED = "Degradado"
    OFFLINE = "Offline"


@dataclass(frozen=True)
class HealthResult:
    """Resultado imutável produzido por uma única execução de health check.

    Dataclasses congeladas (frozen) são usadas aqui porque um resultado nunca
    deve ser mutado após o checker produzi-lo — são objetos de valor no sentido
    do DDD (Domain-Driven Design).

    Atributos:
        tool_name: Nome legível da ferramenta monitorada.
        status: Um dos valores do enum ``HealthStatus``.
        response_time_ms: Tempo de ida e volta em milissegundos, ou None se
            a requisição nunca foi concluída.
        http_status_code: Código HTTP retornado pela ferramenta, ou None.
        message: Detalhe contextual — mensagem de erro em caso de falha,
            URL em caso de sucesso.
        checked_at: String de timestamp ISO-8601 do momento da verificação.
    """

    tool_name: str
    status: HealthStatus
    response_time_ms: Optional[float] = field(default=None)
    http_status_code: Optional[int] = field(default=None)
    message: str = field(default="")
    checked_at: str = field(default="")

    def to_dict(self) -> dict:
        """Serializa o resultado em um dict simples adequado para respostas JSON.

        Retorna:
            Dict com todos os campos; ``status`` serializado como string.
        """
        return {
            "tool_name": self.tool_name,
            "status": self.status.value,
            "response_time_ms": self.response_time_ms,
            "http_status_code": self.http_status_code,
            "message": self.message,
            "checked_at": self.checked_at,
        }
