from flask import Flask
from flask_bcrypt import Bcrypt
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

    from app.routes.painel.usuarios import usuarios
    app.register_blueprint(usuarios)

    @app.context_processor
    def inject_menu_sistema():
        return dict(menu_sistema=MENU_SISTEMA)

    criar_admin_padrao()
    criar_config_padrao()

    @app.context_processor
    def inject_config_sistema():
        config_sistema = get_config_sistema()
        return dict(config_sistema=config_sistema)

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

