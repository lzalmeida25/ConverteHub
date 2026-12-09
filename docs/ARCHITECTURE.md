# Arquitetura do ConverteHub

O ConverteHub é uma aplicação de uso local. A entrega integrada pelo [PR #1](https://github.com/lzalmeida25/ConverteHub/pull/1) converte vídeos MP4 em MP3 na própria máquina. O Uvicorn serve a aplicação FastAPI, e o Swagger em `/docs` oferece o formulário de upload e o download. As instruções de instalação e uso estão no [README](../README.md).

## Componentes

| Caminho | Responsabilidade |
| --- | --- |
| [app/main.py](../app/main.py) | Define a aplicação ASGI, o middleware de tamanho, a rota, o diretório temporário por requisição e a resposta de download. |
| [app/audio.py](../app/audio.py) | Aciona ffprobe e FFmpeg como processos locais, interpreta os metadados, extrai o WAV e codifica o MP3. Também sinaliza erros de mídia e de ferramenta com `HTTPException`. |
| [app/__init__.py](../app/__init__.py) | Marca `app` como pacote Python. O arquivo não executa inicialização da aplicação. |
| [pyproject.toml](../pyproject.toml) | Declara Python `>=3.10`, FastAPI, Uvicorn e python-multipart. O extra `test` declara pytest e HTTPX. FFmpeg com `libmp3lame` e ffprobe são executáveis externos que precisam estar acessíveis no `PATH`. |
| [tests/test_mp3.py](../tests/test_mp3.py) | Exercita a aplicação ASGI com `TestClient` e usa FFmpeg e ffprobe reais para gerar amostras e verificar o resultado. |

## Contrato HTTP

O cliente envia `POST /api/conversoes/mp3` com `multipart/form-data` e o arquivo no campo `video`. O arquivo pode ter até **50 MiB**, e o corpo do POST tem uma margem de **64 KiB** sobre esse valor para o multipart. A duração do vídeo deve ser positiva, finita e de até **180 s**. O sucesso retorna `200` com o anexo `audio.mp3` e `Content-Type: audio/mpeg` na mesma requisição. O OpenAPI declara o tipo de retorno como binário.

O middleware limita o corpo de requisições HTTP do tipo POST. Com `Content-Length` numérico acima do limite do corpo, ele responde antes de ler o upload. Durante a leitura, soma os bytes recebidos e, ao ultrapassar o limite, sinaliza o erro multipart e ajusta o status da resposta para `413`. Depois de interpretar o formulário, a rota confere `UploadFile.size` para aplicar o limite do arquivo independentemente da margem do corpo.

| Status | Caminho tratado |
| --- | --- |
| `400` | O campo `video` está ausente ou o arquivo tem tamanho zero. |
| `413` | O tamanho declarado ou acumulado do corpo excede 50 MiB + 64 KiB, ou o tamanho do arquivo recebido excede 50 MiB. |
| `422` | A inspeção ou a extração falha com código de saída diferente de zero, ou a validação rejeita a marca do contêiner, a ausência de faixa de vídeo utilizável, a duração inválida ou acima do limite, ou a ausência de faixa de áudio. |
| `500` | Uma chamada externa excede o timeout ou levanta `OSError`, ou o FFmpeg falha com código de saída diferente de zero na codificação do MP3. |

A verificação de áudio procura a existência da faixa. Uma faixa silenciosa pode gerar um MP3 silencioso.

## Fluxo e ciclo de vida dos arquivos

```mermaid
flowchart TD
    Upload["Upload multipart"] --> Limites["Validar tamanho"]
    Limites --> Inspecao["Copiar e inspecionar o MP4"]
    Inspecao --> Extracao["Extrair a primeira faixa para WAV"]
    Extracao --> Codificacao["Codificar MP3"]
    Codificacao --> Envio["Enviar o MP3"]
    Envio --> Limpeza["Limpar diretório temporário"]
    Limites -->|Excesso| Rejeicao["Responder 413"]
    Inspecao -->|Mídia rejeitada| Erro["Responder erro e limpar temporários"]
```

1. A dependência `pasta_temporaria` cria um `TemporaryDirectory` com prefixo `convertehub-` e escopo de requisição. A rota copia o `UploadFile` para `entrada.mp4`. O servidor define esse nome e os de `audio.wav` e `audio.mp3` dentro do diretório isolado da requisição.
2. O ffprobe abre a entrada com o demuxer `mov` e retorna JSON com duração, marca principal e informações das faixas. O código rejeita marca vazia ou `qt`, exige uma faixa de vídeo que não seja apenas capa, verifica a duração e exige uma faixa de áudio.
3. O FFmpeg seleciona a primeira faixa de áudio com `-map 0:a:0` e grava `audio.wav` como **PCM de 16 bits com sinal, little-endian** (`pcm_s16le`), **44,1 kHz** e **dois canais**. A extração usa `aresample=async=1:first_pts=0` e limita a saída a 180 s.
4. Uma segunda chamada do FFmpeg lê o WAV e grava `audio.mp3` com **libmp3lame a 160 kb/s**. A rota entrega o arquivo com `FileResponse`. O escopo da dependência mantém o MP3 disponível durante o envio e encerra o contexto do diretório quando a requisição termina ou o envio levanta uma exceção. A suíte cobre uma exceção simulada durante o envio.
5. O ffprobe e as duas chamadas do FFmpeg usam listas de argumentos em `subprocess.run`, sem shell, com timeout de **90 s por chamada**. Na inspeção e na extração, `-protocol_whitelist file` restringe o protocolo de entrada a `file`. A codificação usa o WAV intermediário gerado pelo servidor e tem uma invocação própria.

Os nomes fixos dentro de um diretório por requisição, os limites de tamanho e duração e os timeouts delimitam o processamento local. As validações realizadas cobrem o servidor local e deixam em aberto as condições de exposição pública e de uso simultâneo.

## Decisões e justificativas

- **Backend.** O relatório técnico do executor registra que a proposta inicial partiu de Java, Spring Boot e Maven por familiaridade. Luiz aprovou a troca para Python e FastAPI para explorar outro ecossistema. O README da entrega registra a conveniência do `UploadFile` e da documentação interativa para testar o multipart. O uso de Uvicorn como servidor ASGI é verificável nas dependências e instruções de execução.
- **Recorte da entrega.** Luiz aprovou MP3 primeiro e SRT depois, conforme o relatório do executor e o planejamento de consolidação. O Swagger foi a interface inicial da entrega MP3, como registrado no README integrado, no PR e nas evidências de A e D.
- **Processamento local e divisão de responsabilidades.** O código usa ffprobe para inspecionar e FFmpeg para extrair e codificar na máquina. `app/main.py` concentra o contrato HTTP e a vida útil dos arquivos, e `app/audio.py` concentra as operações de mídia. O parecer C.4 avaliou essa separação como adequada ao tamanho da entrega.
- **WAV intermediário.** O código já separa a extração em WAV da codificação MP3. O plano histórico registrou o reaproveitamento dessa extração para entregar áudio ao Whisper. A decisão de ordenar as entregas está aprovada. Os detalhes da futura transcrição ainda precisam de validação.

## Testes e evidências anteriores

A suíte gera vídeos sintéticos com FFmpeg e configura uma raiz temporária separada. Cada um dos cinco casos confere se essa raiz de processamento ficou vazia ao final.

| Caso | O que a suíte verifica |
| --- | --- |
| Download | `/docs` responde `200`, o OpenAPI anuncia `audio/mpeg` e a rota entrega `audio.mp3`. O ffprobe identifica o codec MP3, e o FFmpeg decodifica amostras de áudio não silenciosas. |
| Vídeo sem faixa de áudio | A rota devolve `422` com mensagem sobre a faixa ausente. |
| Entrada vazia | A rota devolve `400`. |
| Conteúdo inválido | A rota devolve `422`. |
| Interrupção simulada | O teste lança `ConnectionResetError` no envio do corpo ASGI e confere que o MP3 ainda existe nesse momento e que o diretório é removido após a exceção. |

As evidências abaixo são execuções anteriores. Ambas usaram **Python 3.14.7** e registraram um aviso de depreciação ligado ao uso de HTTPX pelo `TestClient` do Starlette.

| Atividade | Ambiente observado | Evidências |
| --- | --- | --- |
| **A — validação funcional** | Python 3.14.7, uv 0.12.15, FastAPI 0.165.0, Uvicorn 0.55.0, pytest 9.2.0, FFmpeg e ffprobe 9.0.2. | Cinco testes em 0,81 s. Conversão HTTP `200`, vídeo sem áudio com `422`, codec e decodificação confirmados. Em verificação manual separada, Luiz confirmou upload, download, reprodução e duração aproximada de 16 s no vídeo e no MP3. O PR #1 registra a evidência. |
| **D — instalação e validação isoladas** | `git archive` de `d32ce26`, Python 3.14.7, uv 0.12.15, FastAPI 0.166.0, Starlette 1.10.0, Uvicorn 0.56.0, pytest 9.2.0, HTTPX 0.29.0, python-multipart 0.0.34, FFmpeg e ffprobe 9.0.2. | Em uma `.venv` nova, `--no-cache --link-mode copy` instalou 25 pacotes e `uv pip check` não encontrou incompatibilidades. Cinco testes em 1,71 s. `/docs` e `/openapi.json` responderam `200`. A conversão HTTP de uma amostra sintética de 2 s gerou um MP3 de 41.317 bytes com codec, duração e decodificação confirmados. O relatório de D registra a evidência. |

## Limitações e dívida técnica

- **Formato de entrada.** O demuxer `mov` abrange a família MOV/MP4. A combinação de marca principal, faixas e duração é uma heurística, com possibilidade de aceitar contêineres próximos do MP4. Campos ausentes ou valores inesperados na saída do ffprobe podem levar a um erro genérico de servidor, pois a interpretação do JSON e a conversão da duração ficam fora do tratamento de falhas do subprocesso. São possibilidades identificadas por inspeção.
- **Fronteiras e middleware.** A suíte atual carece de cenários dedicados para os limites de 50 MiB e 180 s e para os caminhos do middleware, como a rejeição pelo cabeçalho ou pela soma de partes do corpo. A desconexão exercitada é simulada na camada ASGI. O encerramento forçado do processo pode deixar temporários no disco, cuja recuperação segue em aberto.
- **Compatibilidade e operação.** A instalação limpa foi confirmada em D no ambiente da tabela. Python 3.10 é o mínimo declarado e ainda carece de validação dedicada. Concorrência e consumo de recursos também carecem de validação dedicada. O aviso de depreciação do `TestClient` permanece registrado.
- **Integração contínua.** A base integrada carece de pipeline de CI. A revisão do PR #1 registrou a ausência de checks e de execuções de workflows associados ao commit da entrega. A configuração de CI segue em aberto.

## Evolução planejada

O [roadmap do README](../README.md#roadmap) distingue o que está disponível do que está planejado. A página web própria e as legendas SRT integram o planejamento. O encerramento da v1 segue em aberto. Imagens para PDF e outros conversores constam como possibilidades futuras.

A ordem **MP3 primeiro, SRT depois** foi aprovada. O README histórico registrou a opção de Whisper local para manter a mídia na máquina e aproveitar os tempos dos segmentos. Na comparação registrada, uma API externa deslocaria a execução para o provedor, exigiria credenciais e envio de áudio e poderia cobrar por uso. O modelo, os parâmetros e os critérios detalhados de qualidade continuam em discussão.

O desenho histórico propõe:

- Servir uma página própria em HTML, CSS e JavaScript pelo FastAPI, com seleção de arquivo e saída, estados de processamento e erro e download ao final.
- Receber o mesmo campo multipart `video` em uma futura `POST /api/conversoes/srt`, reaproveitar a extração para WAV e transcrever em português (`pt`) com Whisper local. O modelo multilíngue `base` em CPU é o ponto de partida proposto. Um processo Python separado permitiria impor um timeout à transcrição.
- Exportar `legendas.srt` em UTF-8, com blocos de texto numerados e tempos no formato `HH:MM:SS,mmm --> HH:MM:SS,mmm`. Validar texto e tempo final posterior ao inicial. Conferir a sincronização ao reproduzir o SRT com o vídeo, inclusive se houver atraso inicial na faixa de áudio.
- Quando a transcrição terminar sem trechos de fala, devolver `422` com “Nenhuma fala reconhecida”. A decisão atual sobre ausência de áudio no MP3 continua sendo a verificação da presença de faixa.

O README histórico também propôs um teste manual de MP3 com um vídeo de cerca de 20 s e duas frases audíveis. Os registros de A e D documentam os cenários efetivamente executados.

Para recuperar o desenho anterior, consulte `git show d32ce26a85fbf38ed0182c7e57e2d4c4e91e4906:README.md`. O planejamento de consolidação, o relatório técnico do executor e o parecer C.4 contextualizam as decisões e as ressalvas. O código e os testes acima são a referência do comportamento integrado.

As informações relevantes dos relatórios históricos foram consolidadas neste documento. Esta referência é suficiente para compreender a arquitetura atual sem consultar esses relatórios.
