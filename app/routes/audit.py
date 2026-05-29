"""Blueprint de Auditoria.

Conecta o ConfigLoader, as regras de auditoria e o UserAuditor,
retornando os resultados em JSON. Nenhuma lógica de regra vive neste módulo.
"""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify

from app.exceptions import AuditError, ConfigurationError
from app.services.audit.auditor import UserAuditor
from app.services.audit.rules import InactivityRule, UnauthorizedAdminRule
from app.services.config_loader import ConfigLoader

audit_bp = Blueprint("audit", __name__, url_prefix="/api")


@audit_bp.route("/audit", methods=["GET"])
def get_audit():
    """Executa a auditoria de usuários e retorna os resultados em JSON.

    Retorna:
        Objeto JSON com ``summary`` (contagens) e ``users`` (lista de resultados).
        HTTP 500 com mensagem de erro em caso de falha de configuração ou I/O.
    """
    try:
        config = ConfigLoader.get_instance(current_app.config["CONFIG_PATH"])
        audit_config = config.get("audit", {})
    except ConfigurationError as exc:
        return jsonify({"error": str(exc)}), 500

    threshold_days: int = audit_config.get("inactivity_threshold_days", 30)
    authorized_admins: list = audit_config.get("authorized_admins", [])
    users_file: str = audit_config.get("users_file", "config/users_mock.json")

    rules = [
        InactivityRule(threshold_days=threshold_days),
        UnauthorizedAdminRule(authorized_admins=authorized_admins),
    ]

    try:
        auditor = UserAuditor(rules=rules)
        results = auditor.run_from_file(users_file)
    except AuditError as exc:
        return jsonify({"error": str(exc)}), 500

    flagged_count = sum(1 for r in results if not r.is_compliant)

    return jsonify({
        "summary": {
            "total_users": len(results),
            "flagged": flagged_count,
            "compliant": len(results) - flagged_count,
        },
        "users": [r.to_dict() for r in results],
    }), 200
