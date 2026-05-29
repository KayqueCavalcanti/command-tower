"""Objetos de Transferência de Dados (DTOs) para resultados de auditoria."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import List


class AuditFlag(str, Enum):
    """Categorias de violações de conformidade que o motor de auditoria detecta.

    Usar um Enum em vez de strings brutas previne erros de digitação e
    fornece uma fonte única de verdade para todos os valores de flag possíveis.
    """

    INACTIVE_USER = "Usuário Inativo"
    UNAUTHORIZED_ADMIN = "Admin Não Autorizado"


@dataclass
class AuditResult:
    """Resultado para um único registro de usuário após aplicação de todas as regras.

    Atributos:
        user_id: Identificador numérico da fonte de dados.
        username: Nome de login do usuário.
        name: Nome de exibição do usuário.
        profile: Perfil/função do usuário (ex.: 'Admin', 'Developer').
        last_login: String de data ISO-8601 da última autenticação.
        status: String de status da conta na fonte de dados (ex.: 'active').
        flags: Lista de violações ``AuditFlag`` encontradas para este usuário.
            Uma lista vazia significa que o usuário passou em todas as verificações.
    """

    user_id: int
    username: str
    name: str
    profile: str
    last_login: str
    status: str
    flags: List[AuditFlag] = field(default_factory=list)

    @property
    def is_compliant(self) -> bool:
        """Retorna True se nenhuma violação foi encontrada para este usuário.

        Retorna:
            bool: True quando a lista de flags está vazia.
        """
        return len(self.flags) == 0

    def to_dict(self) -> dict:
        """Serializa o resultado em um dict simples adequado para respostas JSON.

        Retorna:
            Dict com todos os campos; flags serializadas como lista de strings.
        """
        return {
            "user_id": self.user_id,
            "username": self.username,
            "name": self.name,
            "profile": self.profile,
            "last_login": self.last_login,
            "status": self.status,
            "flags": [f.value for f in self.flags],
            "is_compliant": self.is_compliant,
        }
