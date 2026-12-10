
import os

from flask import (
    Blueprint,
    render_template,
    session,
    jsonify,
    request,
    url_for,
    current_app,
)

from app import bcrypt
from app.utils.auth import (
    login_required,
    permissao_requerida,
)
from app.utils.menu import MENU_SISTEMA
from app.database.conexao import conectar
from app.utils.uploads import salvar_arquivo, excluir_arquivo


MODULO = "usuarios"
TABELA = "usuarios"
TEMPLATE = "painel/usuarios.html"
NOME_PASTA = "usuarios"

EXTENSOES_PERMITIDAS = {".jpg", ".jpeg", ".png", ".webp"}
TAMANHO_MAXIMO_FOTO = 2 * 1024 * 1024
NIVEIS_PERMITIDOS = {"comum", "Administrador"}

ACOES_PERMITIDAS = {
    "inserir",
    "editar",
    "excluir",
}


pagina = Blueprint(MODULO, __name__)


# --------------------------------------------------
# FUNÇÕES AUXILIARES
# --------------------------------------------------

def obter_pasta_fotos():
    return os.path.join(
        current_app.static_folder,
        "img",
        "usuarios",
    )


def resposta_json(status, mensagem, codigo_http=200, **dados):
    return jsonify({
        "status": status,
        "mensagem": mensagem,
        **dados,
    }), codigo_http


def tem_permissao_administrativa():
    return session.get("usuario_nivel") == "Administrador"


def tem_permissao_acao(acao, usuario_id=None):
    """
    Verifica a permissão de uma ação do usuário.

    Administradores possuem todas as permissões.
    Para os demais usuários, consulta usuarios_acoes.
    """

    if tem_permissao_administrativa():
        return True

    if acao not in ACOES_PERMITIDAS:
        return False

    usuario_id = (
        usuario_id
        if usuario_id is not None
        else session.get("usuario_id")
    )

    if not usuario_id:
        return False

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor()

        cursor.execute(
            """
            SELECT 1
            FROM usuarios_acoes
            WHERE usuario_id = %s
              AND acao = %s
            LIMIT 1
            """,
            (usuario_id, acao),
        )

        return cursor.fetchone() is not None

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


def obter_dados_formulario():
    campos = [
        "nome",
        "telefone",
        "email",
        "cpf",
        "cep",
        "endereco",
        "numero",
        "complemento",
        "bairro",
        "cidade",
        "estado",
        "nivel",
    ]

    dados = {
        campo: request.form.get(campo, "").strip()
        for campo in campos
    }

    dados["email"] = dados["email"].lower()
    dados["estado"] = dados["estado"].upper()

    return dados



def validar_dados(dados):
    if not dados["nome"]:
        return "Informe o nome."

    if not dados["email"]:
        return "Informe o e-mail."

    if not dados["nivel"]:
        return "Informe o nível de acesso."

    if dados["nivel"] not in NIVEIS_PERMITIDOS:
        conexao = None
        cursor = None

        try:
            conexao = conectar()
            cursor = conexao.cursor()

            cursor.execute(
                """
                SELECT id
                FROM cargos
                WHERE nome = %s
                LIMIT 1
                """,
                (dados["nivel"],)
            )

            if cursor.fetchone() is None:
                return "Nível de acesso inválido."

        except Exception:
            current_app.logger.exception(
                "Erro ao validar o nível de acesso."
            )
            return "Não foi possível validar o nível de acesso."

        finally:
            if cursor:
                cursor.close()

            if conexao:
                conexao.close()

    limites = {
        "nome": 100,
        "telefone": 20,
        "email": 100,
        "cpf": 14,
        "cep": 10,
        "endereco": 200,
        "numero": 10,
        "complemento": 100,
        "bairro": 100,
        "cidade": 100,
        "estado": 2,
    }

    for campo, limite in limites.items():
        if len(dados[campo]) > limite:
            return (
                f"O campo {campo} excede "
                f"o limite de {limite} caracteres."
            )

    return None


def validar_senha(senha, confirmar_senha, obrigatoria=False):
    if not senha and not confirmar_senha and not obrigatoria:
        return None

    if not senha:
        return "Informe a senha."

    if len(senha) < 3:
        return "A senha deve ter pelo menos 3 caracteres."

    if senha != confirmar_senha:
        return "A confirmação de senha não confere."

    return None


def email_duplicado(cursor, email, usuario_id=None):
    sql = f"SELECT id FROM {TABELA} WHERE email = %s"
    valores = [email]

    if usuario_id is not None:
        sql += " AND id <> %s"
        valores.append(usuario_id)

    cursor.execute(
        sql + " LIMIT 1",
        tuple(valores),
    )

    return cursor.fetchone() is not None


def obter_codigos_menu(menus):
    codigos = set()

    for menu in menus:
        codigo = menu.get("codigo")

        if codigo:
            codigos.add(codigo)

        submenus = menu.get("submenu", [])

        if submenus:
            codigos.update(obter_codigos_menu(submenus))

    return codigos


# --------------------------------------------------
# LISTAGEM DE USUÁRIOS
# --------------------------------------------------

@pagina.route(f"/{MODULO}")
@login_required
@permissao_requerida("usuarios")
def index():
    nome = session.get("usuario_nome")
    nivel = session.get("usuario_nivel")
    foto_usuario = session.get("usuario_foto")
    usuario_id = session.get("usuario_id")

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            f"SELECT * FROM {TABELA} WHERE id = %s",
            (usuario_id,),
        )
        usuario = cursor.fetchone()

        if not usuario:
            return "Usuário não encontrado.", 404

        cursor.execute(
            f"""
            SELECT
                id,
                nome,
                email,
                cpf,
                telefone,
                foto,
                nivel,
                ativo,
                data_cadastro
            FROM {TABELA}
            ORDER BY id DESC
            """
        )

        lista_usuarios = cursor.fetchall()

        permissoes_acoes = {
            "inserir": usuario["nivel"] == "Administrador" or tem_permissao_acao("inserir"),
            "editar": usuario["nivel"] == "Administrador" or tem_permissao_acao("editar"),
            "excluir": usuario["nivel"] == "Administrador" or tem_permissao_acao("excluir"),
        }

        return render_template(
            TEMPLATE,
            nome=nome,
            nivel=nivel,
            foto_usuario=foto_usuario,
            usuario=usuario,
            lista_usuarios=lista_usuarios,
            MENU_SISTEMA=MENU_SISTEMA,
            permissoes_acoes=permissoes_acoes,
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


@pagina.route(f"/{MODULO}/listar")
@login_required
@permissao_requerida("usuarios")
def listar():
    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            f"""
            SELECT
                id,
                nome,
                telefone,
                email,
                cpf,
                cep,
                endereco,
                numero,
                complemento,
                bairro,
                cidade,
                estado,
                nivel,
                foto,
                ativo,
                data_cadastro
            FROM {TABELA}
            ORDER BY id DESC
            """
        )

        return jsonify(cursor.fetchall())

    except Exception:
        current_app.logger.exception("Erro ao listar usuários.")

        return resposta_json(
            "erro",
            "Não foi possível carregar os usuários.",
            500,
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# --------------------------------------------------
# CADASTRO E EDIÇÃO
# --------------------------------------------------

@pagina.route(f"/{MODULO}/salvar", methods=["POST"])
@login_required
@permissao_requerida("usuarios")
def salvar():
    conexao = None
    cursor = None
    caminho_foto_nova = None
    transacao_confirmada = False

    try:
        registro_id = request.form.get("id", "").strip()
        editando = bool(registro_id)

        usuario_id_logado = session.get("usuario_id")

        if not usuario_id_logado:
            return resposta_json(
                "erro",
                "Sua sessão expirou. Entre novamente.",
                401,
            )

        usuario_id_logado = int(usuario_id_logado)

        # Verifica a permissão de inserir.
        if not editando:
            if not tem_permissao_acao("inserir"):
                return resposta_json(
                    "erro",
                    "Você não tem permissão para cadastrar usuários.",
                    403,
                )

        # Valida o ID e verifica a permissão de editar.
        else:
            if not registro_id.isdigit():
                return resposta_json(
                    "erro",
                    "ID do usuário inválido.",
                    400,
                )

            usuario_id_edicao = int(registro_id)

            if usuario_id_edicao != usuario_id_logado:
                if not tem_permissao_acao("editar"):
                    return resposta_json(
                        "erro",
                        "Você não tem permissão para editar outros usuários.",
                        403,
                    )

        dados = obter_dados_formulario()

        senha = request.form.get("senha", "")
        confirmar_senha = request.form.get("confirmar_senha", "")
        foto = request.files.get("foto")

        erro_senha = validar_senha(
            senha,
            confirmar_senha,
            obrigatoria=not editando,
        )

        if erro_senha:
            return resposta_json("erro", erro_senha, 400)

        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        usuario_atual = None

        if editando:
            cursor.execute(
                f"""
                SELECT id, senha, foto, nivel
                FROM {TABELA}
                WHERE id = %s
                """,
                (int(registro_id),),
            )

            usuario_atual = cursor.fetchone()

            if not usuario_atual:
                return resposta_json(
                    "erro",
                    "Usuário não encontrado.",
                    404,
                )

            # Usuários não administradores não podem alterar
            # o próprio nível de acesso pelo formulário.
            if not tem_permissao_administrativa():
                dados["nivel"] = usuario_atual["nivel"]

        else:
            # Impede que um usuário com permissão de inserir
            # crie uma conta de administrador.
            if not tem_permissao_administrativa():
                dados["nivel"] = "comum"

        erro = validar_dados(dados)

        if erro:
            return resposta_json("erro", erro, 400)

        if email_duplicado(
            cursor,
            dados["email"],
            int(registro_id) if editando else None,
        ):
            return resposta_json(
                "erro",
                "Este e-mail já está cadastrado.",
                400,
            )

        pasta_fotos = obter_pasta_fotos()

        foto_antiga = (
            usuario_atual["foto"]
            if editando
            else None
        )

        nome_foto = foto_antiga

        if foto and foto.filename:
            nome_foto, caminho_foto_nova = salvar_arquivo(
                arquivo=foto,
                pasta_destino=pasta_fotos,
                extensoes_permitidas=EXTENSOES_PERMITIDAS,
                tamanho_maximo=TAMANHO_MAXIMO_FOTO,
            )

        if editando:
            senha_hash = usuario_atual["senha"]

            if senha:
                senha_hash = bcrypt.generate_password_hash(
                    senha
                ).decode("utf-8")

            cursor.execute(
                f"""
                UPDATE {TABELA} SET
                    nome = %s,
                    telefone = %s,
                    email = %s,
                    cpf = %s,
                    cep = %s,
                    endereco = %s,
                    numero = %s,
                    complemento = %s,
                    bairro = %s,
                    cidade = %s,
                    estado = %s,
                    nivel = %s,
                    senha = %s,
                    foto = %s
                WHERE id = %s
                """,
                (
                    dados["nome"],
                    dados["telefone"],
                    dados["email"],
                    dados["cpf"],
                    dados["cep"],
                    dados["endereco"],
                    dados["numero"],
                    dados["complemento"],
                    dados["bairro"],
                    dados["cidade"],
                    dados["estado"],
                    dados["nivel"],
                    senha_hash,
                    nome_foto,
                    int(registro_id),
                ),
            )

            usuario_id = int(registro_id)
            acao = "update"
            mensagem = "Usuário atualizado com sucesso."

        else:
            senha_hash = bcrypt.generate_password_hash(
                senha
            ).decode("utf-8")

            cursor.execute(
                f"""
                INSERT INTO {TABELA} (
                    nome,
                    telefone,
                    email,
                    cpf,
                    cep,
                    endereco,
                    numero,
                    complemento,
                    bairro,
                    cidade,
                    estado,
                    nivel,
                    senha,
                    foto,
                    ativo,
                    data_cadastro
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, NOW()
                )
                """,
                (
                    dados["nome"],
                    dados["telefone"],
                    dados["email"],
                    dados["cpf"],
                    dados["cep"],
                    dados["endereco"],
                    dados["numero"],
                    dados["complemento"],
                    dados["bairro"],
                    dados["cidade"],
                    dados["estado"],
                    dados["nivel"],
                    senha_hash,
                    nome_foto,
                    "Sim",
                ),
            )

            usuario_id = cursor.lastrowid
            acao = "insert"
            mensagem = "Usuário cadastrado com sucesso."

        conexao.commit()
        transacao_confirmada = True

        if (
            editando
            and caminho_foto_nova
            and foto_antiga
            and os.path.basename(str(foto_antiga)) != "sem_foto.webp"
        ):
            excluir_arquivo(
                nome_arquivo=foto_antiga,
                pasta_destino=pasta_fotos,
            )

        foto_nome = (
            os.path.basename(str(nome_foto))
            if nome_foto
            else "sem_foto.webp"
        )

        foto_url = url_for(
            "static",
            filename=f"img/{NOME_PASTA}/{foto_nome}",
        )

        return resposta_json(
            "sucesso",
            mensagem,
            acao=acao,
            id=usuario_id,
            foto=foto_nome,
            foto_url=foto_url,
        )

    except ValueError as erro:
        if conexao and not transacao_confirmada:
            conexao.rollback()

        return resposta_json("erro", str(erro), 400)

    except Exception:
        if conexao and not transacao_confirmada:
            conexao.rollback()

        current_app.logger.exception("Erro ao salvar usuário.")

        return resposta_json(
            "erro",
            "Ocorreu um erro interno ao salvar o usuário.",
            500,
        )

    finally:
        if caminho_foto_nova and not transacao_confirmada:
            try:
                if os.path.isfile(caminho_foto_nova):
                    os.remove(caminho_foto_nova)
            except OSError:
                current_app.logger.exception(
                    "Não foi possível remover a foto temporária."
                )

        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# --------------------------------------------------
# ATIVAR E DESATIVAR USUÁRIOS
# --------------------------------------------------

@pagina.route(
    f"/{MODULO}/<int:usuario_id>/status",
    methods=["POST"],
)
@login_required
@permissao_requerida("usuarios")
def alternar_status(usuario_id):
    if usuario_id == session.get("usuario_id"):
        return resposta_json(
            "erro",
            "Você não pode desativar o próprio usuário.",
            400,
        )

    if not tem_permissao_acao("editar"):
        return resposta_json(
            "erro",
            "Você não tem permissão para alterar o status dos usuários.",
            403,
        )

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            f"SELECT id, nome, ativo FROM {TABELA} WHERE id = %s",
            (usuario_id,),
        )

        usuario = cursor.fetchone()

        if not usuario:
            return resposta_json(
                "erro",
                "Usuário não encontrado.",
                404,
            )

        status_atual = usuario["ativo"]

        ativo = (
            str(status_atual).strip().lower()
            in ("sim", "1", "true", "ativo")
        )

        novo_status = "Não" if ativo else "Sim"

        cursor.execute(
            f"UPDATE {TABELA} SET ativo = %s WHERE id = %s",
            (novo_status, usuario_id),
        )

        conexao.commit()

        return resposta_json(
            "sucesso",
            f"Usuário {'desativado' if ativo else 'ativado'} com sucesso.",
            id=usuario_id,
            ativo=novo_status,
        )

    except Exception:
        if conexao:
            conexao.rollback()

        current_app.logger.exception(
            "Erro ao alterar o status do usuário."
        )

        return resposta_json(
            "erro",
            "Não foi possível alterar o status do usuário.",
            500,
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# --------------------------------------------------
# EXCLUIR UM USUÁRIO
# --------------------------------------------------

@pagina.route(
    f"/{MODULO}/<int:usuario_id>/excluir",
    methods=["POST"],
)
@login_required
@permissao_requerida("usuarios")
def excluir(usuario_id):
    if usuario_id == session.get("usuario_id"):
        return resposta_json(
            "erro",
            "Você não pode excluir o próprio usuário.",
            400,
        )

    if not tem_permissao_acao("excluir"):
        return resposta_json(
            "erro",
            "Você não tem permissão para excluir usuários.",
            403,
        )

    conexao = None
    cursor = None
    foto_usuario = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            f"SELECT id, nome, foto FROM {TABELA} WHERE id = %s",
            (usuario_id,),
        )

        usuario = cursor.fetchone()

        if not usuario:
            return resposta_json(
                "erro",
                "Usuário não encontrado.",
                404,
            )

        foto_usuario = usuario["foto"]

        cursor.execute(
            f"DELETE FROM {TABELA} WHERE id = %s",
            (usuario_id,),
        )

        conexao.commit()

        if (
            foto_usuario
            and os.path.basename(str(foto_usuario)) != "sem_foto.webp"
        ):
            excluir_arquivo(
                nome_arquivo=os.path.basename(str(foto_usuario)),
                pasta_destino=obter_pasta_fotos(),
            )

        return resposta_json(
            "sucesso",
            "Usuário excluído com sucesso.",
            id=usuario_id,
        )

    except Exception:
        if conexao:
            conexao.rollback()

        current_app.logger.exception("Erro ao excluir usuário.")

        return resposta_json(
            "erro",
            "Não foi possível excluir o usuário. "
            "Verifique se existem registros vinculados a ele.",
            500,
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# --------------------------------------------------
# EXCLUIR USUÁRIOS SELECIONADOS
# --------------------------------------------------

@pagina.route(
    f"/{MODULO}/excluir-selecionados",
    methods=["POST"],
)
@login_required
@permissao_requerida("usuarios")
def excluir_selecionados():
    if not tem_permissao_acao("excluir"):
        return resposta_json(
            "erro",
            "Você não tem permissão para excluir usuários.",
            403,
        )

    conexao = None
    cursor = None
    transacao_confirmada = False

    try:
        dados = request.get_json(silent=True) or {}
        ids_recebidos = dados.get("ids")

        if not isinstance(ids_recebidos, list) or not ids_recebidos:
            return resposta_json(
                "erro",
                "Selecione pelo menos um usuário.",
                400,
            )

        ids = []

        for valor in ids_recebidos:
            if (
                not isinstance(valor, (str, int))
                or isinstance(valor, bool)
                or not str(valor).isdigit()
                or int(valor) <= 0
            ):
                return resposta_json(
                    "erro",
                    "A seleção contém um ID inválido.",
                    400,
                )

            usuario_id = int(valor)

            if usuario_id not in ids:
                ids.append(usuario_id)

        usuario_logado = session.get("usuario_id")

        if usuario_logado is not None and int(usuario_logado) in ids:
            return resposta_json(
                "erro",
                "Você não pode excluir o próprio usuário. "
                "Remova seu usuário da seleção e tente novamente.",
                400,
            )

        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        placeholders = ", ".join(["%s"] * len(ids))

        cursor.execute(
            f"""
            SELECT id, foto
            FROM {TABELA}
            WHERE id IN ({placeholders})
            """,
            tuple(ids),
        )

        usuarios_encontrados = cursor.fetchall()

        if not usuarios_encontrados:
            return resposta_json(
                "erro",
                "Nenhum dos usuários selecionados foi encontrado.",
                404,
            )

        ids_encontrados = [
            usuario["id"]
            for usuario in usuarios_encontrados
        ]

        placeholders_encontrados = ", ".join(
            ["%s"] * len(ids_encontrados)
        )

        cursor.execute(
            f"""
            DELETE FROM {TABELA}
            WHERE id IN ({placeholders_encontrados})
            """,
            tuple(ids_encontrados),
        )

        quantidade_excluida = cursor.rowcount

        conexao.commit()
        transacao_confirmada = True

        pasta_fotos = obter_pasta_fotos()

        for usuario in usuarios_encontrados:
            foto = usuario.get("foto")

            if not foto:
                continue

            nome_foto = os.path.basename(str(foto))

            if nome_foto == "sem_foto.webp":
                continue

            try:
                excluida = excluir_arquivo(
                    nome_arquivo=nome_foto,
                    pasta_destino=pasta_fotos,
                )

                if not excluida:
                    current_app.logger.warning(
                        "Não foi possível excluir a foto %s "
                        "do usuário %s.",
                        nome_foto,
                        usuario["id"],
                    )

            except Exception:
                current_app.logger.exception(
                    "Erro ao excluir a foto do usuário %s.",
                    usuario["id"],
                )

        return resposta_json(
            "sucesso",
            f"{quantidade_excluida} usuário(s) excluído(s) com sucesso.",
            quantidade=quantidade_excluida,
        )

    except Exception:
        if conexao and not transacao_confirmada:
            conexao.rollback()

        current_app.logger.exception(
            "Erro ao excluir usuários selecionados."
        )

        return resposta_json(
            "erro",
            "Não foi possível excluir os usuários selecionados.",
            500,
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


# --------------------------------------------------
# FUNÇÕES AUXILIARES DE PERMISSÕES
# --------------------------------------------------

@pagina.route(
    f"/{MODULO}/permissoes/<int:usuario_id>",
    methods=["GET"],
)
@login_required
@permissao_requerida("usuarios")
def buscar_permissoes(usuario_id):
    if not tem_permissao_administrativa():
        return resposta_json(
            "erro",
            "Você não tem permissão para consultar as permissões.",
            403,
        )

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            f"SELECT id FROM {TABELA} WHERE id = %s",
            (usuario_id,),
        )

        if not cursor.fetchone():
            return resposta_json(
                "erro",
                "Usuário não encontrado.",
                404,
            )

        cursor.execute(
            """
            SELECT menu_id
            FROM usuarios_permissoes
            WHERE usuario_id = %s
            ORDER BY menu_id
            """,
            (usuario_id,),
        )

        paginas = [
            registro["menu_id"]
            for registro in cursor.fetchall()
        ]

        cursor.execute(
            """
            SELECT acao
            FROM usuarios_acoes
            WHERE usuario_id = %s
            ORDER BY acao
            """,
            (usuario_id,),
        )

        acoes = [
            registro["acao"]
            for registro in cursor.fetchall()
        ]

        return resposta_json(
            "sucesso",
            "Permissões consultadas com sucesso.",
            usuario_id=usuario_id,
            paginas=paginas,
            acoes=acoes,
        )

    except Exception:
        current_app.logger.exception(
            "Erro ao buscar permissões do usuário."
        )

        return resposta_json(
            "erro",
            "Não foi possível consultar as permissões.",
            500,
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


@pagina.route(
    f"/{MODULO}/permissoes/<int:usuario_id>",
    methods=["POST"],
)
@login_required
@permissao_requerida("usuarios")
def salvar_permissoes(usuario_id):
    if not tem_permissao_administrativa():
        return resposta_json(
            "erro",
            "Você não tem permissão para alterar as permissões.",
            403,
        )

    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return resposta_json(
            "erro",
            "Os dados enviados são inválidos.",
            400,
        )

    paginas = dados.get("paginas")
    acoes = dados.get("acoes")

    if not isinstance(paginas, list) or not isinstance(acoes, list):
        return resposta_json(
            "erro",
            "As páginas e ações devem ser listas.",
            400,
        )

    if not all(isinstance(item, str) for item in paginas):
        return resposta_json(
            "erro",
            "A lista de páginas contém valores inválidos.",
            400,
        )

    if not all(isinstance(item, str) for item in acoes):
        return resposta_json(
            "erro",
            "A lista de ações contém valores inválidos.",
            400,
        )

    paginas = list(dict.fromkeys(paginas))
    acoes = list(dict.fromkeys(acoes))

    paginas_permitidas = obter_codigos_menu(MENU_SISTEMA)

    if not set(paginas).issubset(paginas_permitidas):
        return resposta_json(
            "erro",
            "Uma ou mais páginas informadas são inválidas.",
            400,
        )

    if not set(acoes).issubset(ACOES_PERMITIDAS):
        return resposta_json(
            "erro",
            "Uma ou mais ações informadas são inválidas.",
            400,
        )

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            f"SELECT id FROM {TABELA} WHERE id = %s",
            (usuario_id,),
        )

        if not cursor.fetchone():
            return resposta_json(
                "erro",
                "Usuário não encontrado.",
                404,
            )

        cursor.execute(
            """
            DELETE FROM usuarios_permissoes
            WHERE usuario_id = %s
            """,
            (usuario_id,),
        )

        cursor.execute(
            """
            DELETE FROM usuarios_acoes
            WHERE usuario_id = %s
            """,
            (usuario_id,),
        )

        if paginas:
            cursor.executemany(
                """
                INSERT INTO usuarios_permissoes (
                    usuario_id,
                    menu_id
                )
                VALUES (%s, %s)
                """,
                [
                    (usuario_id, item)
                    for item in paginas
                ],
            )

        if acoes:
            cursor.executemany(
                """
                INSERT INTO usuarios_acoes (
                    usuario_id,
                    acao
                )
                VALUES (%s, %s)
                """,
                [
                    (usuario_id, item)
                    for item in acoes
                ],
            )

        conexao.commit()

        return resposta_json(
            "sucesso",
            "Permissões salvas com sucesso.",
            usuario_id=usuario_id,
            paginas=paginas,
            acoes=acoes,
        )

    except Exception:
        if conexao:
            conexao.rollback()

        current_app.logger.exception(
            "Erro ao salvar permissões do usuário."
        )

        return resposta_json(
            "erro",
            "Não foi possível salvar as permissões.",
            500,
        )

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()
