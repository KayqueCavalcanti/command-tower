"""Extensões Flask compartilhadas.

Definidas em módulo separado para evitar importações circulares: os blueprints
podem importar ``db`` daqui sem precisar importar o pacote ``app`` completo.
"""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
