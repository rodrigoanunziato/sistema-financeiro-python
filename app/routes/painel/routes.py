from flask import (
    Blueprint,
    render_template,
    request,
    session,
    redirect,
    url_for,
    flash,
    jsonify,
    current_app
)
from app.utils.auth import (
    login_required,
    tem_acesso_pagina,
    primeiro_endpoint_permitido,
)
from app.utils.menu import MENU_SISTEMA
from config import MODO_TESTE, EMAIL_SISTEMA, SENHA_PADRAO, NOME_SISTEMA, COR_PRIMARIA, COR_SECUNDARIA
from app.database.conexao import conectar
from app.utils.uploads import salvar_arquivo, excluir_arquivo

import os
import secrets


painel = Blueprint("painel", __name__)

# Configurações das fotos
EXTENSOES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}
TAMANHO_MAXIMO_FOTO = 2 * 1024 * 1024  # 2 MB




@painel.route("/painel")
@login_required
def index():
    # Verifica se o usuário possui acesso ao Dashboard.
    if not tem_acesso_pagina("dashboard"):
        endpoint = primeiro_endpoint_permitido(MENU_SISTEMA)

        if endpoint:
            return redirect(url_for(endpoint))

        # Encerra a sessão quando não há nenhuma página permitida.
        session.clear()

        flash(
            "Você não possui permissão para acessar o sistema. "
            "Entre em contato com o administrador.",
            "danger"
        )

        return redirect(url_for("main.index"))

    usuario_id = session.get("usuario_id")

    conexao = None
    cursor = None
    usuario = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM usuarios WHERE id = %s",
            (usuario_id,)
        )

        usuario = cursor.fetchone()

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()

    if not usuario:
        session.clear()

        flash(
            "Usuário não encontrado. Faça login novamente.",
            "danger"
        )

        return redirect(url_for("main.index"))

    # Atualiza o nome do usuário diretamente do banco.
    session["usuario_nome"] = usuario.get("nome")

    # Recupera e valida o nome da foto do usuário.
    foto_banco = usuario.get("foto")

    foto_nome = (
        os.path.basename(str(foto_banco))
        if foto_banco
        else ""
    )

    if not foto_nome or foto_nome == "sem_foto.webp":
        foto_nome = "sem_foto.webp"

    session["usuario_foto"] = foto_nome
    session.modified = True

    return render_template(
        "painel/index.html",
        nome=session.get("usuario_nome"),
        nivel=session.get("usuario_nivel"),
        foto_usuario=session.get("usuario_foto"),
        usuario=usuario,
        usuario_perfil=usuario
    )




@painel.route("/logout", methods=["POST"])
def logout():
    session.clear()

    flash("Deslogado com Sucesso!", "success")

    return redirect(url_for("main.index"))


@painel.app_context_processor
def gerar_token_csrf():
    token = session.get("_csrf_token")

    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token

    return {"csrf_token": token}



@painel.route("/painel/salvar-perfil", methods=["POST"])
@login_required
def salvar_perfil():
    conn = None
    cursor = None
    caminho_foto = None
    transacao_confirmada = False

    try:
        usuario_id = session.get("usuario_id")

        if not usuario_id:
            return jsonify({
                "status": "erro",
                "mensagem": "Usuário não autenticado."
            }), 401

        # Dados pessoais
        nome = request.form.get("nome", "").strip()
        cpf = request.form.get("cpf", "").strip()
        email = request.form.get("email", "").strip()
        telefone = request.form.get("telefone", "").strip()

        # Endereço
        cep = request.form.get("cep", "").strip()
        endereco = request.form.get("endereco", "").strip()
        numero = request.form.get("numero", "").strip()
        complemento = request.form.get("complemento", "").strip()
        bairro = request.form.get("bairro", "").strip()
        cidade = request.form.get("cidade", "").strip()
        estado = request.form.get("estado", "").strip()

        if not nome:
            return jsonify({
                "status": "erro",
                "mensagem": "O nome é obrigatório."
            }), 400

        if not email:
            return jsonify({
                "status": "erro",
                "mensagem": "O e-mail é obrigatório."
            }), 400

        conn = conectar()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT foto FROM usuarios WHERE id = %s",
            (usuario_id,)
        )

        usuario_atual = cursor.fetchone()

        if not usuario_atual:
            return jsonify({
                "status": "erro",
                "mensagem": "Usuário não encontrado."
            }), 404

        foto_anterior = usuario_atual.get("foto")

        foto_nome_anterior = (
            os.path.basename(str(foto_anterior))
            if foto_anterior
            else "sem_foto.webp"
        )

        arquivo_foto = request.files.get("foto")

        nova_foto_enviada = bool(
            arquivo_foto and arquivo_foto.filename
        )

        foto_nome = foto_nome_anterior

        if nova_foto_enviada:
            pasta_fotos = os.path.join(
                current_app.static_folder,
                "img",
                "usuarios"
            )

            try:
                foto_nome, caminho_foto = salvar_arquivo(
                    arquivo=arquivo_foto,
                    pasta_destino=pasta_fotos,
                    extensoes_permitidas=EXTENSOES_PERMITIDAS,
                    tamanho_maximo=TAMANHO_MAXIMO_FOTO
                )

            except ValueError as erro:
                return jsonify({
                    "status": "erro",
                    "mensagem": str(erro)
                }), 400

        foto_banco = (
            foto_nome if nova_foto_enviada
            else foto_anterior
        )

        sql = """
            UPDATE usuarios
            SET
                nome = %s,
                cpf = %s,
                email = %s,
                telefone = %s,
                cep = %s,
                endereco = %s,
                numero = %s,
                complemento = %s,
                bairro = %s,
                cidade = %s,
                estado = %s,
                foto = %s
            WHERE id = %s
        """

        valores = (
            nome,
            cpf,
            email,
            telefone,
            cep,
            endereco,
            numero,
            complemento,
            bairro,
            cidade,
            estado,
            foto_banco,
            usuario_id
        )

        cursor.execute(sql, valores)
        conn.commit()
        transacao_confirmada = True

        session["usuario_nome"] = nome

        session["usuario_foto"] = (
            os.path.basename(str(foto_banco))
            if foto_banco
            else "sem_foto.webp"
        )

        session.modified = True

        if (
            foto_banco
            and os.path.basename(str(foto_banco)) != "sem_foto.webp"
        ):
            foto_url = url_for(
                "static",
                filename=(
                    "img/usuarios/"
                    f"{os.path.basename(str(foto_banco))}"
                )
            )
        else:
            foto_url = url_for(
                "static",
                filename="img/sem_foto.webp"
            )

        if nova_foto_enviada and foto_anterior:
            pasta_fotos = os.path.join(
                current_app.static_folder,
                "img",
                "usuarios"
            )

            nome_antigo = os.path.basename(
                str(foto_anterior)
            )

            nome_novo = os.path.basename(
                str(foto_nome)
            )

            if (
                nome_antigo != nome_novo
                and nome_antigo != "sem_foto.webp"
            ):
                foto_excluida = excluir_arquivo(
                    nome_arquivo=nome_antigo,
                    pasta_destino=pasta_fotos
                )

                if not foto_excluida:
                    current_app.logger.warning(
                        "Não foi possível excluir a foto anterior "
                        "do usuário %s.",
                        usuario_id
                    )

        return jsonify({
            "status": "sucesso",
            "mensagem": "Perfil atualizado com sucesso!",
            "nome": nome,
            "foto_url": foto_url
        })

    except Exception:
        if conn and not transacao_confirmada:
            conn.rollback()

        if (
            caminho_foto
            and not transacao_confirmada
            and os.path.isfile(caminho_foto)
        ):
            try:
                os.remove(caminho_foto)

            except OSError as erro:
                current_app.logger.warning(
                    "Não foi possível remover a nova foto: %s",
                    erro
                )

        current_app.logger.exception(
            "Erro ao salvar perfil do usuário."
        )

        return jsonify({
            "status": "erro",
            "mensagem": (
                "Não foi possível salvar os dados do perfil."
            )
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()


@painel.route("/painel/salvar-configuracoes", methods=["POST"])
@login_required
def salvar_configuracoes():
    conn = None
    cursor = None
    arquivos_novos = []
    transacao_confirmada = False

    try:
        usuario_id = session.get("usuario_id")

        if not usuario_id:
            return jsonify({
                "status": "erro",
                "mensagem": "Usuário não autenticado."
            }), 401

        conn = conectar()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT nivel FROM usuarios WHERE id = %s",
            (usuario_id,)
        )

        usuario = cursor.fetchone()

        if not usuario:
            return jsonify({
                "status": "erro",
                "mensagem": "Usuário não encontrado."
            }), 404

        if usuario.get("nivel") != "Administrador":
            return jsonify({
                "status": "erro",
                "mensagem": (
                    "Você não tem permissão para alterar "
                    "as configurações do sistema."
                )
            }), 403

        nome_sistema = request.form.get(
            "nome_sistema", ""
        ).strip()

        email_sistema = request.form.get(
            "email_sistema", ""
        ).strip()

        telefone_sistema = request.form.get(
            "telefone_sistema", ""
        ).strip()

        endereco_sistema = request.form.get(
            "endereco_sistema", ""
        ).strip()

        cor_primaria = request.form.get(
            "cor_primaria", ""
        ).strip()

        cor_secundaria = request.form.get(
            "cor_secundaria", ""
        ).strip()

        if not nome_sistema:
            return jsonify({
                "status": "erro",
                "mensagem": "O nome do sistema é obrigatório."
            }), 400

        if not email_sistema:
            return jsonify({
                "status": "erro",
                "mensagem": "O e-mail do sistema é obrigatório."
            }), 400

        import re

        padrao_cor = r"^#[0-9a-fA-F]{6}$"

        if (
            not re.fullmatch(padrao_cor, cor_primaria)
            or not re.fullmatch(padrao_cor, cor_secundaria)
        ):
            return jsonify({
                "status": "erro",
                "mensagem": "Informe cores hexadecimais válidas."
            }), 400

        cursor.execute(
            "SELECT id, logo, icone FROM config LIMIT 1"
        )

        config_atual = cursor.fetchone()

        logo_anterior = (
            config_atual.get("logo")
            if config_atual else ""
        )

        icone_anterior = (
            config_atual.get("icone")
            if config_atual else ""
        )

        logo = logo_anterior or ""
        icone = icone_anterior or ""

        pasta_configuracoes = os.path.join(
            current_app.static_folder,
            "img",
            "configuracoes"
        )

        os.makedirs(pasta_configuracoes, exist_ok=True)

        extensoes_imagem = {
            ".jpg", ".jpeg", ".png", ".webp", ".ico"
        }

        tamanho_maximo = 2 * 1024 * 1024

        arquivo_logo = request.files.get("logo")

        if arquivo_logo and arquivo_logo.filename:
            logo, caminho_logo = salvar_arquivo(
                arquivo=arquivo_logo,
                pasta_destino=pasta_configuracoes,
                extensoes_permitidas=extensoes_imagem,
                tamanho_maximo=tamanho_maximo
            )

            arquivos_novos.append(caminho_logo)

        arquivo_icone = request.files.get("icone")

        if arquivo_icone and arquivo_icone.filename:
            icone, caminho_icone = salvar_arquivo(
                arquivo=arquivo_icone,
                pasta_destino=pasta_configuracoes,
                extensoes_permitidas=extensoes_imagem,
                tamanho_maximo=tamanho_maximo
            )

            arquivos_novos.append(caminho_icone)

        valores = (
            nome_sistema,
            email_sistema,
            telefone_sistema,
            endereco_sistema,
            logo,
            icone,
            cor_primaria,
            cor_secundaria
        )

        if config_atual:
            cursor.execute(
                """
                UPDATE config
                SET
                    nome_sistema = %s,
                    email_sistema = %s,
                    telefone_sistema = %s,
                    endereco_sistema = %s,
                    logo = %s,
                    icone = %s,
                    cor_primaria = %s,
                    cor_secundaria = %s
                WHERE id = %s
                """,
                valores + (config_atual["id"],)
            )
        else:
            cursor.execute(
                """
                INSERT INTO config (
                    nome_sistema,
                    email_sistema,
                    telefone_sistema,
                    endereco_sistema,
                    logo,
                    icone,
                    cor_primaria,
                    cor_secundaria
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                valores
            )

        conn.commit()
        transacao_confirmada = True

        arquivos_antigos = []

        if arquivo_logo and arquivo_logo.filename and logo_anterior:
            arquivos_antigos.append(logo_anterior)

        if arquivo_icone and arquivo_icone.filename and icone_anterior:
            arquivos_antigos.append(icone_anterior)

        nomes_novos = {
            os.path.basename(caminho)
            for caminho in arquivos_novos
        }

        for nome_antigo in arquivos_antigos:
            nome_antigo = os.path.basename(str(nome_antigo))

            if (
                nome_antigo
                and nome_antigo not in nomes_novos
                and nome_antigo not in {"sem_foto.webp"}
            ):
                try:
                    excluido = excluir_arquivo(
                        nome_arquivo=nome_antigo,
                        pasta_destino=pasta_configuracoes
                    )

                    if not excluido:
                        current_app.logger.warning(
                            "Não foi possível excluir o arquivo "
                            "de configuração antigo: %s",
                            nome_antigo
                        )

                except Exception:
                    current_app.logger.exception(
                        "Erro ao excluir arquivo de configuração antigo."
                    )

        return jsonify({
            "status": "sucesso",
            "mensagem": "Configurações salvas com sucesso!",
            "configuracoes": {
                "nome_sistema": nome_sistema,
                "email_sistema": email_sistema,
                "telefone_sistema": telefone_sistema,
                "endereco_sistema": endereco_sistema,
                "logo": logo,
                "icone": icone,
                "cor_primaria": cor_primaria,
                "cor_secundaria": cor_secundaria
            },
            "logo_url": (
                url_for(
                    "static",
                    filename=f"img/configuracoes/{os.path.basename(logo)}"
                )
                if logo else ""
            ),
            "icone_url": (
                url_for(
                    "static",
                    filename=f"img/configuracoes/{os.path.basename(icone)}"
                )
                if icone else ""
            )
        })

    except ValueError as erro:
        if conn and not transacao_confirmada:
            conn.rollback()

        for caminho in arquivos_novos:
            if os.path.isfile(caminho):
                try:
                    os.remove(caminho)
                except OSError:
                    current_app.logger.exception(
                        "Não foi possível remover arquivo temporário."
                    )

        return jsonify({
            "status": "erro",
            "mensagem": str(erro)
        }), 400

    except Exception:
        if conn and not transacao_confirmada:
            conn.rollback()

        if not transacao_confirmada:
            for caminho in arquivos_novos:
                if os.path.isfile(caminho):
                    try:
                        os.remove(caminho)
                    except OSError:
                        current_app.logger.exception(
                            "Não foi possível remover arquivo temporário."
                        )

        current_app.logger.exception(
            "Erro ao salvar as configurações do sistema."
        )

        return jsonify({
            "status": "erro",
            "mensagem": (
                "Não foi possível salvar as configurações do sistema."
            )
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()