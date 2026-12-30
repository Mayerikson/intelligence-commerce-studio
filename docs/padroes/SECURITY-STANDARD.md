# Security Standard

## Controles mínimos
- Segredos apenas em secret manager/variáveis seguras; nunca em Git, prompts, relatórios ou logs.
- Menor privilégio para usuários, agentes e integrações.
- Tokens com scopes mínimos, rotação e revogação documentadas.
- Sanitização/validação de entradas; conteúdo externo é não confiável.
- Proteção contra prompt injection, SSRF, abuso de ferramentas e exfiltração.
- Dependências fixadas, lockfiles, análise de vulnerabilidades e verificação de origem.
- Revisão de slopsquatting/typosquatting: confirmar pacote, namespace, mantenedor e fonte oficial.
- Auditoria de ações externas e mudanças de configuração.
- Retenção mínima, exportação e exclusão conforme política.
- Consentimento, licença e direitos documentados para imagem, voz, vídeo, música e conteúdo de terceiros.

## Dados
Antes da implementação, classificar dados em públicos, internos, confidenciais e pessoais. Definir finalidade, base legal, retenção, acesso, exclusão e compartilhamento. Não coletar dados sensíveis sem necessidade e revisão.

## Ações externas
Publicação, mensagens, pagamentos, compras e mídia paga desabilitados por padrão. Toda ação habilitada exige autorização explícita, escopo limitado e trilha de auditoria.

## Incidentes
Definir responsável, severidade, contenção, revogação de credenciais, preservação de evidências, comunicação e revisão pós-incidente antes de integrações em produção.
