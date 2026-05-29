"""Modelos ORM do SQLAlchemy para persistência de dados.

Separados dos DTOs de domínio (``models/health.py``, ``models/audit.py``)
porque preocupações de persistência não devem vazar para a camada de domínio.
"""

from app.extensions import db


class HealthCheckRecord(db.Model):
    """Uma linha por execução de health check, mantida para análise de tendência.

    Atributos:
        id: Chave primária com autoincremento.
        tool_name: Nome da ferramenta monitorada.
        status: Representação em string do ``HealthStatus``.
        response_time_ms: Tempo de resposta, ou NULL quando a ferramenta estava offline.
        http_status_code: Código HTTP retornado, ou NULL em falha de conexão.
        message: Mensagem de detalhe produzida pelo checker.
        checked_at: String de timestamp UTC no formato ISO-8601.
    """

    __tablename__ = "health_check_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tool_name = db.Column(db.String(100), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False)
    response_time_ms = db.Column(db.Float, nullable=True)
    http_status_code = db.Column(db.Integer, nullable=True)
    message = db.Column(db.String(500), nullable=True)
    checked_at = db.Column(db.String(50), nullable=False)


class StateChangeRecord(db.Model):
    """Log de auditoria de cada transição de estado detectada pelo monitor.

    Atributos:
        id: Chave primária com autoincremento.
        tool_name: Nome da ferramenta afetada.
        old_status: Estado antes da transição.
        new_status: Estado após a transição.
        changed_at: String de timestamp UTC ISO-8601 do momento da detecção.
        alert_sent: Indica se um alerta Slack foi disparado com sucesso.
    """

    __tablename__ = "state_change_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tool_name = db.Column(db.String(100), nullable=False, index=True)
    old_status = db.Column(db.String(20), nullable=False)
    new_status = db.Column(db.String(20), nullable=False)
    changed_at = db.Column(db.String(50), nullable=False)
    alert_sent = db.Column(db.Boolean, default=False, nullable=False)
