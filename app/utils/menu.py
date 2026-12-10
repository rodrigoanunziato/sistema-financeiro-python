
MENU_SISTEMA = [
    {
        "codigo": "dashboard",
        "nome": "Dashboard",
        "icone": "bi bi-speedometer2",
        "endpoint": "painel.index",
        "permissao": "painel.visualizar",
    },
    {
        "codigo": "usuarios",
        "nome": "Usuários",
        "icone": "bi bi-people",
        "endpoint": "usuarios.index",
        "submenu": []
    },
    {
        "codigo": "cadastros",
        "nome": "Cadastros",
        "icone": "bi bi-folder2-open",
        "endpoint": "cadastros",
        "submenu": [
            {
                "codigo": "cargos",
                "nome": "Cargos",
                "icone": "bi bi-briefcase",
                "endpoint": "cargos.index",
            },
            {
                "codigo": "SubMenu 2",
                "nome": "Permissões",
                "icone": "bi bi-shield-lock",
                "endpoint": None,
            },
        ],
    },
    {
        "codigo": "relatorios",
        "nome": "Relatórios",
        "icone": "bi bi-file-earmark-bar-graph",
        "endpoint": None,
        "permissao": "relatorios.visualizar",
    },
    {
        "codigo": "configuracoes",
        "nome": "Configurações",
        "icone": "bi bi-gear",
        "acao": "modal",
        "modal": "modalConfiguracoes",
        "permissao": "configuracoes.visualizar",
    },
]
