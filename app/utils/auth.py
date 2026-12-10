
from functools import wraps

from flask import (
    abort,
    current_app,
    flash,
    redirect,
    session,
    url_for,
)
from app.database.conexao import conectar


def login_required(funcao):
    @wraps(funcao)
    def decorada(*args, **kwargs):
        if "usuario_id" not in session:
            flash("Sem acesso, faça o login!", "danger")
            return redirect(url_for("main.index"))

        return funcao(*args, **kwargs)

    return decorada


def obter_permissoes_paginas(usuario_id=None):
    if usuario_id is None:
        usuario_id = session.get("usuario_id")

    if not usuario_id:
        return set()

    if session.get("usuario_nivel") == "Administrador":
        return {"*"}

    conexao = None
    cursor = None

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT menu_id
            FROM usuarios_permissoes
            WHERE usuario_id = %s
            """,
            (usuario_id,)
        )

        return {
            registro["menu_id"]
            for registro in cursor.fetchall()
        }

    except Exception:
        current_app.logger.exception(
            "Erro ao consultar permissões de páginas."
        )
        return set()

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()


def tem_acesso_pagina(codigo):
    permissoes = obter_permissoes_paginas()

    return "*" in permissoes or codigo in permissoes



def tem_permissao_acao(acao, usuario_id=None):
    if not session.get("usuario_id"):
        return False

    if session.get("usuario_nivel") == "Administrador":
        return True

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

    except Exception:
        current_app.logger.exception(
            "Erro ao consultar permissão de ação."
        )
        return False

    finally:
        if cursor:
            cursor.close()

        if conexao:
            conexao.close()




def permissao_requerida(codigo):
    def decorador(funcao):
        @wraps(funcao)
        def decorada(*args, **kwargs):
            if "usuario_id" not in session:
                flash("Sem acesso, faça o login!", "danger")
                return redirect(url_for("main.index"))

            if not tem_acesso_pagina(codigo):
                abort(403)

            return funcao(*args, **kwargs)

        return decorada

    return decorador


def filtrar_menu_permitido(menus, permissoes=None):
    if permissoes is None:
        permissoes = obter_permissoes_paginas()

    if "*" in permissoes:
        return menus

    menus_filtrados = []

    for item in menus:
        submenus = item.get("submenu") or []

        if submenus:
            submenus_filtrados = filtrar_menu_permitido(
                submenus,
                permissoes
            )

            if submenus_filtrados:
                item_filtrado = dict(item)
                item_filtrado["submenu"] = submenus_filtrados
                menus_filtrados.append(item_filtrado)

            elif (
                item.get("endpoint")
                and item.get("codigo") in permissoes
            ):
                item_filtrado = dict(item)
                item_filtrado["submenu"] = []
                menus_filtrados.append(item_filtrado)

            continue

        codigo = item.get("codigo")

        if (
            codigo in permissoes
            and (
                item.get("endpoint")
                or item.get("acao") == "modal"
            )
        ):
            menus_filtrados.append(item)

    return menus_filtrados


def primeiro_endpoint_permitido(menus, permissoes=None):
    if permissoes is None:
        permissoes = obter_permissoes_paginas()

    if "*" in permissoes:
        return None

    for item in menus:
        codigo = item.get("codigo")

        if item.get("submenu"):
            endpoint = primeiro_endpoint_permitido(
                item["submenu"],
                permissoes
            )

            if endpoint:
                return endpoint

        elif codigo in permissoes and item.get("endpoint"):
            return item["endpoint"]

    return None
