# n8n AI Incident Copilot

Copiloto de incidentes que recebe eventos de monitoramento, aplica regras determinísticas de severidade e usa IA apenas para explicar evidências e sugerir próximos passos. O fluxo foi pensado para integrar projetos como o [NetPulse Monitor](https://github.com/jctech9/netpulse-monitor) sem permitir que um modelo de linguagem decida sozinho sobre ações operacionais.

## Estado do projeto

O MVP inclui:

- webhook importável no n8n;
- serviço Python/FastAPI para normalizar e analisar incidentes;
- severidade calculada por regras, sem depender da IA;
- integração opcional com qualquer API de chat compatível com o formato OpenAI;
- fallback determinístico quando a API de IA estiver indisponível;
- PostgreSQL para persistência do n8n;
- exemplos, schemas JSON, testes e CI;
- ambiente local reproduzível com Docker Compose.

> O fluxo inicial somente analisa e devolve dados. A etapa de aprovação humana via Telegram e a criação de issues no GitHub estão documentadas no roadmap para serem adicionadas sem misturar análise com efeitos colaterais.

## Arquitetura

```mermaid
flowchart LR
    Monitor["NetPulse ou outro monitor"] -->|POST /webhook/incident-copilot| N8N["n8n"]
    N8N --> API["Incident Engine · FastAPI"]
    API --> Rules["Regras determinísticas"]
    API -->|opcional| LLM["Provedor de IA"]
    Rules --> Result["Análise estruturada"]
    LLM --> Result
    Result --> N8N
    N8N --> Caller["Resposta ao monitor"]
    N8N --- DB[(PostgreSQL)]
```

Mais detalhes estão em [docs/architecture.md](docs/architecture.md).

## Decisões de segurança

- A IA não define a severidade do incidente.
- O serviço continua operando quando o provedor de IA falha.
- O payload usa schema estrito e rejeita campos desconhecidos.
- Textos não confiáveis são limitados e tratados como dados, não como instruções.
- O endpoint pode exigir `X-Incident-Token`.
- Nenhuma credencial é armazenada nos workflows exportados.
- O workflow é importado desativado para impedir exposição acidental do webhook.

Consulte também [SECURITY.md](SECURITY.md).

## Início rápido

Requisitos:

- Docker com Docker Compose;
- Python 3.11+ apenas para executar scripts e testes fora dos containers.

Crie o arquivo de ambiente:

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Use valores aleatórios diferentes para `N8N_ENCRYPTION_KEY` e `INCIDENT_WEBHOOK_TOKEN`. Depois, inicie os serviços:

```powershell
docker compose up --build -d
docker compose ps
```

Interfaces locais:

- n8n: <http://localhost:5678>
- Incident Engine: <http://localhost:8000/docs>

Importe o workflow:

```powershell
docker compose exec -T n8n n8n import:workflow --input=/workflows/incident-copilot.json
```

Abra o n8n, revise o workflow **Incident Copilot - Analyze Incident** e ative-o. Para enviar o exemplo:

```powershell
python scripts/send_sample.py --file samples/incident-http-down.json
```

Também é possível testar diretamente o motor, sem ativar o n8n:

```powershell
python scripts/send_sample.py `
  --url http://localhost:8000/analyze `
  --file samples/incident-http-down.json
```

## Configurar a IA

O projeto funciona sem IA usando o fallback determinístico. Para habilitar um provedor compatível, preencha no `.env`:

```dotenv
LLM_BASE_URL=https://seu-provedor.example/v1
LLM_API_KEY=sua-chave
LLM_MODEL=seu-modelo
```

Reinicie apenas o serviço responsável pela análise:

```powershell
docker compose up -d --build incident-engine
```

O modelo recebe somente os dados do incidente normalizado, a severidade já calculada e as evidências coletadas. A resposta precisa ser JSON e é validada novamente antes de ser aceita.

## Contrato do incidente

Exemplo mínimo:

```json
{
  "incident_id": "netpulse-api-20260719-001",
  "service": "API pública",
  "status": "down",
  "monitor_type": "http",
  "target": "https://api.example.com/health",
  "occurred_at": "2026-07-19T14:30:00-03:00",
  "consecutive_failures": 3,
  "response_code": 503,
  "latency_ms": 1820,
  "error": "Service Unavailable",
  "tags": ["production"]
}
```

O contrato completo está em [schemas/incident.schema.json](schemas/incident.schema.json). A resposta segue [schemas/analysis.schema.json](schemas/analysis.schema.json).

## Desenvolvimento

Crie um ambiente virtual e instale as dependências:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
```

Execute todas as verificações:

```powershell
ruff check .
ruff format --check .
pytest
python scripts/validate_assets.py
docker compose config --quiet
```

## Estrutura

```text
.github/workflows/       CI
app/                     API e regras de análise
docs/                    arquitetura e decisões
samples/                 incidentes e respostas de exemplo
schemas/                 contratos JSON
scripts/                 validação e envio de exemplos
tests/                   testes automatizados
workflows/               exports sanitizados do n8n
docker-compose.yml       ambiente local
Dockerfile               imagem do Incident Engine
```

## Roadmap

- [x] Receber e validar incidentes.
- [x] Calcular severidade por regras determinísticas.
- [x] Gerar explicação opcional com IA e fallback local.
- [x] Importar o fluxo no n8n.
- [ ] Correlacionar falha e recuperação no PostgreSQL.
- [ ] Solicitar aprovação humana pelo Telegram.
- [ ] Criar ou atualizar uma issue no GitHub após aprovação.
- [ ] Adicionar dataset de avaliação e regressão de prompts.
- [ ] Integrar diretamente com os eventos do NetPulse Monitor.

## Licença

[MIT](LICENSE) — criado por [Jones Cabral](https://github.com/jctech9).
