"""Definições de regras de auditoria usando o padrão Strategy.

Cada regra é uma unidade independente e composável de lógica de negócio.
Adicionar uma nova verificação de conformidade significa criar uma nova subclasse
de ``AuditRule`` — zero alterações no código existente (Princípio Aberto/Fechado).

POR QUE ABC para as regras?
    As regras devem ser intercambiáveis em tempo de execução; o ``UserAuditor``
    não deve precisar saber *quais* regras executa, apenas que cada uma implementa
    ``evaluate``. A ABC impõe este contrato no momento de definição da classe,
    em vez de falhar silenciosamente em tempo de execução.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, datetime
from typing import List, Optional

from app.models.audit import AuditFlag


class AuditRule(ABC):
    """Contrato para uma única regra de auditoria composável.

    Cada regra avalia um registro de usuário e retorna zero ou mais flags.
    As regras são sem estado (stateless); todo o contexto necessário é passado
    pelo construtor para que a regra possa ser inicializada uma vez e reutilizada
    em muitos registros.
    """

    @abstractmethod
    def evaluate(self, user: dict) -> List[AuditFlag]:
        """Avalia um único registro de usuário contra esta regra.

        Args:
            user: Dict bruto representando um registro de usuário da fonte de dados.
                Chaves esperadas: ``username``, ``profile``, ``last_login``,
                ``status``.

        Retorna:
            Uma lista (possivelmente vazia) de violações ``AuditFlag``.
        """
        ...


class InactivityRule(AuditRule):
    """Sinaliza usuários cujo último login excede o limite de inatividade.

    Args:
        threshold_days: Número de dias de inatividade antes de um usuário ser sinalizado.
        reference_date: Data base para calcular a inatividade; padrão é hoje.
            Injetar este valor torna a regra trivialmente testável sem precisar
            fazer monkey-patch em ``datetime.today``.
    """

    def __init__(
        self,
        threshold_days: int = 30,
        reference_date: Optional[date] = None,
    ) -> None:
        self._threshold_days = threshold_days
        # Usa a data injetada nos testes; cai de volta para hoje em produção.
        self._reference_date = reference_date or date.today()

    def evaluate(self, user: dict) -> List[AuditFlag]:
        """Retorna a flag INACTIVE_USER se o último login ultrapassou o limite.

        Args:
            user: Dict de registro de usuário. Requer a chave ``last_login``
                no formato ``YYYY-MM-DD``.

        Retorna:
            Lista contendo ``AuditFlag.INACTIVE_USER`` ou lista vazia.
        """
        last_login_raw: str = user.get("last_login", "")

        try:
            last_login = datetime.strptime(last_login_raw, "%Y-%m-%d").date()
        except (ValueError, TypeError):
            # Data malformada é tratada como "nunca logou" → sinalizar.
            return [AuditFlag.INACTIVE_USER]

        days_inactive = (self._reference_date - last_login).days
        if days_inactive > self._threshold_days:
            return [AuditFlag.INACTIVE_USER]

        return []


class UnauthorizedAdminRule(AuditRule):
    """Sinaliza usuários que possuem perfil Admin mas não estão na lista de permissões.

    Args:
        authorized_admins: Coleção de usernames explicitamente aprovados para
            o perfil Admin. Usar um ``set`` mantém a busca em O(1).
    """

    _ADMIN_PROFILE = "Admin"

    def __init__(self, authorized_admins: List[str]) -> None:
        # Converte para set para buscas O(1); justificativa: a lista pode crescer
        # conforme a organização escala, tornando a busca linear custosa.
        self._authorized_admins = set(authorized_admins)

    def evaluate(self, user: dict) -> List[AuditFlag]:
        """Retorna a flag UNAUTHORIZED_ADMIN se o usuário é um admin não aprovado.

        Args:
            user: Dict de registro de usuário. Requer as chaves ``profile``
                e ``username``.

        Retorna:
            Lista contendo ``AuditFlag.UNAUTHORIZED_ADMIN`` ou lista vazia.
        """
        profile: str = user.get("profile", "")
        username: str = user.get("username", "")

        if profile == self._ADMIN_PROFILE and username not in self._authorized_admins:
            return [AuditFlag.UNAUTHORIZED_ADMIN]

        return []
