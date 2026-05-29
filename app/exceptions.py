"""Exceções customizadas da aplicação Torre de Comando.

Define uma hierarquia clara de exceções para que os chamadores possam
capturar modos de falha específicos sem inspecionar OSError ou exceções
brutas da biblioteca requests em cada camada.
"""


class TorreDeComandoError(Exception):
    """Exceção base para todos os erros de domínio da aplicação.

    Todas as exceções customizadas herdam desta classe para que um único
    bloco ``except TorreDeComandoError`` possa proteger todo o domínio.
    """


class ConfigurationError(TorreDeComandoError):
    """Lançada quando o arquivo de configuração está ausente, ilegível ou malformado.

    Args:
        path: Caminho no sistema de arquivos que foi tentado.
        reason: Descrição legível da causa da falha.
    """

    def __init__(self, path: str, reason: str) -> None:
        self.path = path
        self.reason = reason
        super().__init__(f"Erro de configuração em '{path}': {reason}")


class HealthCheckError(TorreDeComandoError):
    """Lançada quando um health check não pode ser executado de forma alguma.

    Distinto de um health check *com resultado negativo* (que retorna um
    ``HealthResult`` com status=OFFLINE). Esta exceção sinaliza um erro
    interno de programação, como um tipo de checker desconhecido solicitado
    à factory.

    Args:
        tool_name: Nome da ferramenta cujo check falhou.
        reason: Descrição legível da causa da falha.
    """

    def __init__(self, tool_name: str, reason: str) -> None:
        self.tool_name = tool_name
        self.reason = reason
        super().__init__(f"Erro de health check para '{tool_name}': {reason}")


class AuditError(TorreDeComandoError):
    """Lançada quando o pipeline de auditoria encontra um erro irrecuperável.

    Args:
        reason: Descrição legível da causa da falha.
    """

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"Erro de auditoria: {reason}")
