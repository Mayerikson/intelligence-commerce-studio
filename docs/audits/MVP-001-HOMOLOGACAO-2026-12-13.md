# Homologação parcial do MVP 001 em 2026-12-13

Issue de referência #13. Status IN REVIEW. MVP não homologado.

## Estado remoto conferido via GitHub API e Git

- main 40f149e0e71c4e31e3a121b1d8a1e91f8721109f.
- #25 aberta, feat/affiliate-engine-offline-001 610681c953977dadf06838f162eca6bc99637494 → main.
- #27 aberta, fix/audit-jsonl-windows-acl cdd5441b5fef6a7ea23603db6cc61dc92ced7af2 → #25.
- #29 integrada à #27 em 12/12, head histórico 5943aedc1d0e80227741ce4f7a6d330cc3195bdf.
- #28 aberta e independente, ci/foundation-001 89f9bf1819778087b18cfd8113dd69696e776f84 → main. Referência histórica da #27 exige revisão antes de integração.
- #30 aberta, documentação 7247f267c4d4d87133ed93ce61a9013f00d0ea6f → main.
- #19, #20 e #26 integradas. #21–#24 abertas, propostas documentais sem integração automática.
- Issues #6–#10, #12 e #13 abertas. #11 é PR documental integrada.

Dependência de revisão #29 (já integrada) → #27 → #25 → main. #28 e #30 são independentes. Não houve merge nesta execução. A branch desta auditoria parte da #27 atual, sem combinar branches.

## Evidência desta execução

Linux, Python 3.12.14, checkout da #27 cdd5441. `python -I -B -X dev -W always tools/verify_pr27.py` completou 41 testes, sem skips ou avisos observados, saída do verificador OK. Teste complementar em diretório temporário obteve HTML HTTP 200, consultas HTTP autenticadas owner/p1/p2, ausência dos links de outros titulares nas visões p1/p2, cópia do banco fechado, igualdade do snapshot restaurado e PRAGMA integrity_check = ok.

| Item obrigatório | Resultado e evidência no laboratório sintético |
|---|---|
| 1 Instalação | PASS local, pacote instalado em .venv, fontes carregadas pelo verificador |
| 2 Inicialização do painel | PASS HTTP e HTML; revisão visual no navegador não executada |
| 3 Três papéis | PASS consultas HTTP owner/p1/p2; identidades locais temporárias |
| 4 Isolamento | PASS testes de permissões e verificação HTTP de links; não certifica autenticação de produção |
| 5 Permissões e revogação | PASS test_permissions_and_private_links e test_revocation_invalidates_even_after_regrant |
| 6 Produtos | PASS test_offer_import_atomic_and_synthetic |
| 7 Links individuais | PASS test_permissions_and_private_links e teste HTTP complementar |
| 8 Campanhas | PASS criação e execução na suíte OfflineLabTests |
| 9 Aprovação de conteúdo | PASS test_version_and_approval_gates |
| 10 Aprovação do calendário | PASS test_version_and_approval_gates e test_account_slot_collision |
| 11 Pausa e retomada | PASS test_pause_failure_audit_and_retry |
| 12 Falha parcial | PASS test_pause_failure_audit_and_retry |
| 13 Reinicialização | PASS test_no_network_restart_duplicate_and_import |
| 14 Recuperação sem duplicidade | PASS mesmo teste, nove entregas após repetição |
| 15 Persistência SQLite | PASS suíte e backup/restauração a frio com integridade |
| 16 Auditoria | PASS testes JSONL POSIX e trilha do laboratório; imutabilidade contra administrador não oferecida |
| 17 Importação idempotente | PASS test_no_network_restart_duplicate_and_import, incluindo rejeição de conflito |
| 18 Proteção Windows | BLOCKED para homologação nativa do proprietário nesta sessão Linux |

A matriz histórica da #29 foi reconferida pela API. Run 49038207375 passou quatro jobs Windows/Ubuntu em Python 3.11/3.15 no SHA 5943aed. Não constitui nova execução Windows do SHA cdd5441 nem aceite do proprietário. A run 49035381352 da #28 continua failure.

## Pendências e próximo gate

Revisão visual dos fluxos no navegador não executada nesta sessão. O laboratório mantém dados simulados, transporte em memória e autenticação local. Não foi promovido a produção. Nenhuma validação comercial, elegibilidade, comissão ou receita foi inferida.

Próxima ação única é executar a homologação nativa no Windows no SHA cdd5441 da #27. Em CMD, na raiz do checkout, executar `python -I -B -X dev -W always tools\verify_pr27.py` e depois `echo %ERRORLEVEL%`. Esperar 41 testes, saída 0 e ausência de ResourceWarning. Exige NTFS, conta comum, PowerShell e icacls do sistema. Registrar evidência sem dados pessoais. O aceite formal do proprietário continua obrigatório. Após qualquer integração autorizada, revalidar o candidato resultante e atualizar a referência da CI.

Nenhuma publicação comercial, conta real, serviço pago ou outro repositório foi utilizado. MVP 002–005 continuam bloqueados pelos gates aprovados.
