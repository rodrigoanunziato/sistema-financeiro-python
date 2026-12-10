from flask import Flask, session
from flask_bcrypt import Bcrypt
from app.utils.auth import filtrar_menu_permitido, tem_acesso_pagina
from app.database.conexao import conectar
from config import EMAIL_SISTEMA, NOME_SISTEMA, SENHA_PADRAO, COR_PRIMARIA, COR_SECUNDARIA
from app.utils.config_sistema import get_config_sistema
from app.utils.menu import MENU_SISTEMA

bcrypt = Bcrypt()

def create_app():
    app = Flask(__name__)

    app.config['SECRET_KEY'] = 'passar uma chave'

    bcrypt.init_app(app)

    from app.routes.main import main
    app.register_blueprint(main)

    from app.routes.painel.routes import painel
    app.register_blueprint(painel)

    from datetime import timedelta
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)

    from app.routes.painel.usuarios import pagina as usuarios
    app.register_blueprint(usuarios)

    from app.routes.painel.cargos import pagina as cargos
    app.register_blueprint(cargos)

    @app.context_processor
    def inject_menu_sistema():
        return dict(
            menu_sistema=filtrar_menu_permitido(MENU_SISTEMA),
            tem_acesso_pagina=tem_acesso_pagina
        )

    criar_admin_padrao()
    criar_config_padrao()
    criar_cargos_padrao()

    @app.context_processor
    def inject_config_sistema():
        config_sistema = get_config_sistema()
        return dict(config_sistema=config_sistema)

    @app.context_processor
    def inject_usuario():
        usuario = {}
        usuario_id = session.get("usuario_id")

        if not usuario_id:
            return dict(usuario=usuario)

        conexao = None
        cursor = None

        try:
            conexao = conectar()
            cursor = conexao.cursor(dictionary=True)

            cursor.execute(
                """
                SELECT *
                FROM usuarios
                WHERE id = %s
                """,
                (usuario_id,)
            )

            usuario = cursor.fetchone() or {}

        except Exception:
            app.logger.exception(
                "Erro ao carregar os dados do usuário para os templates."
            )

        finally:
            if cursor:
                cursor.close()

            if conexao and conexao.is_connected():
                conexao.close()

        return dict(usuario=usuario)

    return app

def criar_admin_padrao():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM usuarios WHERE nivel = 'Administrador'")
    usuario = cursor.fetchone()

    if not usuario:
        senha_crip = bcrypt.generate_password_hash(SENHA_PADRAO).decode('utf-8')
        cursor.execute("INSERT INTO usuarios SET nome = %s, email = %s, senha = %s,nivel = 'Administrador', ativo = 'Sim', data_cadastro = curDate(), foto = 'sem_foto.webp'", (NOME_SISTEMA, EMAIL_SISTEMA, senha_crip))
        conexao.commit()

    cursor.close()
    conexao.close()


def criar_config_padrao():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM config LIMIT 1")
    config = cursor.fetchone()

    if not config:
        cursor.execute("""
            INSERT INTO config SET
                nome_sistema = %s,
                email_sistema = %s,
                telefone_sistema = '',
                endereco_sistema = '',
                logo = 'logo.webp',
                icone = 'icone.webp',
                cor_primaria = %s,
                cor_secundaria = %s
        """, (
            NOME_SISTEMA,
            EMAIL_SISTEMA,
            COR_PRIMARIA,
            COR_SECUNDARIA
        ))
        conexao.commit()

    cursor.close()
    conexao.close()


def criar_cargos_padrao():
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("SELECT * FROM cargos LIMIT 1")
    cargo = cursor.fetchone()

    if not cargo:
        cursor.execute("INSERT INTO cargos SET nome = 'Administrador' ")
        conexao.commit()
        cursor.execute("INSERT INTO cargos SET nome = 'Comum' ")
        conexao.commit()


    cursor.close()
    conexao.close()

