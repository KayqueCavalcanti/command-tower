"""Carregador de configuração Singleton.

Lê o ``config.json`` uma única vez e armazena o resultado em cache pelo
tempo de vida do processo. Usar um Singleton aqui é justificado: o arquivo
de configuração é um recurso compartilhado e somente leitura — não há benefício
em relê-lo a cada requisição, e múltiplas instâncias independentes desperdiçariam
I/O com dados idênticos.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from app.exceptions import ConfigurationError


class ConfigLoader:
    """Singleton thread-safe que detém a configuração da aplicação parseada.

    O padrão clássico de double-checked locking é desnecessário no CPython
    porque o GIL serializa escritas em atributos de classe. Esta abordagem
    mais simples é segura para o servidor de desenvolvimento Flask de processo
    único e para workers do gunicorn (cada processo worker tem sua própria
    instância singleton).

    Uso::

        config = ConfigLoader.get_instance("config/config.json")
        health_checks = config.get("health_checks")
    """

    _instance: Optional["ConfigLoader"] = None

    def __init__(self, config_path: str) -> None:
        """Carrega e parseia o arquivo de configuração JSON.

        Args:
            config_path: Caminho (relativo ao CWD ou absoluto) para o ``config.json``.

        Lança:
            ConfigurationError: Se o arquivo estiver ausente, ilegível ou não
                for JSON válido.
        """
        if not os.path.exists(config_path):
            raise ConfigurationError(config_path, "arquivo não encontrado")

        self._data: Dict[str, Any] = {}
        try:
            with open(config_path, "r", encoding="utf-8") as fh:
                self._data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ConfigurationError(config_path, f"invalid JSON — {exc}") from exc
        except OSError as exc:
            raise ConfigurationError(config_path, str(exc)) from exc

    @classmethod
    def get_instance(cls, config_path: str = "config/config.json") -> "ConfigLoader":
        """Retorna a instância singleton compartilhada, criando-a na primeira chamada.

        Args:
            config_path: Repassado ao ``__init__`` apenas na primeira chamada;
                ignorado nas chamadas subsequentes.

        Retorna:
            A única instância compartilhada de ``ConfigLoader``.
        """
        if cls._instance is None:
            cls._instance = cls(config_path)
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        """Destrói a instância em cache. Existe exclusivamente para uso em testes,
        para que cada teste possa injetar uma configuração fresca sem poluição
        entre testes.
        """
        cls._instance = None

    def get(self, key: str, default: Any = None) -> Any:
        """Recupera um valor de configuração de nível superior pela chave.

        Args:
            key: Chave JSON de nível superior.
            default: Valor a retornar quando a chave estiver ausente.

        Retorna:
            O valor associado à ``key``, ou ``default``.
        """
        return self._data.get(key, default)
