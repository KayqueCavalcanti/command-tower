"""Blueprint do Dashboard — serve a página HTML principal."""

from flask import Blueprint, render_template

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/", methods=["GET"])
def index():
    """Renderiza a página principal do dashboard.

    A página busca dados de ``/api/health`` e ``/api/audit`` via JavaScript
    após o carregamento, mantendo o template livre de injeção de dados pelo
    lado Python e tornando a página atualizável de forma independente.

    Retorna:
        Template ``dashboard.html`` renderizado.
    """
    return render_template("dashboard.html")
