# Política de segurança

## Dados enviados ao provedor de IA

Quando `LLM_MODEL` estiver configurado, o nome do serviço, destino monitorado, erro, evidências e metadados do incidente podem ser enviados ao provedor definido em `LLM_BASE_URL`. Não inclua tokens, cabeçalhos de autenticação, dados pessoais ou conteúdo confidencial nesses campos.

Sem `LLM_MODEL`, nenhuma chamada para um provedor de IA é feita.

## Credenciais

- Nunca versione `.env`.
- Troque os valores de desenvolvimento antes de qualquer deploy.
- Use HTTPS e um gerenciador de secrets em produção.
- Exporte workflows do n8n sem credenciais.
- Restrinja o acesso ao editor do n8n e ao Incident Engine.

## Limites de confiança

A severidade é calculada antes da chamada ao modelo. Resumos, causas prováveis e recomendações geradas pela IA são sugestões e podem estar incorretos. Qualquer ação externa deve exigir aprovação humana.

## Relatar vulnerabilidades

Não abra uma issue pública com tokens, payloads confidenciais ou detalhes exploráveis. Entre em contato pelo e-mail profissional publicado no perfil [jctech9](https://github.com/jctech9).
