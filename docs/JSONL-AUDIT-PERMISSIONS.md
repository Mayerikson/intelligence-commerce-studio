# Proteção da auditoria JSONL

> **Atualização vigente · Ownership Compatibility 001 (#29).** O verificador nesta revisão exige 41 testes. As contagens e pendências abaixo relativas à #27 são históricas. Consulte o handoff no fim do documento.

Correção incremental sobre a [PR #25](https://github.com/Mayerikson/intelligence-commerce-studio/pull/25), base [610681c](https://github.com/Mayerikson/intelligence-commerce-studio/commit/610681c953977dadf06838f162eca6bc99637494). Escopo exclusivo de JSONLAuditSink. O banco SQLite do laboratório tem trilha própria e não é alterado aqui.

## Diagnóstico

O relato de homologação no Windows 10 com Python 3.15.0 registrou 30 sucessos e uma falha na comparação de st_mode. Os valores decimais 438 e 384 correspondem a 0666 e 0600 em octal. No Windows, os bits de modo refletem em particular o atributo de somente leitura. Eles não medem quem tem acesso. Esse erro não demonstra que terceiros leram o log. O caminho antigo não verificava uma DACL.

## Política por plataforma

- **Windows local com ACLs persistentes (alvo NTFS).** Obtém o SID do usuário do processo e passa a CreateFileW um descritor com proprietário explícito e DACL protegida da herança, com uma única regra de controle total para esse SID. A criação já é restrita antes da primeira escrita. Em cada abertura, exige arquivo regular sem múltiplos vínculos, mesmo proprietário e volume com ACLs persistentes. Aplica a DACL pelo handle exclusivo e relê proprietário, proteção e regra completa antes de transferir o handle ao descritor CRT para append binário. Recusa ponto de reanálise final, caminho UNC e fluxo alternativo. Não depende de nomes de grupos localizados, de pywin32 nem de PowerShell em produção.
- **Linux/macOS POSIX.** Cria com modo 0600 sujeito à umask. Usa O_NOFOLLOW no componente final, verifica arquivo regular, vínculo único e UID efetivo, aplica fchmod e exige leitura de volta de 0600 no mesmo descritor antes de anexar bytes. Requer sistema local com semântica POSIX. O modo não certifica ausência de outras políticas ou ACLs estendidas, especialmente no macOS. Usar diretório privado sem concessões adicionais.
- **Falha fechada.** Se a proteção não puder ser aplicada ou confirmada, a operação falha antes de gravar o evento. Pode restar um arquivo vazio. Não há redução para um esquema permissivo. O gravador trata escritas curtas e interrompe se não houver progresso. Uma falha de disco depois de parte da linha pode deixar um registro incompleto.

## Limitações operacionais

Usar um caminho dedicado, em diretório local controlado pelo operador, sem redirecionamentos em diretórios ancestrais, sem compartilhamento de rede e com um escritor. No Windows o acesso simultâneo pode falhar por compartilhamento. Um arquivo legado próprio terá permissões ampliadas removidas, inclusive regras explícitas de terceiros. Se o proprietário for outro, inclusive grupo administrativo, ou a abertura for negada, interromper e verificar a titularidade fora do aplicativo. A correção não revoga acessos anteriores ou cópias já existentes. Não inserir segredos em nenhum campo. A filtragem por chaves e padrões conhecidos é defesa adicional, sem garantia de detectar qualquer texto sensível.

A fronteira é a identidade local do sistema operacional. Participantes na mesma conta do Windows ou no mesmo UID compartilham essa fronteira. A política não isola esses participantes entre si, não criptografa os dados e não fornece imutabilidade contra o proprietário ou administradores privilegiados.

## Verificação reproduzível

Na raiz da branch de correção, Windows 10 com volume NTFS, Python 3.15.0 e Windows PowerShell 5.1 para conferência independente nos testes:

~~~powershell
python --version
$env:PYTHONPATH = "src"
python -B -W error -m unittest discover -s tests/python -v
~~~

Executar com o mesmo usuário do laboratório. A suíte usa arquivos temporários e dados fictícios. O processo PowerShell local consulta Get-Acl e compara SIDs, quantidade de regras, herança e direitos. Um teste acrescenta uma regra de leitura ampla exclusivamente a um arquivo temporário sintético e exige sua remoção ao reabrir. Outro simula falha de proteção antes da correção de modo ou DACL para examinar a proteção inicial. A indisponibilidade da ferramenta não é tratada como aprovação. Não usar arquivos de auditoria reais.

Em Linux ou macOS, com Python 3.11 ou superior:

~~~sh
PYTHONPATH=src python3 -B -W error -m unittest discover -s tests/python -v
~~~

Cada sistema executa testes comuns de redação de segredos, Unicode, append, reabertura, erros de proteção, escritas curtas e hard links, além de três testes nativos. A suíte do MVP inclui HTTP local em loopback. Não há chamadas a serviços comerciais.

### Evidência de 12/12/2026

Linux x86_64, Python 3.12.14, base com 31 testes aprovados. Após a alteração, 38 de 38 aprovados em cada execução com umask 000, 022 e 077. Windows 10/Python 3.15.0 e macOS aguardam execução nativa da correção. Registrar sistema, versão, volume, SHA, contagem e resultado sem credenciais antes do aceite. Não confundir o resultado POSIX com validação da DACL.

Referências de contrato: [Python os.chmod](https://docs.python.org/3/library/os.html#os.chmod), [CreateFileW](https://learn.microsoft.com/windows/win32/api/fileapi/nf-fileapi-createfilew), [SetSecurityInfo](https://learn.microsoft.com/windows/win32/api/aclapi/nf-aclapi-setsecurityinfo), [GetSecurityInfo](https://learn.microsoft.com/windows/win32/api/aclapi/nf-aclapi-getsecurityinfo).

### Segunda rodada · correção do preparo do teste no Windows

Na revisão 5289872, o proprietário registrou 37 aprovações e um erro no Windows 10 com Python 3.15.0. A falha ocorreu em Set-Acl antes da segunda gravação. O teste alterava uma regra de acesso (DACL), sem pedir Get-Acl -Audit nem editar regras de auditoria (SACL). Set-Acl recebia o objeto de segurança completo. A exceção de SeSecurityPrivilege é consistente com uma tentativa de persistir também informações de auditoria, mas não identifica sozinha a máscara solicitada nem prova que a SACL foi modificada.

O teste agora usa [icacls /grant](https://learn.microsoft.com/windows-server/administration/windows-commands/icacls) para conceder leitura ao SID numérico Everyone (S-1-1-0) somente no arquivo temporário sintético do próprio usuário. A operação modifica a DACL e requer WRITE_DAC, já incluído no controle total do titular. Não solicita acesso à SACL nem elevação. PowerShell apenas lê a ACL. O teste exige:

1. Antes da alteração, DACL protegida com somente o titular.
2. Antes de reabrir, exatamente duas regras e uma concessão explícita de leitura para S-1-1-0.
3. Após reabrir e anexar, restauração da proteção original e leitura dos dois registros em ordem.

O gravador reaplica e verifica a DACL em cada abertura. Não há mudança na implementação de segurança. Falha do utilitário ou ausência da ACE esperada reprova o teste. Usar Windows PowerShell e icacls.exe do sistema, sem elevar o terminal.

A suíte passa a ter 39 testes com a regressão HTTP 400. O adaptador fecha HTTPError mesmo quando a abertura da resposta falha antes da entrada no contexto. Os casos 408 e 503 exigem fechamento imediato e preservam a classificação de resultado incerto. Linux Python 3.12.14 teve 39/39 com umask 000, 022 e 077. A nova execução Windows permanece pendente. Para repetir, usar o comando acima com -X dev e conferir também a ausência de ResourceWarning na saída de erro.

### Reconferência da PR #27 · origem dos arquivos

Antes desta atualização, a branch fix/audit-jsonl-windows-acl e a PR apontavam para 2594e0146ef1733dcf224b33ccc148b892d89bd4. O relato de 38 testes com Set-Acl corresponde ao padrão da revisão 5289872. Sem inspecionar a pasta local, não é possível determinar seu commit ou a causa da divergência. Preserve a pasta antiga. Para comparar, execute nela pelo PowerShell:

```powershell
Select-String -Path .\tests\python\test_automation.py -Pattern 'Set-Acl','icacls.exe','test_http_error_closed_after_reading_safe_code'
# Apenas em checkout Git
git rev-parse HEAD
git status --short
```

Extraia o ZIP do commit que inclui o verificador em outra pasta vazia. Na raiz extraída, em NTFS local, use Windows 10, Python 3.15.0 e uma conta comum:

```powershell
python -I -B -X dev -W always .\tools\verify_pr27.py
$LASTEXITCODE
```

O verificador é específico desta revisão dos fontes Python (2594e01). Compara SHA-256 após normalizar CRLF, usa cache de bytecode vazio e mostra os caminhos importados. Não autentica o próprio ZIP. Mudanças posteriores nos fontes exigem nova conferência do manifesto. Esperado: Set-Acl False, icacls.exe True, exc.close() True, 39 testes OK sem skips, saída 0 e nenhum ResourceWarning. Examine também stderr, pois avisos podem não mudar o código de saída. Guarde a saída completa, omitindo dados pessoais dos caminhos antes de compartilhar.

Evidência local: Linux Python 3.12.14, 39/39 com cada umask 000, 022 e 077. O verificador também passou 39/39 sem avisos. Em cópia isolada com test_automation.py de 5289872 detectou Set-Acl e interrompeu antes dos testes com saída 2. A execução Linux não exercita a DACL nativa. Homologação Windows pendente.

## Handoff · Windows ACL Ownership Compatibility 001

Na [execução anterior](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49035381352), o SHA 461c412 da #27 passou 39/39 em Linux e 38/39 em ambos os Windows. A homologação do proprietário em Windows 10 com Python 3.15.0 foi 39/39 naquele SHA.

A [matriz isolada da #29](https://github.com/Mayerikson/intelligence-commerce-studio/actions/runs/49038098312) executou 7db7815673296ec662286d1a7546c2e3cc22895c. Os dois Windows reportaram `Default Windows owner class: administrators`. Get-Acl confirmou que o arquivo comum criado por Path.write_text pertencia ao grupo Administradores local, diferente do usuário do processo. O teste anterior presumiu que os dois seriam iguais. O gravador corretamente recusou esse arquivo. A classificação usa SIDs e não registra identidades pessoais.

O teste de redação agora reabre um arquivo criado com titular explícito pelo gravador e verificado independentemente. Um segundo teste mantém a criação comum e exige recusa sem escrita nem tentativa de reparar a DACL se o proprietário divergir. Quando coincidem, exige escrita e permissões privadas. Outro teste simula uma identidade diferente mantendo a leitura real do proprietário em ambos os sistemas. Não há troca de dono, elevação ou alteração da política de produção. Não pré-crie o log com ferramentas genéricas. Em caso de divergência, preserve o arquivo para análise e use um caminho novo em diretório privado.

| Ambiente | Python | Resultado |
|---|---|---|
| Windows hosted | 3.11.9 e 3.15.2 | 41/41 em cada |
| Ubuntu hosted | 3.11.18 e 3.15.2 | 41/41 em cada |
| Linux local | 3.12.14 | 41/41 com umask 000, 022 e 077 |

Para repetir em terminal comum, na raiz desta revisão, execute `python -I -B -X dev -W always tools/verify_pr27.py`. Exija saída 0, 41 testes e nenhum ResourceWarning. A verificação usa o manifesto desta revisão. O workflow isolado executa o HEAD da #29, restrito ao par de branches de correção. Não substitui a CI geral nem testa a integração à main. O bloqueio de rede no Python não constitui isolamento do sistema operacional.

Antes de integrar, revisar individualmente #29 → #27 → #25 e revalidar o candidato resultante com a CI geral. A #28 continua apontando para a revisão histórica. Nenhuma aprovação de publicação ou de uso de contas reais decorre destes testes.
