"""Blueprint de Health Check.

Camada de rota enxuta: resolve dependências, delega aos serviços e
formata os resultados para HTTP. Nenhuma lógica de negócio vive aqui.
"""

from __future__ import annotations

import os

from flask import Blueprint, current_app, jsonify

from app.exceptions import ConfigurationError, HealthCheckError
from app.services.alert_service import NullNotifier, SlackNotifier
from app.services.config_loader import ConfigLoader
from app.services.health_check.factory import HealthCheckerFactory
from app.services.history_repository import HealthHistoryRepository
from app.services.state_tracker import ToolStateTracker

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.route("/health", methods=["GET"])
def get_health():
    """Executa todos os health checks configurados e retorna os resultados em JSON.

    Efeitos colaterais por requisição:
        1. Persiste cada resultado na tabela ``HealthCheckRecord``.
        2. Detecta transições de estado via ``ToolStateTracker``.
        3. Registra transições na tabela ``StateChangeRecord``.
        4. Dispara alerta Slack na transição (se webhook estiver configurado).

    Retorna HTTP 200 mesmo quando ferramentas estão OFFLINE — o status HTTP
    reflete a saúde da própria API, não das ferramentas monitoradas.

    Retorna:
        Array JSON de objetos com resultado de health check.
        HTTP 500 com mensagem de erro se a configuração for inválida.
    """
    try:
        config = ConfigLoader.get_instance(current_app.config["CONFIG_PATH"])
        tool_configs = config.get("health_checks", [])
    except ConfigurationError as exc:
        return jsonify({"error": str(exc)}), 500

    alert_config = config.get("alerts", {})
    # Variável de ambiente tem prioridade sobre config.json — mantém segredos fora do VCS.
    slack_url = (
        os.environ.get("SLACK_WEBHOOK_URL", "").strip()
        or alert_config.get("slack_webhook_url", "").strip()
    )
    notifier = SlackNotifier(slack_url) if slack_url else NullNotifier()

    repo = HealthHistoryRepository()
    tracker = ToolStateTracker.get_instance()
    results = []

    for tool_config in tool_configs:
        check_type = tool_config.get("type", "http")
        try:
            checker = HealthCheckerFactory.create(check_type)
            result = checker.check(tool_config)

            # Persistência — falha aqui nunca deve interromper a resposta de health.
            try:
                repo.save_result(result)
            except Exception:
                pass

            # Detecta transição de estado e alerta.
            old_status = tracker.update(result.tool_name, result.status.value)
            if old_status:
                alert_sent = False
                try:
                    notifier.notify(result.tool_name, old_status, result.status.value)
                    alert_sent = bool(slack_url)
                except Exception:
                    pass
                try:
                    repo.save_state_change(
                        result.tool_name, old_status, result.status.value, alert_sent
                    )
                except Exception:
                    pass

            results.append(result.to_dict())

        except HealthCheckError as exc:
            results.append({
                "tool_name": tool_config.get("name", "desconhecido"),
                "status": "Offline",
                "message": str(exc),
            })

    return jsonify(results), 200
