<h1 align="center">⚙️ Torre de Comando</h1>

<p align="center">
  <strong>Dashboard de Monitoramento e Governança de Ferramentas DevOps</strong><br/>
  Portfólio técnico para a vaga de Analista Júnior de DevOps — Sustentação, Governança e Melhoria Contínua
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-3.0-lightgrey?logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/SQLite-persistência-003B57?logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/Docker-containerizado-2496ED?logo=docker&logoColor=white" />
  <img src="https://img.shields.io/badge/GitLab_CI-pipeline-FC6D26?logo=gitlab&logoColor=white" />
  <img src="https://img.shields.io/badge/testes-25%20passed-3fb950" />
  <img src="https://img.shields.io/badge/linter-flake8%20clean-green" />
</p>

---

## 📋 Índice

1. [Sobre o Projeto](#sobre-o-projeto)
2. [Screenshots](#screenshots)
3. [Arquitetura](#arquitetura)
4. [Design Patterns Aplicados](#design-patterns-aplicados)
5. [Princípios SOLID](#princípios-solid)
6. [Estrutura de Diretórios](#estrutura-de-diretórios)
7. [API Reference](#api-reference)
8. [Como Executar](#como-executar)
9. [Testes](#testes)
10. [Pipeline CI/CD](#pipeline-cicd)
11. [Stack Tecnológico](#stack-tecnológico)
12. [Decisões Técnicas e Tradeoffs](#decisões-técnicas-e-tradeoffs)
13. [Próximos Passos](#próximos-passos)

---

## Sobre o Projeto

A **Torre de Comando** é uma aplicação web full-stack construída do zero em Python/Flask que centraliza dois pilares críticos da sustentação DevOps:

| Módulo | Responsabilidade |
|---|---|
| 🟢 **Health Check** | Sonda GitLab, Nexus, UrbanCode e Apptio via HTTP GET, classifica cada ferramenta como `Online`, `Degradado` ou `Offline` com base em código de status e latência, e persiste o histórico em SQLite para análise de tendência via sparklines |
| 🔍 **Auditoria de Usuários** | Aplica regras de conformidade configuráveis sobre uma base de usuários: detecta inativos há mais de 30 dias e administradores não autorizados. Cada regra é um componente independente e substituível |
| 🔔 **Alertas** | Detecta transições de estado (Online → Offline) e dispara notificações via Slack Incoming Webhook, registrando cada evento no banco de dados |

O projeto foi construído aplicando rigorosamente **Clean Code**, **Design Patterns GoF** e os cinco **princípios SOLID**, com código que demonstra maturidade técnica além do esperado para um Júnior.

---

## Screenshots

> Adicione as imagens em `docs/screenshots/` e atualize os caminhos abaixo.

### Dashboard Principal
![Dashboard Torre de Comando](docs/screenshots/dashboard.png)

> O dashboard exibe os 4 cards de status das ferramentas (com sparklines de latência), a tabela de auditoria com badges de conformidade/irregularidade e o histórico de transições de estado. Atualização automática a cada 60 segundos com barra de progresso visual.

### Exemplo de Estado Online/Offline
```
┌─────────────────────┐   ┌─────────────────────┐
│  GitLab             │   │  UrbanCode           │
│  ● Online           │   │  ○ Offline           │
│  Latência  416ms    │   │  Latência   –        │
│  HTTP      200      │   │  HTTP       –        │
│  ▁▂▃▂▄▃▂▅  416ms   │   │  Falha de conexão    │
└─────────────────────┘   └─────────────────────┘
```

### Auditoria de Usuários
```
┌──────────────┬────────────┬─────────┬────────────┬──────────────────────────────────┐
│ Usuário      │ Nome       │ Perfil  │ Último Login│ Ocorrências                     │
├──────────────┼────────────┼─────────┼────────────┼──────────────────────────────────┤
│ ana.costa    │ Ana Costa  │ Admin   │ 2026-04-01  │ ⚠ Usuário Inativo  ⚠ Admin N.A. │
│ admin.ops    │ Ops Admin  │ Admin   │ 2026-05-27  │ ✓ Conforme                      │
│ carlos.lima  │ Carlos Lima│Developer│ 2026-03-10  │ ⚠ Usuário Inativo               │
└──────────────┴────────────┴─────────┴────────────┴──────────────────────────────────┘
```

---

## Arquitetura

A aplicação segue uma **arquitetura em camadas** (Layered Architecture), com separação rígida de responsabilidades. Nenhuma camada conhece os detalhes internos da camada abaixo dela.

```
╔══════════════════════════════════════════════════════════════════════╗
║                     CAMADA DE APRESENTAÇÃO                           ║
║  GET /           GET /api/health    GET /api/audit   GET /api/*      ║
║  dashboard.py    health.py          audit.py         history.py      ║
╚══════════════════════════════╤═══════════════════════════════════════╝
                               │  Instancia serviços, formata HTTP
╔══════════════════════════════▼═══════════════════════════════════════╗
║                      CAMADA DE SERVIÇO                               ║
║  ┌──────────────────────┐   ┌──────────────────────────────────────┐ ║
║  │   Health Check       │   │           Auditoria                  │ ║
║  │  HealthCheckerFactory│   │  UserAuditor                         │ ║
║  │  HttpHealthChecker   │   │  InactivityRule                      │ ║
║  │  ToolStateTracker    │   │  UnauthorizedAdminRule                │ ║
║  │  AlertNotifier       │   │                                      │ ║
║  └──────────────────────┘   └──────────────────────────────────────┘ ║
║  ┌────────────────────────────────────────────────────────────────┐  ║
║  │  Infraestrutura de Serviço                                     │  ║
║  │  ConfigLoader (Singleton)    HealthHistoryRepository           │  ║
║  └────────────────────────────────────────────────────────────────┘  ║
╚══════════════════════════════╤═══════════════════════════════════════╝
                               │  Trabalha com objetos de valor
╔══════════════════════════════▼═══════════════════════════════════════╗
║                      CAMADA DE DOMÍNIO                               ║
║  HealthResult (frozen dataclass)    AuditResult (dataclass)          ║
║  HealthStatus (str, Enum)           AuditFlag   (str, Enum)          ║
║  TorreDeComandoError / hierarquia de exceções customizadas           ║
╚══════════════════════════════╤═══════════════════════════════════════╝
                               │  Persiste e lê dados
╔══════════════════════════════▼═══════════════════════════════════════╗
║                    CAMADA DE INFRAESTRUTURA                          ║
║  SQLite (Flask-SQLAlchemy)          config.json                      ║
║  HealthCheckRecord (ORM)            users_mock.json                  ║
║  StateChangeRecord (ORM)                                             ║
╚══════════════════════════════════════════════════════════════════════╝
```

**Por que essa arquitetura?**
- As **rotas Flask** nunca contêm lógica de negócio — são apenas adaptadores HTTP que instanciam serviços e formatam respostas
- Os **serviços** são testáveis de forma isolada porque não dependem do contexto do Flask
- Os **modelos de domínio** são objetos de valor imutáveis que transitam entre as camadas sem efeitos colaterais

---

## Design Patterns Aplicados

### 1. Strategy Pattern — Health Check

**Problema:** cada tipo de ferramenta (HTTP, TCP, ping de banco) exige um mecanismo de verificação diferente. Hardcodar `if tool_type == "http":` quebraria o Princípio Aberto/Fechado e tornaria o código difícil de estender.

**Solução:** `HealthCheckStrategy` (ABC) define o contrato. Cada mecanismo concreto é uma classe independente. A `HealthCheckerFactory` mapeia o tipo string para a classe correta.

```
HealthCheckStrategy (ABC)
       │
       ├── HttpHealthChecker  ← implementado
       ├── TcpHealthChecker   ← pode ser adicionado sem tocar código existente
       └── DatabaseChecker    ← idem
```

```python
# Extensão sem modificação — OCP em prática:
class TcpHealthChecker(HealthCheckStrategy):
    def check(self, tool_config: dict) -> HealthResult:
        ...

HealthCheckerFactory.register("tcp", TcpHealthChecker)
# A rota /api/health não precisa de nenhuma alteração
```

---

### 2. Factory Pattern — HealthCheckerFactory

**Problema:** a rota Flask não deveria saber qual classe concreta instanciar. Isso criaria acoplamento desnecessário entre a camada de apresentação e a de serviço.

**Solução:** a `HealthCheckerFactory` centraliza o mapeamento `tipo → classe`. A rota só conhece a abstração `HealthCheckStrategy`.

```python
# Em health.py — a rota depende da abstração, não da implementação:
checker = HealthCheckerFactory.create(tool_config["type"])  # retorna HealthCheckStrategy
result  = checker.check(tool_config)                        # polimorfismo puro
```

---

### 3. Singleton Pattern — ConfigLoader

**Problema:** `config.json` é lido em toda requisição ao `/api/health` e `/api/audit`. Relê-lo a cada request desperdiça I/O em um recurso que não muda durante a execução.

**Solução:** `ConfigLoader.get_instance()` garante uma única leitura por processo. O método `reset()` existe para testes — evidência de que a testabilidade foi considerada no design, não adicionada depois.

```python
# Primeira chamada: lê o arquivo e armazena em cache
config = ConfigLoader.get_instance("config/config.json")

# Todas as chamadas seguintes: retorna o cache — zero I/O
config = ConfigLoader.get_instance()
```

---

### 4. Null Object Pattern — NullNotifier

**Problema:** quando `SLACK_WEBHOOK_URL` não está configurado, a rota precisaria checar `if slack_url:` antes de cada `notifier.notify(...)`. Guardinhas `if` espalhados pelo código são um sinal de design fraco.

**Solução:** `NullNotifier` implementa `AlertNotifier` sem fazer nada. A rota sempre chama `notifier.notify(...)` sem saber se há ou não um webhook real.

```python
# A rota nunca sabe se está falando com Slack ou com /dev/null:
notifier = SlackNotifier(slack_url) if slack_url else NullNotifier()
notifier.notify(tool_name, old_status, new_status)  # sempre seguro
```

---

### 5. Repository Pattern — HealthHistoryRepository

**Problema:** os handlers de rota não devem conhecer SQLAlchemy. Misturar `db.session.query(...)` nas rotas acopla a apresentação à persistência.

**Solução:** `HealthHistoryRepository` encapsula todo o acesso ao banco. As rotas trabalham com `HealthResult` (objeto de domínio) e recebem `List[dict]` de volta — nunca ORM objects.

---

### 6. Strategy Composta — Regras de Auditoria

**Problema:** as regras de conformidade mudam frequentemente em ambientes reais. Adicionar uma nova regra não pode exigir modificação do orquestrador.

**Solução:** `AuditRule` (ABC) + composição no construtor. `UserAuditor` não sabe *quais* regras executa — apenas que cada uma implementa `evaluate()`.

```python
# Hoje:
auditor = UserAuditor(rules=[InactivityRule(30), UnauthorizedAdminRule(["admin.ops"])])

# Amanhã, nova regra de conformidade — zero mudanças no UserAuditor:
auditor = UserAuditor(rules=[
    InactivityRule(30),
    UnauthorizedAdminRule(["admin.ops"]),
    MfaDisabledRule(),          # nova regra
    WeakPasswordRule(),         # e mais uma
])
```

---

## Princípios SOLID

| Princípio | Onde foi aplicado | Como |
|---|---|---|
| **S** — Single Responsibility | Todas as classes | `HttpHealthChecker` só verifica HTTP. `UserAuditor` só orquestra. `ConfigLoader` só carrega configuração. |
| **O** — Open/Closed | `HealthCheckerFactory`, `UserAuditor` | Novos tipos de checker e novas regras de auditoria são adicionados **sem modificar** código existente |
| **L** — Liskov Substitution | `HealthCheckStrategy`, `AuditRule`, `AlertNotifier` | `NullNotifier` substitui `SlackNotifier` sem quebrar nada. `HttpHealthChecker` substitui qualquer `HealthCheckStrategy` |
| **I** — Interface Segregation | ABCs focadas | `AuditRule` tem apenas `evaluate()`. `HealthCheckStrategy` tem apenas `check()`. Sem métodos que as implementações não usam |
| **D** — Dependency Inversion | Rotas Flask | As rotas dependem de `HealthCheckStrategy` e `AuditRule` (abstrações), não de `HttpHealthChecker` ou `InactivityRule` (concretos) |

---

## Estrutura de Diretórios

```
command-tower/
│
├── app/                            ← Núcleo da aplicação
│   ├── __init__.py                 ← Flask App Factory
│   ├── exceptions.py               ← Hierarquia: TorreDeComandoError → sub-exceções
│   ├── extensions.py               ← SQLAlchemy isolado para evitar import circular
│   │
│   ├── models/                     ← Objetos de valor (imutáveis, sem lógica)
│   │   ├── health.py               ← HealthResult (frozen dataclass), HealthStatus (Enum)
│   │   ├── audit.py                ← AuditResult, AuditFlag (Enum)
│   │   └── db_models.py            ← ORM: HealthCheckRecord, StateChangeRecord
│   │
│   ├── services/                   ← Toda a lógica de negócio
│   │   ├── config_loader.py        ← Singleton — lê config.json uma vez por processo
│   │   ├── state_tracker.py        ← Singleton — detecta transições de estado
│   │   ├── alert_service.py        ← Strategy: SlackNotifier, NullNotifier
│   │   ├── history_repository.py   ← Repository — abstrai SQLAlchemy das rotas
│   │   │
│   │   ├── health_check/
│   │   │   ├── base.py             ← ABC HealthCheckStrategy
│   │   │   ├── http_checker.py     ← Implementação concreta (HTTP GET)
│   │   │   └── factory.py          ← Factory — mapeia "http" → HttpHealthChecker
│   │   │
│   │   └── audit/
│   │       ├── rules.py            ← ABC AuditRule + InactivityRule + UnauthorizedAdminRule
│   │       └── auditor.py          ← Orquestrador: aplica N regras em M usuários
│   │
│   └── routes/                     ← Camada HTTP — zero lógica de negócio
│       ├── health.py               ← GET /api/health
│       ├── audit.py                ← GET /api/audit
│       ├── history.py              ← GET /api/health/history, GET /api/alerts/history
│       └── dashboard.py            ← GET /
│
├── config/
│   ├── config.json                 ← URLs, timeouts, admins autorizados, webhook Slack
│   └── users_mock.json             ← 10 usuários simulados com cenários variados
│
├── tests/
│   ├── test_health_check.py        ← 9 testes (mocks de rede via pytest-mock)
│   └── test_audit.py               ← 16 testes (injeção de data para determinismo)
│
├── templates/
│   └── dashboard.html              ← SPA: Fetch API, sparklines SVG, countdown timer
│
├── static/
│   └── style.css                   ← Tema dark navy — zero dependências externas
│
├── Dockerfile                      ← python:3.11-slim, usuário não-root, health check
├── docker-compose.yml              ← Volume SQLite, variável de ambiente para Slack
├── .gitlab-ci.yml                  ← Pipeline: lint → test → smoke build
├── requirements.txt
└── run.py                          ← Entry point (dev: Flask, prod: gunicorn)
```

---

## API Reference

### `GET /api/health`

Executa todos os health checks configurados. Persiste cada resultado no SQLite e dispara alerta Slack se o estado de alguma ferramenta mudou.

**Resposta `200 OK`:**
```json
[
  {
    "tool_name": "GitLab",
    "status": "Online",
    "response_time_ms": 416.24,
    "http_status_code": 200,
    "message": "https://gitlab.com",
    "checked_at": "2026-05-29T07:23:28+00:00"
  },
  {
    "tool_name": "UrbanCode",
    "status": "Offline",
    "response_time_ms": null,
    "http_status_code": null,
    "message": "Falha de conexão: ConnectionError",
    "checked_at": "2026-05-29T07:23:29+00:00"
  }
]
```

> **Decisão de design:** retorna HTTP 200 mesmo quando ferramentas estão Offline. O status HTTP reflete a saúde da **própria API**, não das ferramentas monitoradas. Um HTTP 503 quebraria clientes que esperam sempre processar o corpo da resposta.

---

### `GET /api/audit`

Aplica todas as regras de conformidade configuradas sobre os usuários do `users_mock.json`.

**Resposta `200 OK`:**
```json
{
  "summary": {
    "total_users": 10,
    "flagged": 6,
    "compliant": 4
  },
  "users": [
    {
      "username": "ana.costa",
      "profile": "Admin",
      "last_login": "2026-04-01",
      "flags": ["Usuário Inativo", "Admin Não Autorizado"],
      "is_compliant": false
    }
  ]
}
```

---

### `GET /api/health/history?limit=20&tool=GitLab`

Retorna o histórico de health checks para plotagem dos sparklines.

| Parâmetro | Tipo | Padrão | Descrição |
|---|---|---|---|
| `limit` | int | 20 | Registros por ferramenta (máx. 100) |
| `tool` | string | — | Filtra uma única ferramenta |

---

### `GET /api/alerts/history?limit=10`

Retorna as últimas transições de estado detectadas (ex.: Online → Offline).

---

## Como Executar

### Pré-requisitos

- Python 3.11+ **ou** Docker
- Git

---

### Opção 1 — Ambiente Local (Desenvolvimento)

```bash
# 1. Clone o repositório
git clone <url-do-repositorio>
cd command-tower

# 2. Crie e ative um ambiente virtual (boa prática)
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
.venv\Scripts\activate           # Windows

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Execute
python run.py
```

Acesse **http://localhost:5000**

---

### Opção 2 — Docker (Recomendado para demonstração)

```bash
# Build e start com uma linha
docker compose up --build

# Executar em segundo plano
docker compose up -d

# Acompanhar logs em tempo real
docker compose logs -f

# Parar
docker compose down
```

> O SQLite persiste em `./data/torre_de_comando.db` via volume montado — os dados sobrevivem a reinicializações do container.

---

### Configuração de Alertas Slack (Opcional)

1. Crie um arquivo `.env` na raiz do projeto:
   ```
   SLACK_WEBHOOK_URL=https://hooks.slack.com/services/XXXX/YYYY/ZZZZ
   ```
2. Execute normalmente com `docker compose up` ou `python run.py`

> Quando `SLACK_WEBHOOK_URL` não está definido, o `NullNotifier` é usado automaticamente — sem erro, sem configuração obrigatória.

---

### Configuração das Ferramentas Monitoradas

Edite `config/config.json` para apontar para suas ferramentas reais:

```json
{
  "health_checks": [
    {
      "name": "GitLab Interno",
      "url": "https://gitlab.minha-empresa.com",
      "timeout": 5,
      "type": "http",
      "expected_status_codes": [200, 302]
    }
  ],
  "audit": {
    "inactivity_threshold_days": 30,
    "authorized_admins": ["admin.ops", "sre.lead"]
  }
}
```

---

## Testes

```bash
# Executar todos os testes com saída detalhada
pytest tests/ -v

# Com relatório de cobertura
pytest tests/ -v --cov=app --cov-report=term-missing

# Linter (deve retornar zero avisos)
flake8 app/ tests/ run.py --max-line-length=120 --extend-ignore=W503
```

### Resultado Esperado

```
25 passed in 0.92s
```

### Estratégia de Testes

| Técnica | Aplicada em | Por quê |
|---|---|---|
| **Mock de rede** | `test_health_check.py` | `requests.get` é substituído por `MagicMock` para que os testes sejam determinísticos, rápidos e não dependam de internet |
| **Injeção de data** | `InactivityRule(reference_date=...)` | Elimina dependência de `datetime.today()` — o teste sempre passa, independente de quando é executado |
| **Testes de fronteira** | `test_flags_user_at_threshold_boundary` | Verifica o comportamento exato no limite dos 30 dias (> vs >=) |
| **Isolamento de estado** | `ConfigLoader.reset()`, `HealthCheckerFactory._registry` com `try/finally` | Cada teste parte de estado limpo — sem poluição entre testes |

---

## Pipeline CI/CD

O arquivo `.gitlab-ci.yml` implementa uma pipeline de **3 estágios com falha rápida**:

```
┌─────────────────────────────────────────────────────────┐
│  git push / Merge Request                               │
└───────────────────┬─────────────────────────────────────┘
                    │
          ┌─────────▼──────────┐
          │  Stage 1: lint     │  flake8 — falha em < 1s se houver erro
          │  ⏱ ~15s            │  de estilo, antes de gastar tempo em testes
          └─────────┬──────────┘
                    │ apenas se lint passar
          ┌─────────▼──────────┐
          │  Stage 2: test     │  pytest com cobertura → artefato XML
          │  ⏱ ~30s            │  visível no widget do Merge Request
          └─────────┬──────────┘
                    │ apenas se testes passarem
          ┌─────────▼──────────┐
          │  Stage 3: build    │  Smoke test — verifica que a App Factory
          │  ⏱ ~20s            │  inicializa sem erros de import/config
          └────────────────────┘
```

**Por que três estágios separados?**  
Um linter executa em ~15s. Um conjunto de testes pode levar minutos. Rodar o linter primeiro significa que erros de estilo são detectados rapidamente, sem gastar os créditos de CI em testes que seriam descartados de qualquer forma.

**Por que o smoke test separado?**  
Testes unitários verificam lógica isolada com mocks. O smoke test verifica que os imports reais funcionam juntos — um arquivo de configuração ausente ou uma dependência quebrada seria detectado aqui mesmo que todos os testes unitários passassem.

---

## Stack Tecnológico

| Camada | Tecnologia | Versão | Justificativa |
|---|---|---|---|
| Backend | **Python** | 3.11 | Tipagem estática opcional, dataclasses, `Enum` — produtividade com legibilidade |
| Framework web | **Flask** | 3.0 | Micro-framework: sem "mágica" implícita, arquitetura explícita e testável |
| ORM / Banco | **Flask-SQLAlchemy + SQLite** | 3.1 | Zero dependências externas para rodar — SQLite suficiente para portfólio/desenvolvimento |
| HTTP Client | **requests** | 2.32 | Biblioteca padrão de mercado para HTTP em Python |
| Servidor produção | **gunicorn** | 22.0 | WSGI server de produção para deploy com Docker |
| Testes | **pytest + pytest-mock** | 8.2 | Sintaxe limpa, fixtures, mocking idiomático |
| Linter | **flake8** | 7.1 | Verifica PEP 8 e complexidade ciclomática |
| Containerização | **Docker + Compose** | — | Ambiente reproduzível, sem "funciona na minha máquina" |
| CI/CD | **GitLab CI** | — | Pipeline declarativo em YAML, nativo ao GitLab |
| Frontend | **HTML5 + CSS3 + Fetch API** | — | Zero frameworks JS — demonstra domínio de fundamentos web |

---

## Decisões Técnicas e Tradeoffs

Esta seção demonstra consciência das limitações das escolhas feitas — característica esperada de um profissional que pensa além do "funciona na minha máquina".

### SQLite vs PostgreSQL

| | SQLite (escolhido) | PostgreSQL |
|---|---|---|
| **Setup** | Zero dependências | Requer servidor externo |
| **Concorrência** | 1 writer simultâneo | N writers simultâneos |
| **Portabilidade** | Arquivo único | Requer conexão de rede |
| **Adequado para** | Desenvolvimento, portfólio | Produção, múltiplos workers |

> **Consequência direta:** o Dockerfile usa `--workers 1` no gunicorn. Com SQLite, múltiplos workers causariam `OperationalError: database is locked`. Para produção real, bastaria trocar a `DATABASE_URL` por uma string de conexão PostgreSQL.

### ToolStateTracker em memória vs no banco

O tracker de estado é um Singleton em memória, não no banco. **Vantagem:** zero latência de DB a cada health check. **Limitação:** o estado é perdido ao reiniciar o processo. Na primeira execução após restart, não há estado anterior conhecido, então nenhum alerta espúrio é disparado — essa é uma escolha deliberada e segura.

### `except Exception: pass` na rota de health

Falhas ao persistir o histórico ou ao enviar alertas são intencionalmente descartadas. **Justificativa:** o endpoint `/api/health` deve sempre retornar os resultados dos checks, independente de falhas de infraestrutura secundária. Um `db.session.commit()` que falha não deve impedir que o dashboard exiba se o GitLab está online.

---

## Próximos Passos

Itens que demonstrariam maturidade adicional em uma evolução do projeto:

- [ ] **Substituir `except Exception: pass` por `logging.warning()`** — silenciar exceções é aceitável em produção, mas elas devem aparecer nos logs para diagnóstico
- [ ] **Adicionar PostgreSQL ao `docker-compose.yml`** como serviço secundário — permite `--workers 4` no gunicorn
- [ ] **Autenticação na API** — token Bearer simples via `config.json` para proteger os endpoints de auditoria
- [ ] **Webhook para receber eventos** do GitLab (`POST /api/webhooks/gitlab`) — inverte o polling: a Torre recebe notificações em vez de sondar ativamente
- [ ] **Exportação de relatório PDF** da auditoria — útil para processos de conformidade formais
- [ ] **Testes de integração** com banco SQLite em memória — complementam os testes unitários verificando que Repository + ORM funcionam juntos

---

## Autor

Desenvolvido como projeto de portfólio para demonstrar aplicação prática de:
- Arquitetura em camadas com separação de responsabilidades
- Design Patterns GoF (Strategy, Factory, Singleton, Null Object, Repository)
- Princípios SOLID aplicados de forma justificada, não decorativa
- Pipeline CI/CD funcional com GitLab CI
- Containerização com Docker e boas práticas de segurança (usuário não-root)
- Testes determinísticos com injeção de dependência e mocks de rede

---

<p align="center">
  Construído com Python, Flask e os princípios que fazem código durar.
</p>
