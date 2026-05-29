"""Repositório para persistência e consulta do histórico de health checks.

Segue o padrão Repository: os chamadores trabalham com objetos de domínio
(``HealthResult``) e dicts simples, nunca com internals do SQLAlchemy.
O repositório é o único responsável pelo gerenciamento de sessão do banco.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List

from app.extensions import db
from app.models.db_models import HealthCheckRecord, StateChangeRecord
from app.models.health import HealthResult


class HealthHistoryRepository:
    """Persiste resultados de health check e eventos de mudança de estado.

    Todos os métodos assumem que são chamados dentro de um contexto de aplicação
    Flask, o que é garantido quando invocados a partir de um handler de rota.
    """

    def save_result(self, result: HealthResult) -> None:
        """Persiste um único resultado de health check no banco de dados.

        Args:
            result: O objeto de valor ``HealthResult`` a ser armazenado.
        """
        record = HealthCheckRecord(
            tool_name=result.tool_name,
            status=result.status.value,
            response_time_ms=result.response_time_ms,
            http_status_code=result.http_status_code,
            message=result.message[:500] if result.message else "",
            checked_at=result.checked_at,
        )
        db.session.add(record)
        db.session.commit()

    def save_state_change(
        self,
        tool_name: str,
        old_status: str,
        new_status: str,
        alert_sent: bool = False,
    ) -> None:
        """Registra um evento de transição de estado.

        Args:
            tool_name: Nome da ferramenta que mudou de estado.
            old_status: String do status anterior.
            new_status: String do novo status.
            alert_sent: Indica se um alerta externo foi despachado com sucesso.
        """
        record = StateChangeRecord(
            tool_name=tool_name,
            old_status=old_status,
            new_status=new_status,
            changed_at=datetime.now(timezone.utc).isoformat(),
            alert_sent=alert_sent,
        )
        db.session.add(record)
        db.session.commit()

    def get_recent_by_tool(self, tool_name: str, limit: int = 20) -> List[dict]:
        """Retorna os registros de health check mais recentes de uma ferramenta.

        Os registros são retornados em ordem cronológica ascendente (mais antigo
        primeiro) para que o frontend possa plotá-los da esquerda para a direita
        sem precisar inverter a lista.

        Args:
            tool_name: Ferramenta a consultar.
            limit: Número máximo de registros a retornar (limitado pelo chamador).

        Retorna:
            Lista de dicts com as chaves ``status``, ``response_time_ms``,
            ``checked_at``.
        """
        records = (
            HealthCheckRecord.query
            .filter_by(tool_name=tool_name)
            .order_by(HealthCheckRecord.id.desc())
            .limit(limit)
            .all()
        )
        # Inverte para que a lista fique em ordem cronológica ascendente para os sparklines.
        return [self._row_to_dict(r) for r in reversed(records)]

    def get_all_recent(self, limit: int = 20) -> Dict[str, List[dict]]:
        """Retorna registros recentes agrupados por nome de ferramenta.

        Args:
            limit: Registros por ferramenta.

        Retorna:
            Dict mapeando nome da ferramenta → lista de dicts de registros.
        """
        tool_names = (
            db.session.query(HealthCheckRecord.tool_name).distinct().all()
        )
        return {name: self.get_recent_by_tool(name, limit) for (name,) in tool_names}

    def get_recent_state_changes(self, limit: int = 10) -> List[dict]:
        """Retorna os eventos de mudança de estado mais recentes, do mais novo ao mais antigo.

        Args:
            limit: Número máximo de eventos a retornar.

        Retorna:
            Lista de dicts com as chaves ``tool_name``, ``old_status``,
            ``new_status``, ``changed_at``, ``alert_sent``.
        """
        records = (
            StateChangeRecord.query
            .order_by(StateChangeRecord.id.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "tool_name": r.tool_name,
                "old_status": r.old_status,
                "new_status": r.new_status,
                "changed_at": r.changed_at,
                "alert_sent": r.alert_sent,
            }
            for r in records
        ]

    @staticmethod
    def _row_to_dict(record: HealthCheckRecord) -> dict:
        return {
            "status": record.status,
            "response_time_ms": record.response_time_ms,
            "checked_at": record.checked_at,
        }
