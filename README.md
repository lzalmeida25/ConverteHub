# ConverteHub

O ConverteHub é um projeto pessoal de portfólio para reunir conversores de arquivos em uma aplicação web. A primeira versão serve para praticar upload e processamento de mídia no backend e a segunda acrescenta a integração com um modelo de reconhecimento de fala. A IA também será usada como apoio ao desenvolvimento, com revisão do código e teste de cada entrega.

## Estado atual

A rota `POST /api/conversoes/mp3` recebe um MP4 de até 50 MiB e 3 minutos e devolve `audio.mp3`. A interface desta entrega é a documentação interativa em `/docs`. A página própria e a transcrição estão planejadas.

### Executar e testar localmente

Use Python 3.10 ou superior e disponibilize os executáveis FFmpeg (com libmp3lame) e ffprobe no PATH. Na raiz do projeto, com uv instalado, use o PowerShell:

```powershell
uv venv --allow-existing .venv
uv pip install -e ".[test]"
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python -m uvicorn app.main:app
```

Abra [a documentação interativa](http://127.0.0.1:8000/docs), expanda a rota MP3, clique em **Try it out**, selecione um vídeo e clique em **Execute**. Use **Download file** para salvar e ouvir o áudio. Repita com um vídeo sem faixa de áudio para ver a mensagem de erro (HTTP 422). Um vídeo com uma faixa silenciosa possui áudio e pode gerar um MP3 silencioso.

## Primeira versão e entregas

A primeira versão estará pronta quando uma pessoa puder abrir a página local, enviar um MP4 com áudio (até **3 minutos e 50 MiB**) e baixar um MP3 que toque em um player comum.

1. **Vídeo → MP3 (v1).** Receber o vídeo, validar a mídia, extrair a primeira faixa de áudio para WAV com FFmpeg e convertê-la em MP3. Testar pela página com um vídeo de 20 segundos e duas frases. O MP3 deve tocar as duas frases e ter duração próxima à do vídeo. Um vídeo sem faixa de áudio deve gerar uma mensagem clara.
2. **Vídeo → legendas (segunda entrega).** Reutilizar a extração para WAV e transcrever a fala em português com Whisper local. Baixar o SRT e abri-lo junto com o mesmo vídeo. Conferir se cada trecho aparece e desaparece nos tempos correspondentes à fala.

**Roadmap posterior.** Imagens → PDF e outros conversores.

## Stack escolhida

| Camada | Escolha | Motivo |
| --- | --- | --- |
| Backend | Python com FastAPI e Uvicorn | Permite explorar um novo ecossistema, receber uploads multipart com `UploadFile` e testar as rotas pela documentação interativa da API. [Uploads no FastAPI](https://fastapi.tiangolo.com/tutorial/request-files/) |
| Interface | HTML, CSS e JavaScript servidos pelo FastAPI | Uma página com seletor de arquivo, opção de saída e mensagens de processamento e erro. A interface e a API rodam no mesmo servidor. |
| Mídia | FFmpeg e ffprobe | O ffprobe inspeciona o conteúdo do arquivo. O FFmpeg extrai a primeira faixa de áudio para um WAV temporário e, quando solicitado, codifica esse áudio em MP3. [ffprobe](https://www.ffmpeg.org/ffprobe.html) · [FFmpeg](https://www.ffmpeg.org/ffmpeg.html) |
| Reconhecimento de fala | Whisper local, modelo multilíngue `base` em CPU | Ponto de partida para vídeos curtos em português. A biblioteca Python expõe o texto e os tempos de cada segmento. [Whisper](https://github.com/openai/whisper) |

### Transcrição local ou API externa

| Critério | Whisper local | API externa, como Google Cloud Speech-to-Text v2 |
| --- | --- | --- |
| Custo | Sem cobrança por minuto. Usa CPU, memória e disco da máquina. | Cobrança pelo áudio processado, conforme o modelo e a modalidade. |
| Configuração | Requer Python, dependências do Whisper, FFmpeg e download inicial do modelo. | Requer conta, credenciais, internet e integração HTTP. O provedor executa o modelo. |
| Privacidade | Vídeo, áudio e legenda são processados na máquina. | O vídeo pode ficar na máquina, mas o áudio extraído é enviado ao provedor e segue suas regras de tratamento de dados. |
| Marcações de tempo | Início e fim por segmento, com exportação direta para SRT. | O exemplo fornece início e fim por palavra quando habilitado. O backend agruparia as palavras em blocos de legenda e escreveria o SRT. |

[Exportador SRT do Whisper](https://github.com/openai/whisper/blob/main/whisper/utils.py) · [Marcações de tempo do Google Cloud](https://docs.cloud.google.com/speech-to-text/docs/samples/speech-transcribe-word-time-offsets-v2) · [Preços do Google Cloud](https://cloud.google.com/speech-to-text/pricing)

A segunda entrega usará o **Whisper local** para manter a mídia na máquina. Um processo Python separado chamará a biblioteca Whisper com o WAV, em modo de transcrição e com idioma `pt`. Isso permite inspecionar os segmentos retornados e encerrar o processo se exceder o tempo limite. O exportador SRT da biblioteca escreve em UTF-8 e usa o início e o fim de cada segmento para montar blocos numerados, separados por uma linha em branco. Cada bloco contém uma linha de tempo no formato `HH:MM:SS,mmm --> HH:MM:SS,mmm`, seguida do texto. Antes de enviar o download, o backend verificará se há blocos com texto e se cada fim é posterior ao início. Os tempos devem seguir a linha do tempo do vídeo, preservando na extração um eventual atraso inicial da faixa de áudio. [Transcrição do Whisper](https://github.com/openai/whisper/blob/main/whisper/transcribe.py) · [Exportador SRT](https://github.com/openai/whisper/blob/main/whisper/utils.py)

## Fluxo previsto para as duas entregas

1. A página envia o arquivo no campo `video` de uma requisição multipart para `POST /api/conversoes/mp3` ou `POST /api/conversoes/srt`. O FastAPI recebe o campo como `UploadFile`. A aplicação limita o corpo da requisição antes do processamento multipart, com margem para seus cabeçalhos, e confere o limite de 50 MiB do arquivo antes da conversão.
2. O backend grava o vídeo com nome gerado pelo servidor em uma pasta temporária privada por requisição, fora do repositório e da pasta pública. O ffprobe verifica o contêiner, as faixas e a duração com base no conteúdo. A extração também pode detectar arquivos corrompidos que passaram pela inspeção inicial. O backend define um tempo máximo de execução para cada ferramenta.
3. As duas rotas chamam o mesmo serviço de extração. O FFmpeg lê a primeira faixa de áudio e grava um WAV nessa pasta. A rota de MP3 codifica esse WAV. A rota de legendas entrega o mesmo tipo de WAV ao Whisper.
4. Quando a saída estiver pronta, o FastAPI responde na mesma requisição com um `FileResponse` para baixar `audio.mp3` ou `legendas.srt`. A página indica que o arquivo está sendo processado e inicia o download ao receber o resultado.
5. O backend remove o vídeo, o WAV e a saída ao terminar de escrever a resposta, inclusive se o download for interrompido. Em caso de erro, cancela os processos em execução antes de excluir os temporários. A recuperação de pastas após um encerramento forçado do servidor fica planejada.

| Situação | Resposta planejada |
| --- | --- |
| Upload ausente ou vazio | `400`, com pedido para selecionar um vídeo. |
| Arquivo acima de 50 MiB | `413`, com indicação do limite. |
| Arquivo fora do formato aceito, ilegível ou sem faixa de vídeo | `422`, com pedido para enviar um MP4 válido. |
| Vídeo acima de 3 minutos ou sem faixa de áudio | `422`, com uma mensagem específica para cada caso. |
| Transcrição concluída sem trechos de fala | `422`, com a mensagem “Nenhuma fala reconhecida”. A conversão para MP3 continua disponível para vídeos com faixa de áudio. |
| Falha técnica ou tempo de processamento excedido | `500`, com uma mensagem sobre a etapa que falhou. O backend registra o diagnóstico e descarta qualquer saída parcial. |

## Estrutura inicial proposta

```text
ConverteHub/
├── README.md
├── LICENSE
├── pyproject.toml
├── app/
│   ├── main.py               # Aplicação FastAPI e rotas
│   ├── audio.py              # Inspeção, extração compartilhada e codificação MP3
│   ├── transcricao.py        # Integração com Whisper na segunda entrega
│   └── static/               # Página de upload
└── tests/
```
