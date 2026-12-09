import subprocess
import tempfile

import pytest
from fastapi.testclient import TestClient

from app.main import app


def ffmpeg(*args):
    return subprocess.run(["ffmpeg", "-nostdin", "-v", "error", *args],
                          check=True, capture_output=True).stdout


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    pastas = tmp_path / "temporarios"
    pastas.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(pastas))
    return TestClient(app), pastas


def video_curto(tmp_path, com_audio=True):
    video = tmp_path / "teste.mp4"
    audio = ["-f", "lavfi", "-i", "sine=frequency=440"] if com_audio else []
    ffmpeg("-f", "lavfi", "-i", "color=size=64x64", *audio, "-t", "1",
           "-c:v", "mpeg4", video)
    return video.read_bytes()


def enviar(cliente, dados):
    return cliente.post("/api/conversoes/mp3", files={"video": ("teste.mp4", dados, "video/mp4")})


def test_download(ambiente, tmp_path):
    cliente, pastas = ambiente
    assert cliente.get("/docs").status_code == 200
    assert "audio/mpeg" in cliente.get("/openapi.json").text
    resposta = enviar(cliente, video_curto(tmp_path))
    assert resposta.status_code == 200
    assert resposta.headers["content-type"] == "audio/mpeg"
    assert 'filename="audio.mp3"' in resposta.headers["content-disposition"]
    mp3 = tmp_path / "baixado.mp3"
    mp3.write_bytes(resposta.content)
    formato = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                      "stream=codec_name", "-of", "csv=p=0", mp3])
    assert formato.strip() == b"mp3"
    pcm = ffmpeg("-i", mp3, "-f", "s16le", "-ar", "16000", "-ac", "1", "pipe:1")
    assert 30000 < len(pcm) < 35000 and any(pcm)
    assert not list(pastas.iterdir())


def test_sem_audio(ambiente, tmp_path):
    cliente, pastas = ambiente
    resposta = enviar(cliente, video_curto(tmp_path, com_audio=False))
    assert resposta.status_code == 422
    assert "não contém uma faixa de áudio" in resposta.json()["detail"]
    assert not list(pastas.iterdir())


@pytest.mark.parametrize("dados,status", [(b"", 400), (b"invalido", 422)])
def test_invalido(ambiente, dados, status):
    cliente, pastas = ambiente
    assert enviar(cliente, dados).status_code == status
    assert not list(pastas.iterdir())


def test_download_interrompido(ambiente, tmp_path):
    _, pastas = ambiente

    async def interromper(scope, receive, send):
        async def enviar_ate_corpo(mensagem):
            if mensagem["type"] == "http.response.body":
                assert any(pastas.glob("convertehub-*/audio.mp3"))
                raise ConnectionResetError("download interrompido")
            await send(mensagem)
        await app(scope, receive, enviar_ate_corpo)

    with pytest.raises(ConnectionResetError):
        enviar(TestClient(interromper), video_curto(tmp_path))
    assert not list(pastas.iterdir())
