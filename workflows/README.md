# Workflows

## `incident-copilot.json`

Fluxo inicial do projeto:

1. recebe `POST /webhook/incident-copilot`;
2. encaminha o corpo ao Incident Engine usando a rede interna do Compose;
3. autentica a chamada com `X-Incident-Token`;
4. devolve a análise estruturada ao cliente.

O arquivo não contém credenciais e é importado desativado. Depois de importar, revise cada nó e somente então publique/ative o workflow.

Para reimportar durante o desenvolvimento:

```powershell
docker compose exec -T n8n n8n import:workflow --input=/workflows/incident-copilot.json
```
