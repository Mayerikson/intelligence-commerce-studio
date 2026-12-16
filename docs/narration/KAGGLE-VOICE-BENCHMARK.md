# ICS Voice Benchmark — operator guide

**Estado:** Kokoro é o motor ativo desta rodada. Piper Helena permanece como candidata complementar. VoxCPM2 e Qwen3 foram adiados para o roadmap.
**Orçamento incremental:** R$ 0. Sem API paga, endpoint, VM GPU ou serviço hospedado contratado.

## Ordem de homologação

1. **Kokoro-82M / pt-BR pf_dora:** executar primeiro no Kaggle e comparar três velocidades (0.95, 1.00 e 1.05). É uma voz fixa; as variações não são personas diferentes.
2. **Piper pt_BR-helena-medium:** avaliar separadamente como alternativa feminina local/CPU. O usuário já baixou os arquivos do modelo no diretório local `models/helena`; esta rodada não exige novo download se os arquivos ainda estiverem presentes. Gerar o mesmo texto e avaliar naturalidade, sotaque, autoridade, simpatia e expressividade.
3. **VoxCPM2:** adiado. A Tesla T4 de 14,56 GB apresentou OOM durante inferência; não insistir nesta etapa.
4. **Qwen3-TTS VoiceDesign:** adiado até existir capacidade e orçamento de cota adequados.

## Kokoro — execução no Kaggle

1. Abrir o notebook [ICS-Voice-Benchmark.ipynb](../../notebooks/kaggle/ICS-Voice-Benchmark.ipynb).
2. Settings: Accelerator = GPU; Internet = ON.
3. Confirmar `ENGINE = "kokoro"`.
4. Executar todas as células em sessão limpa.
5. Aguardar instalação de `kokoro`, `soundfile` e `espeak-ng`.
6. Ouvir os três WAVs gerados: `pf_dora_speed_095`, `pf_dora_speed_100`, `pf_dora_speed_105`.
7. Baixar WAVs e CSV de `/kaggle/working/ics_voice_benchmark` antes de encerrar a sessão.

## Piper Helena — teste complementar

A Helena não é executada pelo notebook Kaggle nesta etapa. O teste local deve usar o mesmo texto comercial e os arquivos `pt_BR-helena-medium.onnx` e `pt_BR-helena-medium.onnx.json` já baixados. Comparar o áudio com Kokoro, sem presumir que Helena seja automaticamente melhor ou pior. Registrar versão do Piper, tempo de geração, sample rate e licença dos componentes antes de qualquer empacotamento/distribuição.

## Critérios humanos (notas 1–5)

Pontuar sotaque brasileiro, naturalidade, clareza, confiança/autoridade, simpatia, expressividade e vontade de continuar ouvindo. A decisão comercial deve considerar áudio real, não apenas RTF ou consumo de memória.

## Guardrails

- Sem APIs pagas, aluguel de GPU, trial com cobrança ou fallback pago.
- Kaggle é ambiente temporário de benchmark, não serviço always-on.
- Não enviar dados de clientes ou conteúdo de campanha ainda não publicado.
- Não commitar modelos nem WAVs ao repositório.
- A homologação de voz não autoriza publicação automática nem integração em produção.

## Resultados e decisão

A voz oficial só será escolhida depois de ouvir Kokoro e Piper Helena com o mesmo texto. VoxCPM2 e Qwen3 permanecem como opções futuras, sem bloquear o piloto de narração.
