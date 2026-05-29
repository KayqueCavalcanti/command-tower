# ─────────────────────────────────────────────────────────────────────
# Torre de Comando — Dockerfile
#
# Usa python:3.11-slim para manter a imagem abaixo de ~200 MB.
# Executa como usuário não-root (boas práticas de segurança em containers).
# ─────────────────────────────────────────────────────────────────────

FROM python:3.11-slim

# Instala dependências de sistema operacional necessárias para alguns wheels Python.
# Limpeza na mesma camada para não aumentar o tamanho da imagem.
RUN apt-get update && apt-get install -y --no-install-recommends \
        curl \
    && rm -rf /var/lib/apt/lists/*

# Usuário não-root — princípio do menor privilégio.
RUN groupadd --gid 1001 appuser \
    && useradd --uid 1001 --gid appuser --no-create-home appuser

WORKDIR /app

# Copia requirements primeiro para que o cache do Docker reutilize esta camada
# em alterações apenas de código.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código-fonte da aplicação.
COPY . .

# Diretório de dados do SQLite — montado como volume em produção.
RUN mkdir -p /app/data && chown -R appuser:appuser /app

USER appuser

EXPOSE 5000

# Health check informa aos orquestradores (Compose, Kubernetes) que o app está pronto.
HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
    CMD curl -f http://localhost:5000/ || exit 1

# 1 worker: SQLite não suporta múltiplos escritores simultâneos.
# Para escalar horizontalmente, substitua SQLite por PostgreSQL e aumente workers.
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "1", \
     "--timeout", "120", \
     "--access-logfile", "-", \
     "run:app"]
