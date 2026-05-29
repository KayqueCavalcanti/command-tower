"""Singleton em memória que rastreia o último estado conhecido de cada ferramenta.

POR QUE em memória em vez do banco de dados?
    Ler o banco a cada requisição de health check adiciona latência para algo
    que muda raramente. O Singleton mantém o estado quente entre requisições
    dentro do mesmo processo. O banco de dados (StateChangeRecord) é o log
    de auditoria durável; este tracker é a camada de consulta rápida.

    Tradeoff: o estado é perdido ao reiniciar o processo. Na primeira execução
    após reinício, a primeira verificação de cada ferramenta não possui
    ``old_status``, portanto nenhum alerta espúrio é disparado — uma escolha
    deliberada e segura.
"""

from __future__ import annotations

from typing import Dict, Optional


class ToolStateTracker:
    """Mantém o último status visto de cada ferramenta monitorada.

    Uso::

        tracker = ToolStateTracker.get_instance()
        status_anterior = tracker.update("GitLab", "Offline")
        if status_anterior:
            # houve transição de estado — status_anterior era o valor prévio
            ...
    """

    _instance: Optional["ToolStateTracker"] = None

    def __init__(self) -> None:
        self._states: Dict[str, str] = {}

    @classmethod
    def get_instance(cls) -> "ToolStateTracker":
        """Retorna a instância singleton compartilhada.

        Retorna:
            A única instância compartilhada de ``ToolStateTracker``.
        """
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """Destrói a instância em cache. Exclusivo para isolamento de testes."""
        cls._instance = None

    def update(self, tool_name: str, new_status: str) -> Optional[str]:
        """Registra o novo status e retorna o anterior se houve mudança.

        Args:
            tool_name: Identificador da ferramenta.
            new_status: String de status recém-observada.

        Retorna:
            A string de status anterior se ocorreu transição,
            ``None`` se é a primeira observação ou o status não mudou.
        """
        old = self._states.get(tool_name)
        self._states[tool_name] = new_status
        # None significa "primeira vez visto" — sem alerta no cold start.
        return old if (old is not None and old != new_status) else None

    def snapshot(self) -> Dict[str, str]:
        """Retorna uma cópia do mapa de estados atual.

        Retorna:
            Dict mapeando nome da ferramenta para seu último status conhecido.
        """
        return dict(self._states)
