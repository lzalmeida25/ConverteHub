# ConverteHub

O ConverteHub é um projeto pessoal de portfólio para conversão de arquivos. A primeira entrega funcional converte vídeo MP4 em áudio MP3. A interface atual é o Swagger, disponível em `/docs` quando a aplicação está rodando localmente.

## Conversão MP4 → MP3

| Item | Valor |
| --- | --- |
| Rota | `POST /api/conversoes/mp3` |
| Envio | `multipart/form-data`, com o arquivo no campo `video` |
| Limites | Até 50 MiB por arquivo e 180 segundos de vídeo |
| Download | `audio.mp3`, com `Content-Type: audio/mpeg` |

O backend usa Python, FastAPI e Uvicorn. O ffprobe inspeciona a mídia, e o FFmpeg extrai a primeira faixa de áudio para WAV e a codifica em MP3 com `libmp3lame`. O processamento ocorre localmente, em um diretório temporário por requisição.

O arquivo deve ter uma faixa de vídeo e uma faixa de áudio. Um envio ausente ou vazio retorna `400`. O excesso de tamanho retorna `413` e pode ser detectado pelo tamanho declarado da requisição, durante a leitura do corpo ou na conferência do arquivo recebido. A rota retorna `422` quando rejeita a mídia, por exemplo, por duração acima do limite ou falta de faixa de áudio.

## Pré-requisitos

- Windows com PowerShell para os comandos deste guia.
- Python `>=3.10`, conforme o requisito de [pyproject.toml](pyproject.toml). Use Python 3.14.7 para reproduzir o ambiente validado.
- `uv` para criar o ambiente virtual e instalar as dependências.
- `ffmpeg` com suporte ao encoder `libmp3lame` e `ffprobe` no `PATH` do terminal que inicia a aplicação ou roda os testes.

Confira as ferramentas no PowerShell:

```powershell
uv --version
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -encoders | Select-String libmp3lame
```

## Instalar e iniciar

Na raiz do repositório, em uma cópia nova:

```powershell
uv venv --python 3.14 .venv
.\.venv\Scripts\python.exe --version
uv pip install --no-cache --link-mode copy --python .\.venv\Scripts\python.exe -e ".[test]"
uv pip check --python .\.venv\Scripts\python.exe
.\.venv\Scripts\python.exe -m uvicorn app.main:app
```

A instalação em modo de cópia evita o erro `396` observado no Windows ao criar links físicos. O comando lê as dependências de `pyproject.toml`, e o extra `test` inclui pytest e HTTPX. Se já houver uma `.venv` compatível, use seu interpretador e comece pela verificação da versão. Use `Ctrl+C` para encerrar o servidor.

## Usar pelo Swagger

1. Abra [a documentação interativa](http://127.0.0.1:8000/docs).
2. Expanda `POST /api/conversoes/mp3` e clique em **Try it out**.
3. No campo `video`, selecione um MP4 com áudio dentro dos limites e clique em **Execute**.
4. Na resposta `200`, use **Download file** para baixar `audio.mp3` e abra o arquivo em um player.
5. Para verificar um caso de erro, repita com um MP4 sem faixa de áudio. A resposta esperada é `422`, com a mensagem “O vídeo não contém uma faixa de áudio.”

## Executar os testes

Na raiz do repositório, com as dependências instaladas:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

A suíte cobre o download e a decodificação do MP3, vídeo sem faixa de áudio, envio vazio, mídia inválida e interrupção simulada do download. Os testes geram suas próprias amostras com FFmpeg e conferem a limpeza dos temporários. A suíte roda sem iniciar o Uvicorn.

## Estrutura do projeto

| Caminho | Responsabilidade |
| --- | --- |
| [app/main.py](app/main.py) | Aplicação FastAPI, limites do upload, rota e resposta de download |
| [app/audio.py](app/audio.py) | Inspeção da mídia, extração da primeira faixa de áudio e codificação MP3 |
| [tests/test_mp3.py](tests/test_mp3.py) | Testes da conversão e dos cenários de erro |
| [pyproject.toml](pyproject.toml) | Requisito de Python, dependências e configuração do pytest |

[Arquitetura do ConverteHub](docs/ARCHITECTURE.md)

## Roadmap

- **Disponível** — conversão de MP4 para MP3.
- **Planejado** — página web própria para upload e download, transcrição de áudio com Whisper local e geração de legendas em SRT.
- **Futuro** — conversão de imagens para PDF e outros conversores.

O escopo de encerramento da v1 continua em aberto.

## Contribuição

Use uma branch por tarefa aprovada, a partir da `main` atualizada, ou continue na branch já destinada à tarefa. Escreva commits no formato Conventional Commits, com a descrição em português. Execute os testes e registre a validação no Pull Request para a `main`. Luiz integra as entregas aprovadas com **Squash and merge**.

## Licença

Distribuído sob a licença MIT. Consulte [LICENSE](LICENSE).
