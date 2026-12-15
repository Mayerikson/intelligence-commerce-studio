# ADR-007 — política de autorização externa do Studio

14/12/2026. GATE-HARDENING-001, base main ad230e6.

Decisão: centralizar pesquisa, inferência, caches públicos e importação autorizada em studio.policy.AuthorizationPolicy. Aplicar no início dos caminhos de produto e nos adaptadores Brave/OpenRouter. Factories de finalidade só são invocadas depois do gate. Não usar nome de provider/manages_quota ou opt-in de cache como autorização de transporte.

Pesquisa conserva research_external_authorized e comprovação administrativa de quota gratuita Brave. Inferência passa a exigir inference_external_authorized; cache de inferência exige inference_cache_authorized junto de cache_enabled e finalidade pública. Ambos os campos novos são false por padrão, sem migração de configuração/credenciais. O transporte de inferência continua :free, preço máximo zero e fallback pago desabilitado. Cache de busca preserva seu opt-in duplo separado. Importação documental authorized=True não precisa de chave/live.

Preflight completo antes da quota e da abertura do Ledger em operações bloqueadas. Não reembolsar/resetar reservas de resultado incerto depois do despacho; UNKNOWN/fencing e ledger existentes são preservados. Sem schema novo, migração comercial ou compartilhamento de dados Biblr.

Runtime/OpenAICompatible são biblioteca independente, sem importar a política de domínio do Studio. O produto só os instancia pela fachada protegida. Código Python arbitrário do proprietário não é um sandbox de integrações; novas rotas devem adotar a política. OpenPost permanece com aprovação de conteúdo/destino própria, sem nova ativação/publicação nesta PR.

Consequência de compatibilidade: configurações antigas com external_enabled=true não habilitam inferência/cache novos implicitamente. Fixtures offline foram atualizadas para autorização explícita, mantendo os 142 casos/assertions; foram adicionados testes adversariais. Relatório, provas e rollback: docs/validation/GATE-HARDENING-001.md. Revisão independente e LIVE01 permanecem separados.
