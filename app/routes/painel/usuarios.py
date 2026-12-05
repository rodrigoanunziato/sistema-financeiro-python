
from flask import Blueprint, render_template, session
from app.utils.auth import login_required
from app.database.conexao import conectar


usuarios = Blueprint("usuarios", __name__)



@usuarios.route("/usuarios")
@login_required
def index():
    nome = session.get("usuario_nome")
    nivel = session.get("usuario_nivel")
    foto_usuario = session.get("usuario_foto")
    usuario_id = session.get("usuario_id")

    conexao = conectar()
    cursor = None

    try:
        cursor = conexao.cursor(dictionary=True)

        # Recupera os dados do usuário logado
        cursor.execute(
            "SELECT * FROM usuarios WHERE id = %s",
            (usuario_id,)
        )
        usuario = cursor.fetchone()

        # Recupera todos os usuários para a tabela
        cursor.execute("""
            SELECT
                id,
                nome,
                email,
                cpf,
                telefone,
                nivel,
                ativo,
                data_cadastro
            FROM usuarios
            ORDER BY id DESC
        """)

        lista_usuarios = cursor.fetchall()

    finally:
        if cursor:
            cursor.close()

        conexao.close()

    return render_template(
        "painel/usuarios.html",
        nome=nome,
        nivel=nivel,
        foto_usuario=foto_usuario,
        usuario=usuario,
        lista_usuarios=lista_usuarios
    )
