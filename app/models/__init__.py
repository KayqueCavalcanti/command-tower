# Pacote de modelos — objetos de transferência de dados simples (dataclasses).
# Nenhuma lógica de negócio vive aqui; são apenas objetos de valor.
from app.models.health import HealthResult, HealthStatus
from app.models.audit import AuditResult, AuditFlag

__all__ = ["HealthResult", "HealthStatus", "AuditResult", "AuditFlag"]
