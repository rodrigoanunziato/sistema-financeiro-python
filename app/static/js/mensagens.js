
(function () {
    "use strict";

    // =========================================
    // VERIFICAR SE O SWEETALERT2 FOI CARREGADO
    // =========================================

    if (typeof Swal === "undefined") {
        console.error(
            "SweetAlert2 não foi carregado. Verifique o base.html."
        );
        return;
    }

    // =========================================
    // CONTROLE DO CARREGAMENTO
    // =========================================

    let carregamentoAtivo = false;

    // =========================================
    // MENSAGENS PADRÃO DO SISTEMA
    // =========================================

    window.Mensagens = {

        // =====================================
        // MENSAGEM DE SUCESSO
        // =====================================

        sucesso: function (
            mensagem = "Operação realizada com sucesso!",
            titulo = "Sucesso!"
        ) {
            carregamentoAtivo = false;

            return Swal.fire({
                icon: "success",
                title: titulo,
                text: mensagem,
                showConfirmButton: false,
                timer: 1000,
                timerProgressBar: true
            });
        },

        // =====================================
        // MENSAGEM DE ERRO
        // =====================================

        erro: function (
            mensagem = "Ocorreu um erro inesperado.",
            titulo = "Erro!"
        ) {
            carregamentoAtivo = false;

            return Swal.fire({
                icon: "error",
                title: titulo,
                text: mensagem,
                confirmButtonText: "Entendi",
                confirmButtonColor: "#dc3545",
                allowOutsideClick: false,
                allowEscapeKey: true,
                showConfirmButton: true
            });
        },

        // =====================================
        // MENSAGEM DE AVISO
        // =====================================

        aviso: function (
            mensagem = "Verifique as informações.",
            titulo = "Atenção!"
        ) {
            carregamentoAtivo = false;

            return Swal.fire({
                icon: "warning",
                title: titulo,
                text: mensagem,
                confirmButtonText: "Entendi",
                confirmButtonColor: "#ffc107",
                allowOutsideClick: false,
                allowEscapeKey: true,
                showConfirmButton: true
            });
        },

        // =====================================
        // MENSAGEM INFORMATIVA
        // =====================================

        info: function (
            mensagem = "Confira as informações.",
            titulo = "Informação"
        ) {
            carregamentoAtivo = false;

            return Swal.fire({
                icon: "info",
                title: titulo,
                text: mensagem,
                confirmButtonText: "OK",
                confirmButtonColor: "#0d6efd",
                allowOutsideClick: true,
                allowEscapeKey: true,
                showConfirmButton: true
            });
        },

        // =====================================
        // CONFIRMAÇÃO
        // =====================================

        confirmar: function (
            mensagem = "Deseja realmente continuar?",
            titulo = "Confirme a operação"
        ) {
            carregamentoAtivo = false;

            return Swal.fire({
                icon: "question",
                title: titulo,
                text: mensagem,
                showCancelButton: true,
                confirmButtonText: "Sim, continuar",
                cancelButtonText: "Cancelar",
                confirmButtonColor: "#0d6efd",
                cancelButtonColor: "#6c757d",
                reverseButtons: true,
                focusCancel: true,
                allowOutsideClick: false
            }).then(function (resultado) {
                return resultado.isConfirmed;
            });
        },

        // =====================================
        // EXIBIR LOADING
        // =====================================

        carregar: function (
            mensagem = "Aguarde enquanto processamos sua solicitação..."
        ) {
            carregamentoAtivo = true;

            return Swal.fire({
                title: "Processando...",
                text: mensagem,
                allowOutsideClick: false,
                allowEscapeKey: false,
                showConfirmButton: false,

                didOpen: function () {
                    Swal.showLoading();
                }
            });
        },

        // =====================================
        // FECHAR LOADING
        // =====================================

        fecharCarregamento: function () {
            if (!carregamentoAtivo) {
                return;
            }

            carregamentoAtivo = false;
            Swal.close();
        }
    };

})();
