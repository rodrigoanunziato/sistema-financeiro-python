import os
import uuid

from pathlib import Path
from werkzeug.utils import secure_filename


def salvar_arquivo(
    arquivo,
    pasta_destino,
    extensoes_permitidas,
    tamanho_maximo=None
):

    if not arquivo or not arquivo.filename:
        raise ValueError("Nenhum arquivo foi selecionado.")

    nome_seguro = secure_filename(arquivo.filename)
    extensao = Path(nome_seguro).suffix.lower().lstrip(".")

    extensoes = {
        str(ext).lower().lstrip(".")
        for ext in extensoes_permitidas
    }

    if not extensao or extensao not in extensoes:
        raise ValueError(
            "Formato inválido. Use JPG, PNG ou WEBP."
        )

    if tamanho_maximo is not None:
        arquivo.stream.seek(0)
        conteudo = arquivo.stream.read(tamanho_maximo + 1)
        arquivo.stream.seek(0)

        if len(conteudo) > tamanho_maximo:
            raise ValueError(
                "O arquivo deve ter no máximo 2 MB."
            )

    os.makedirs(pasta_destino, exist_ok=True)

    nome_arquivo = f"{uuid.uuid4().hex}.{extensao}"
    caminho_arquivo = os.path.join(
        pasta_destino,
        nome_arquivo
    )

    try:
        arquivo.save(caminho_arquivo)
    except Exception:
        if os.path.isfile(caminho_arquivo):
            os.remove(caminho_arquivo)
        raise

    return nome_arquivo, caminho_arquivo

def excluir_arquivo(nome_arquivo, pasta_destino):

    if not nome_arquivo:
        return False

    nome_arquivo = os.path.basename(str(nome_arquivo))

    if nome_arquivo == "sem_foto.webp":
        return False

    pasta_real = os.path.realpath(pasta_destino)

    caminho_arquivo = os.path.realpath(
        os.path.join(pasta_real, nome_arquivo)
    )

    if os.path.dirname(caminho_arquivo) != pasta_real:
        return False

    if not os.path.isfile(caminho_arquivo):
        return False

    try:
        os.remove(caminho_arquivo)
        return True

    except OSError:
        return False