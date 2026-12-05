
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
        "codigo": "menu_submenu",
        "nome": "Menu Submenu",
        "icone": "bi bi-people",
        "endpoint": "usuarios.index",
        "submenu": [
            {
                "codigo": "SubMenu 1",
                "nome": "Listar usuários",
                "icone": "bi bi-person-lines-fill",
                "endpoint": None,
                "permissao": "usuarios.visualizar",
            },
            {
                "codigo": "SubMenu 2",
                "nome": "Permissões",
                "icone": "bi bi-shield-lock",
                "endpoint": None,
                "permissao": "usuarios.permissoes",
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
