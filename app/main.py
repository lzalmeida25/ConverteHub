import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.formparsers import MultiPartException
from starlette.responses import JSONResponse

from .audio import extrair_audio, gerar_mp3

LIMITE_VIDEO = 50 * 1024 * 1024
LIMITE_CORPO = LIMITE_VIDEO + 64 * 1024
MENSAGEM_LIMITE = "Envie um vídeo de até 50 MiB."


class LimiteUpload:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        recebido = 0
        excedido = False

        async def ler():
            nonlocal recebido, excedido
            mensagem = await receive()
            recebido += len(mensagem.get("body", b""))
            if recebido > LIMITE_CORPO:
                excedido = True
                # O parser multipart fecha seus arquivos parciais ao receber esta exceção.
                raise MultiPartException(MENSAGEM_LIMITE)
            return mensagem

        async def responder(mensagem):
            if excedido and mensagem["type"] == "http.response.start":
                mensagem = dict(mensagem, status=413)
            await send(mensagem)

        tamanho = dict(scope["headers"]).get(b"content-length", b"")
        if tamanho.isdigit() and int(tamanho) > LIMITE_CORPO:
            return await JSONResponse({"detail": MENSAGEM_LIMITE}, 413)(scope, receive, send)
        await self.app(scope, ler, responder)


app = FastAPI(title="ConverteHub")
app.add_middleware(LimiteUpload)


def pasta_temporaria():
    with TemporaryDirectory(prefix="convertehub-") as pasta:
        yield Path(pasta)


@app.post("/api/conversoes/mp3", response_class=FileResponse, responses={
    200: {"content": {"audio/mpeg": {"schema": {"type": "string", "format": "binary"}}}},
})
def converter_mp3(
    pasta: Annotated[Path, Depends(pasta_temporaria, scope="request")],
    video: Annotated[UploadFile | None, File()] = None,
):
    if video is None or not video.size:
        raise HTTPException(400, "Selecione um vídeo MP4.")
    if video.size > LIMITE_VIDEO:
        raise HTTPException(413, MENSAGEM_LIMITE)
    entrada = pasta / "entrada.mp4"
    with entrada.open("wb") as destino:
        shutil.copyfileobj(video.file, destino)
    wav = pasta / "audio.wav"
    mp3 = pasta / "audio.mp3"
    extrair_audio(entrada, wav)
    gerar_mp3(wav, mp3)
    return FileResponse(mp3, media_type="audio/mpeg", filename="audio.mp3")
