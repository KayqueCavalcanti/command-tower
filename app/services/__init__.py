# Pacote de serviços — toda a lógica de negócio vive aqui, desacoplada do Flask.
from app.services.config_loader import ConfigLoader

__all__ = ["ConfigLoader"]
