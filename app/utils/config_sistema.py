from app.database.conexao import conectar
from config import NOME_SISTEMA, EMAIL_SISTEMA, COR_PRIMARIA, COR_SECUNDARIA


def get_config_sistema():
    config_padrao = {
        'nome_sistema': NOME_SISTEMA,
        'email_sistema': EMAIL_SISTEMA,
        'telefone_sistema': '',
        'endereco_sistema': '',
        'logo': '',
        'icone': '',
        'cor_primaria': COR_PRIMARIA,
        'cor_secundaria': COR_SECUNDARIA
    }
    

    try:
        conexao = conectar()
        cursor = conexao.cursor(dictionary=True)

        cursor.execute("SELECT * FROM config LIMIT 1")

        config_db = cursor.fetchone()

        cursor.close()
        conexao.close()

        if config_db:
            return config_db
        
        return config_padrao
        
    except Exception:
        return config_padrao