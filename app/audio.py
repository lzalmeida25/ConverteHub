import json
import logging
import math
import subprocess
from pathlib import Path

from fastapi import HTTPException

logger = logging.getLogger(__name__)


def run_tool(args: list, *, etapa: str, erro_midia: str | None = None):
    try:
        return subprocess.run(args, check=True, capture_output=True, timeout=90).stdout
    except subprocess.CalledProcessError as exc:
        logger.warning("%s: %s", etapa, exc.stderr[-1000:])
        if erro_midia:
            raise HTTPException(422, erro_midia) from exc
    except (OSError, subprocess.TimeoutExpired):
        logger.exception("Falha na etapa %s", etapa)
    raise HTTPException(500, f"Falha ao {etapa}. Confira a instalação do FFmpeg e ffprobe.")


def extrair_audio(video: Path, wav: Path):
    invalido = "Envie um vídeo MP4 válido."
    dados = json.loads(run_tool([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file", "-f", "mov",
        "-show_entries", "format=duration:format_tags=major_brand:stream=codec_type:stream_disposition=attached_pic",
        "-of", "json", video,
    ], etapa="inspecionar o vídeo", erro_midia=invalido))
    formato = dados["format"]
    marca = formato.get("tags", {}).get("major_brand", "").strip()
    faixas = dados.get("streams", [])
    if marca in {"", "qt"} or not any(
        f["codec_type"] == "video" and not f["disposition"]["attached_pic"] for f in faixas
    ):
        raise HTTPException(422, invalido)
    duracao = float(formato.get("duration", "nan"))
    if not math.isfinite(duracao) or duracao <= 0:
        raise HTTPException(422, invalido)
    if duracao > 180:
        raise HTTPException(422, "O vídeo deve ter até 3 minutos.")
    if not any(f["codec_type"] == "audio" for f in faixas):
        raise HTTPException(422, "O vídeo não contém uma faixa de áudio.")
    run_tool([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist", "file",
        "-f", "mov", "-i", video, "-map", "0:a:0", "-af", "aresample=async=1:first_pts=0",
        "-ar", "44100", "-ac", "2", "-t", "180", "-c:a", "pcm_s16le", wav,
    ], etapa="extrair o áudio", erro_midia="Não foi possível ler a faixa de áudio.")


def gerar_mp3(wav: Path, mp3: Path):
    run_tool(["ffmpeg", "-nostdin", "-v", "error", "-i", wav, "-c:a", "libmp3lame",
              "-b:a", "160k", mp3], etapa="codificar o MP3")
