# Arquitetura e limites de confiança

## Objetivo

O projeto demonstra como combinar automação visual e IA sem entregar ao modelo decisões que precisam ser previsíveis. O n8n coordena entradas e integrações; o Incident Engine concentra validação, regras e comunicação opcional com o provedor de IA.

## Componentes

### n8n

- expõe o webhook do fluxo;
- encaminha o incidente ao serviço interno;
- mantém o histórico de execuções;
- será responsável pelas futuras integrações com Telegram e GitHub.

### Incident Engine

- valida o payload com Pydantic;
- rejeita campos desconhecidos;
- calcula severidade localmente;
- limita os textos enviados ao modelo;
- valida o JSON devolvido pelo modelo;
- retorna um fallback se houver timeout, erro HTTP ou saída inválida.

### PostgreSQL

No MVP, armazena os dados internos do n8n. Uma evolução planejada usará tabelas próprias para correlacionar eventos de falha e recuperação sem depender apenas do histórico de execuções.

## Fluxo de confiança

```mermaid
flowchart TD
    Input["Payload externo não confiável"] --> Schema["Schema estrito"]
    Schema --> Rules["Severidade determinística"]
    Rules --> Prompt["Prompt com dados limitados"]
    Prompt --> Model["Modelo não confiável"]
    Model --> OutputSchema["Validação da saída"]
    OutputSchema --> Suggestion["Sugestão sem efeito colateral"]
    OutputSchema -->|inválida| Fallback["Fallback determinístico"]
```

O modelo nunca pode:

- alterar a severidade calculada;
- executar comandos;
- acessar diretamente a rede interna;
- enviar mensagens;
- criar ou modificar issues;
- receber credenciais do n8n.

## Evolução para aprovação humana

A próxima versão separará o processamento em dois workflows:

1. **Analyze Incident:** recebe, analisa e grava uma proposta de ação.
2. **Approve Action:** envia a proposta ao Telegram e aguarda aprovação antes de chamar o GitHub.

O identificador persistido do incidente será usado para localizar a proposta. Nenhuma credencial ou conteúdo completo será colocado em `callback_data`.

## Falhas previstas

| Falha | Comportamento |
| --- | --- |
| Provedor de IA indisponível | Retorna fallback determinístico |
| Resposta da IA fora do schema | Descarta a resposta e usa fallback |
| Token incorreto | HTTP 401 |
| Payload fora do contrato | HTTP 422 |
| Incident Engine indisponível | A execução do n8n falha e permanece auditável |
| PostgreSQL indisponível | n8n não inicia até o healthcheck recuperar |
