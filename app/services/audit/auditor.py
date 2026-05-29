"""UserAuditor: orquestra regras de auditoria contra uma lista de registros de usuários.

Implementa o padrão Composite / Pipeline: uma lista de regras é aplicada a
cada usuário e todas as flags resultantes são coletadas em objetos ``AuditResult``.
O auditor em si não sabe *nada* sobre regras individuais — conhece apenas a
interface ``AuditRule``. Novas regras são adicionadas passando-as no construtor,
não modificando esta classe.
"""

from __future__ import annotations

import json
import os
from typing import List

from app.exceptions import AuditError
from app.models.audit import AuditResult
from app.services.audit.rules import AuditRule


class UserAuditor:
    """Aplica um conjunto configurável de regras de auditoria a uma coleção de usuários.

    Esta classe é intencionalmente enxuta: lida com I/O (carregamento do arquivo JSON)
    e orquestração, delegando toda a lógica de negócio às regras injetadas.
    Isso facilita testar a orquestração separadamente de cada regra.

    Args:
        rules: Uma ou mais instâncias de ``AuditRule`` a aplicar. A ordem não
            importa porque as flags são coletadas, não encadeadas com curto-circuito.

    Uso::

        auditor = UserAuditor(
            rules=[InactivityRule(30), UnauthorizedAdminRule(["admin.ops"])],
        )
        resultados = auditor.run_from_file("config/users_mock.json")
    """

    def __init__(self, rules: List[AuditRule]) -> None:
        if not rules:
            raise AuditError("Ao menos uma AuditRule deve ser fornecida.")
        self._rules = rules

    def run_from_file(self, users_file: str) -> List[AuditResult]:
        """Carrega registros de usuários de um arquivo JSON e executa todas as regras.

        Args:
            users_file: Caminho para o arquivo JSON contendo uma lista de objetos de usuário.

        Retorna:
            Lista de ``AuditResult`` — um por usuário no arquivo.

        Lança:
            AuditError: Se o arquivo estiver ausente, ilegível ou não for JSON válido.
        """
        users = self._load_users(users_file)
        return self._evaluate(users)

    def run(self, users: List[dict]) -> List[AuditResult]:
        """Executa todas as regras contra uma lista de dicts de usuários já carregada.

        Separado de ``run_from_file`` para que os chamadores possam fornecer usuários
        de qualquer fonte (CSV, banco de dados, API) sem duplicar a lógica de
        orquestração.

        Args:
            users: Lista de dicts de registro de usuário.

        Retorna:
            Lista de ``AuditResult`` — um por usuário.
        """
        return self._evaluate(users)

    def _load_users(self, users_file: str) -> List[dict]:
        """Lê e parseia o arquivo JSON de usuários.

        Args:
            users_file: Caminho no sistema de arquivos para o arquivo JSON.

        Retorna:
            Lista de dicts de registro de usuário.

        Lança:
            AuditError: Encapsula ``FileNotFoundError``, ``PermissionError`` e
                ``json.JSONDecodeError`` com uma mensagem amigável ao usuário.
        """
        if not os.path.exists(users_file):
            raise AuditError(f"Arquivo de usuários não encontrado: '{users_file}'")

        try:
            with open(users_file, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise AuditError(f"Invalid JSON in '{users_file}': {exc}") from exc
        except OSError as exc:
            raise AuditError(str(exc)) from exc

        if not isinstance(data, list):
            raise AuditError(
                f"Expected a JSON array in '{users_file}', got {type(data).__name__}"
            )

        return data

    def _evaluate(self, users: List[dict]) -> List[AuditResult]:
        """Aplica todas as regras a cada usuário e agrega as flags.

        Args:
            users: Lista parseada de dicts de registro de usuário.

        Retorna:
            Lista de ``AuditResult`` com as flags preenchidas.
        """
        results: List[AuditResult] = []

        for user in users:
            flags = []
            for rule in self._rules:
                # Cada regra retorna uma lista — extend permite N flags por regra.
                flags.extend(rule.evaluate(user))

            results.append(
                AuditResult(
                    user_id=user.get("id", 0),
                    username=user.get("username", ""),
                    name=user.get("name", ""),
                    profile=user.get("profile", ""),
                    last_login=user.get("last_login", ""),
                    status=user.get("status", ""),
                    flags=flags,
                )
            )

        return results
