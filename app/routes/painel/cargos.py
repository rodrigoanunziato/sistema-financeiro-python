
from flask import (
    Blueprint,
    render_template,
    session,
    jsonify,
    request,
    current_app,
)
from app.utils.auth import (
    login_required,
    permissao_requerida,
    tem_permissao_acao,
)
from app.database.conexao import conectar


# --------------------------------------------------
# CONFIGURAÇÕES DO MÓDULO
# --------------------------------------------------

MODULO = "cargos"
TABELA = "cargos"
TEMPLATE = "painel/cargos.html"

pagina = Blueprint(MODULO, __name__)


# --------------------------------------------------
# FUNÇÕES AUXILIARES
# --------------------------------------------------

def resposta_json(status, mensagem, codigo_http=200, **dados):
    return jsonify({
        "status": status,
        "mensagem": mensagem,
        **dados
    }), codigo_http


def tem_permissao_administrativa():
    return session.get("usuario_nivel") == "Administrador"


def validar_nome(nome):
    nome = nome.strip()

    if not nome:
        return "Informe o nome do cargo."

    if len(nome) > 100:
        return "O nome do cargo deve ter no máximo 100 caracteres."

    return None


def validar_id(valor):
    if isinstance(valor, bool):
        return None

    if not isinstance(valor, (str, int)):
        return None

    if not str(valor).isdigit():
        return None

    registro_id = int(valor)

    if registro_id <= 0:
        return None

    return registro_id


@pagina.route(f"/{MODULO}")
@login_required
@permissao_requerida("cargos")
def index():
    return render_template(TEMPLATE)


@pagina.route(f"/{MODULO}/listar")
@login_required
@permissao_requerida("cargos")
def listar():
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(f"""
            SELECT *
            FROM {TABELA}
            ORDER BY id DESC
        """)

        registros = cursor.fetchall()

        return jsonify(registros)

    except Exception:
        current_app.logger.exception(
            "Erro ao listar registros do módulo %s.",
            MODULO
        )

        return resposta_json(
            "erro",
            "Não foi possível carregar os cargos.",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


@pagina.route(
    f"/{MODULO}/salvar",
    methods=["POST"]
)
@login_required
def salvar():
    registro_id_recebido = request.form.get("id", "").strip()

    acao = "editar" if registro_id_recebido else "inserir"

    if not tem_permissao_acao(acao):
        return resposta_json(
            "erro",
            "Você não tem permissão para realizar esta ação.",
            403
        )

    conexao = None
    cursor = None

    try:
        nome = request.form.get("nome", "").strip()

        editando = bool(registro_id_recebido)
        registro_id = None

        if editando:
            registro_id = validar_id(registro_id_recebido)

            if registro_id is None:
                return resposta_json(
                    "erro",
                    "ID do cargo inválido.",
                    400
                )

        erro = validar_nome(nome)

        if erro:
            return resposta_json(
                "erro",
                erro,
                400
            )

        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        sql = f"""
            SELECT id
            FROM `{TABELA}`
            WHERE nome = %s
        """

        parametros = [nome]

        if editando:
            sql += " AND id <> %s"
            parametros.append(registro_id)

        sql += " LIMIT 1"

        cursor.execute(sql, tuple(parametros))

        if cursor.fetchone():
            return resposta_json(
                "erro",
                "Já existe um cargo com esse nome.",
                409
            )

        if editando:
            cursor.execute(
                f"SELECT id FROM `{TABELA}` WHERE id = %s",
                (registro_id,)
            )

            if not cursor.fetchone():
                return resposta_json(
                    "erro",
                    "Cargo não encontrado.",
                    404
                )
            
            cursor.execute(f"""
                UPDATE `{TABELA}`
                SET nome = %s
                WHERE id = %s
            """, (nome, registro_id))

            cargo_id = registro_id
            acao = "update"
            mensagem = "Cargo atualizado com sucesso."

        else:
            cursor.execute(f"""
                INSERT INTO `{TABELA}` (nome)
                VALUES (%s)
            """, (nome,))

            cargo_id = cursor.lastrowid
            acao = "insert"
            mensagem = "Cargo cadastrado com sucesso."

        conexao.commit()

        return resposta_json(
            "sucesso",
            mensagem,
            acao=acao,
            id=cargo_id,
            nome=nome
        )

    except Exception:
        if conexao:
            conexao.rollback()

        current_app.logger.exception(
            "Erro ao salvar registros do módulo %s.",
            MODULO
        )

        return resposta_json(
            "erro",
            "Ocorreu um erro ao salvar o cargo.",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()

@pagina.route(
    f"/{MODULO}/excluir",
    methods=["POST"]
)
@login_required
def excluir():
    if not tem_permissao_acao("excluir"):
        return resposta_json(
            "erro",
            "Você não tem permissão para excluir cargos.",
            403
        )

    conexao = None
    cursor = None

    try:
        dados = request.get_json(silent=True) or {}

        registro_id = validar_id(dados.get("id", ""))

        if registro_id is None:
            return resposta_json(
                "erro",
                "ID do cargo inválido.",
                400
            )

        conexao = conectar()
        cursor = conexao.cursor()

        # Verificar se o registro existe.
        cursor.execute(
            f"SELECT id FROM `{TABELA}` WHERE id = %s",
            (registro_id,)
        )

        if not cursor.fetchone():
            return resposta_json(
                "erro",
                "Cargo não encontrado.",
                404
            )

        # Excluir o registro.
        cursor.execute(
            f"DELETE FROM `{TABELA}` WHERE id = %s",
            (registro_id,)
        )

        conexao.commit()

        return resposta_json(
            "sucesso",
            "Cargo excluído com sucesso.",
            id=registro_id
        )

    except Exception:
        if conexao:
            conexao.rollback()

        current_app.logger.exception(
            "Erro ao excluir registros do módulo %s.",
            MODULO
        )

        return resposta_json(
            "erro",
            "Não foi possível excluir o cargo. Verifique se existem registros vinculados a ele.",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


@pagina.route(
    f"/{MODULO}/excluir-selecionados",
    methods=["POST"]
)
@login_required
def excluir_selecionados():
    if not tem_permissao_acao("excluir"):
        return resposta_json(
            "erro",
            "Você não tem permissão para excluir cargos.",
            403
        )

    conexao = None
    cursor = None

    try:
        dados = request.get_json(silent=True) or {}
        ids_recebidos = dados.get("ids")

        if not isinstance(ids_recebidos, list) or not ids_recebidos:
            return resposta_json(
                "erro",
                "Selecione pelo menos um cargo.",
                400
            )

        # Validar os IDs e eliminar duplicados.
        ids = []

        for valor in ids_recebidos:
            registro_id = validar_id(valor)

            if registro_id is None:
                return resposta_json(
                    "erro",
                    "A seleção contém um ID inválido.",
                    400
                )

            if registro_id not in ids:
                ids.append(registro_id)

        conexao = conectar()
        cursor = conexao.cursor()

        placeholders = ", ".join(["%s"] * len(ids))

        # Excluir todos os registros selecionados.
        cursor.execute(
            f"""
            DELETE FROM `{TABELA}`
            WHERE id IN ({placeholders})
            """,
            tuple(ids)
        )

        quantidade_excluida = cursor.rowcount

        if quantidade_excluida == 0:
            conexao.rollback()

            return resposta_json(
                "erro",
                "Nenhum dos cargos selecionados foi encontrado.",
                404
            )

        conexao.commit()

        return resposta_json(
            "sucesso",
            (
                f"{quantidade_excluida} cargo(s) "
                "excluído(s) com sucesso."
            ),
            quantidade=quantidade_excluida
        )

    except Exception:
        if conexao:
            conexao.rollback()

        current_app.logger.exception(
            "Erro ao excluir registros selecionados do módulo %s.",
            MODULO
        )

        return resposta_json(
            "erro",
            "Não foi possível excluir os cargos selecionados.",
            500
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# --------------------------------------------------
# LISTAR CARGOS PARA SELECTS
# --------------------------------------------------

@pagina.route("/cargos/listar-select")
@login_required
def listar_select():

    conexao = conectar()
    cursor = conexao.cursor(dictionary=True)

    cursor.execute("SELECT nome FROM cargos ORDER BY nome ASC")
    lista = cursor.fetchall()

    cursor.close()
    conexao.close()

    return jsonify(lista)
