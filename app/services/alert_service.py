"""Serviço de notificação de alertas.

Aplica o padrão Strategy para que a rota de health check dependa da
abstração ``AlertNotifier``, não do Slack especificamente. Um ``NullNotifier``
é usado quando nenhum webhook está configurado, eliminando verificações de
nulo nos locais de chamada (Null Object Pattern).
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod

import requests
from requests.exceptions import RequestException


class AlertNotifier(ABC):
    """Contrato para envio de alertas de mudança de estado para um canal externo."""

    @abstractmethod
    def notify(self, tool_name: str, old_status: str, new_status: str) -> None:
        """Despacha uma notificação para uma transição de status de ferramenta.

        Args:
            tool_name: Nome legível da ferramenta afetada.
            old_status: Status antes da transição.
            new_status: Status após a transição.
        """
        ...


class SlackNotifier(AlertNotifier):
    """Envia uma mensagem formatada para uma URL de incoming-webhook do Slack.

    Falhas de alerta são descartadas silenciosamente — monitorar os monitores
    criaria um loop infinito de falhas. Os chamadores não devem depender dos
    efeitos colaterais desta chamada ser concluída com sucesso.

    Args:
        webhook_url: URL completa do incoming-webhook do Slack.
    """

    _STATUS_EMOJI: dict = {
        "Online":    ":white_check_mark:",
        "Degradado": ":warning:",
        "Offline":   ":red_circle:",
    }

    _ALERT_COLOR: dict = {
        "Offline":   "#f85149",
        "Degradado": "#d29922",
        "Online":    "#3fb950",
    }

    def __init__(self, webhook_url: str) -> None:
        self._webhook_url = webhook_url

    def notify(self, tool_name: str, old_status: str, new_status: str) -> None:
        """Publica um bloco de attachment do Slack descrevendo a transição de estado.

        Args:
            tool_name: Nome da ferramenta que mudou de estado.
            old_status: String do status anterior.
            new_status: String do novo status.
        """
        old_emoji = self._STATUS_EMOJI.get(old_status, ":grey_question:")
        new_emoji = self._STATUS_EMOJI.get(new_status, ":grey_question:")
        color = self._ALERT_COLOR.get(new_status, "#8b949e")

        payload = {
            "text": ":rotating_light: *Torre de Comando* — Mudança de Estado Detectada",
            "attachments": [
                {
                    "color": color,
                    "fields": [
                        {
                            "title": "Ferramenta",
                            "value": tool_name,
                            "short": True,
                        },
                        {
                            "title": "Transição",
                            "value": f"{old_emoji} {old_status}  →  {new_emoji} {new_status}",
                            "short": True,
                        },
                    ],
                    "footer": "Torre de Comando | DevOps Monitor",
                    "ts": int(time.time()),
                }
            ],
        }

        try:
            requests.post(self._webhook_url, json=payload, timeout=5)
        except RequestException:
            pass


class NullNotifier(AlertNotifier):
    """Notificador no-op usado quando nenhuma URL de webhook está configurada.

    Elimina verificações do tipo ``if webhook_url`` em cada local de chamada —
    a rota sempre chama ``notifier.notify(...)`` sem saber se é uma implementação
    real ou nula (Null Object Pattern).
    """

    def notify(self, tool_name: str, old_status: str, new_status: str) -> None:
        """Não faz nada."""
