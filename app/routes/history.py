"""Blueprint de Histórico — expõe dados persistidos de health check e alertas."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from app.services.history_repository import HealthHistoryRepository

history_bp = Blueprint("history", __name__, url_prefix="/api")


@history_bp.route("/health/history", methods=["GET"])
def get_health_history():
    """Retorna registros recentes de health check, opcionalmente filtrados por ferramenta.

    Parâmetros de query:
        tool (str): Filtra para uma única ferramenta pelo nome.
        limit (int): Máximo de registros por ferramenta (padrão 20, máximo 100).

    Retorna:
        Dict JSON mapeando nome da ferramenta → lista de objetos
        ``{status, response_time_ms, checked_at}`` em ordem cronológica ascendente.
        HTTP 200 sempre — um dict vazio significa que ainda não há dados.
    """
    tool_name = request.args.get("tool")
    limit = min(int(request.args.get("limit", 20)), 100)

    repo = HealthHistoryRepository()

    if tool_name:
        data = {tool_name: repo.get_recent_by_tool(tool_name, limit)}
    else:
        data = repo.get_all_recent(limit)

    return jsonify(data), 200


@history_bp.route("/alerts/history", methods=["GET"])
def get_alert_history():
    """Retorna eventos recentes de mudança de estado, do mais novo ao mais antigo.

    Parâmetros de query:
        limit (int): Máximo de eventos a retornar (padrão 10, máximo 50).

    Retorna:
        Array JSON de objetos de evento de mudança de estado.
    """
    limit = min(int(request.args.get("limit", 10)), 50)
    repo = HealthHistoryRepository()
    return jsonify(repo.get_recent_state_changes(limit)), 200
