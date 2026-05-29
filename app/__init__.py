"""Factory da aplicação Flask.

Usar uma função factory (em vez de um objeto ``app`` em nível de módulo) permite:
- Múltiplas instâncias da aplicação com configurações diferentes nos testes.
- Inicialização adiada, prevenindo importações circulares.
"""

from __future__ import annotations

import os

from flask import Flask

from app.extensions import db
from app.services.config_loader import ConfigLoader


def create_app(config_path: str = "config/config.json") -> Flask:
    """Cria e configura a instância da aplicação Flask.

    Args:
        config_path: Caminho para o arquivo de configuração JSON.

    Retorna:
        Uma aplicação Flask totalmente configurada.
    """
    flask_app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    flask_app.config["CONFIG_PATH"] = config_path

    # URI do SQLite — a variável de ambiente DATABASE_URL sobrescreve para Docker/produção.
    data_dir = os.path.join(os.getcwd(), "data")
    os.makedirs(data_dir, exist_ok=True)
    db_uri = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(data_dir, 'torre_de_comando.db')}",
    )
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = db_uri
    flask_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(flask_app)

    with flask_app.app_context():
        from app.models import db_models  # noqa: F401 — registra os modelos ORM
        db.create_all()

    ConfigLoader.reset()
    ConfigLoader.get_instance(config_path)

    from app.routes.health import health_bp
    from app.routes.audit import audit_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.history import history_bp

    flask_app.register_blueprint(health_bp)
    flask_app.register_blueprint(audit_bp)
    flask_app.register_blueprint(dashboard_bp)
    flask_app.register_blueprint(history_bp)

    return flask_app
