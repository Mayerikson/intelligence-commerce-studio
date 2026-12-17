# ICS Voice Lab — plano de homologação vigente

**Estado:** nenhuma voz ou provedora TTS aprovada para produção. Kokoro Dora foi rejeitada para a identidade comercial atual. Piper Helena permanece candidata técnica, mas ainda não atende à prosódia desejada.
**Próxima ação:** experimento local, sem custo, com Piper Helena e roteiro mais conversacional. Kaggle não é a etapa ativa.
**Orçamento incremental:** R$ 0. Sem API paga, endpoint, VM GPU, serviço hospedado ou fallback pago.

## 1. Estado das candidatas

| Candidata | Resultado observado | Estado |
|---|---|---|
| Kokoro-82M / `pf_dora` | Geração pt-BR funcional após correção local não versionada em pacote instalado; o operador rejeitou o sotaque regional para a marca. | NÃO APROVADA |
| Piper / `pt_BR-helena-medium` | Pronúncia pontual 4/5; narração comercial contínua soou como locução jornalística, sem energia convidativa de apresentadora/vendedora. | CANDIDATA TÉCNICA; NÃO APROVADA |
| Piper Cadu/Faber | Pesquisa anterior de licença/model card; sem avaliação humana de áudio comercial concluída. | FORA DA RODADA ATUAL |
| Gemini TTS (possível reuso do Biblr) | Oportunidade de reuso identificada, mas adaptador atual, vozes, preço, elegibilidade e termos ainda precisam ser verificados. | PESQUISA; SEM CHAMADA DE API |
| VoxCPM2 / Qwen3-TTS | Roadmap adiado; VoxCPM2 teve OOM em GPU T4 de 14,56 GB. | ADIADOS |

## 2. Próximo experimento — Piper Helena local

1. Usar os arquivos já existentes em `models/helena` somente se estiverem presentes. Não baixar automaticamente.
2. Registrar versão do Piper, SHA-256 do modelo ONNX e do JSON de configuração. Se os hashes ou a origem/licença exata não puderem ser confirmados, interromper antes da geração.
3. Reutilizar o mesmo texto comercial aprovado, sem acrescentar benefícios, fatos, experiência pessoal ou resultados que não estejam sustentados.
4. Criar uma variante de leitura mais conversacional: frases curtas, pausas naturais e pontuação expressiva. A adaptação não pode alterar as alegações do texto.
5. Comparar poucas configurações de velocidade moderada, mantendo a mesma versão do modelo e o mesmo texto.
6. Registrar tempo de geração, duração do WAV, sample rate, canais, integridade RIFF/PCM e SHA-256 do áudio.
7. Ouvir os resultados e pontuar de 1 a 5: pronúncia, naturalidade, prosódia comercial, sotaque, clareza, simpatia, autoridade, energia de apresentação e vontade de continuar ouvindo.

### Critério de decisão

- A nota 4/5 de pronúncia isolada não é aprovação de voz.
- A voz só pode ser aprovada se a prosódia comercial também for adequada e houver aprovação humana explícita.
- Se Helena continuar com prosódia de locução jornalística, encerrar o ajuste e avançar para pesquisa do adaptador Gemini TTS existente no Biblr.
- Não realizar chamadas Gemini até verificar modelo, catálogo oficial de vozes, preço, termos, elegibilidade da conta e consentimento para enviar o texto. Não presumir gratuidade.

## 3. Requisitos para qualquer futura integração

- Separar o provider adapter do Content Engine; não acoplar um motor experimental ao fluxo principal.
- A síntese só pode consumir pacote aprovado, com hash de conteúdo e destino atuais.
- O texto enviado ao TTS deve ser exatamente o texto aprovado; o motor não pode reescrever alegações.
- Registrar engine/provider, versão, modelo/voz, hashes, parâmetros, timestamps, duração, formato, tamanho e SHA-256 do WAV.
- Validar cabeçalho WAV, PCM, sample rate, canais, frames não nulos, duração e limite de tamanho.
- Alteração do pacote, oferta, produto, destino ou revogação da aprovação invalida a narração.
- A aprovação humana do áudio é separada da aprovação editorial do pacote.
- Modelo e áudio ficam fora do Git; nenhuma instalação ou download ocorre durante rerun do Streamlit.

## 4. Guardrails

- Sem API paga, aluguel de GPU, trial com cobrança, endpoint, serviço always-on ou fallback pago.
- Sem envio de conteúdo privado/de campanha não publicado a terceiros.
- Sem voice cloning ou imitação de pessoa real.
- Sem commit de modelo, WAV, credencial ou patch manual em `site-packages`.
- Sem renderização de vídeo, sincronização de legendas presumida, OpenPost, upload ou publicação automática.
- Um teste de voz bem-sucedido não demonstra qualidade comercial nem autoriza distribuição.

## 5. Histórico mantido

- Kokoro Dora: geração local válida após workaround experimental; voz não aprovada pelo sotaque percebido.
- Piper Helena: pronúncia pontual 4/5; teste comercial contínuo não aprovado por prosódia inadequada.
- Piper Cadu/Faber, VoxCPM2 e Qwen3-TTS: avaliações anteriores/roadmap; não são a próxima etapa.
- Kaggle: benchmark temporário, não hospedagem de produção. Está fora da rodada ativa até que haja nova decisão fundamentada.
- Gemini TTS: hipótese de reuso a verificar; nenhum uso, custo ou acesso foi confirmado.

Este guia substitui as instruções anteriores que diziam para iniciar imediatamente o benchmark Kokoro no Kaggle. A decisão vigente é o teste local controlado de Helena e, se necessário, pesquisa documental do Gemini TTS.