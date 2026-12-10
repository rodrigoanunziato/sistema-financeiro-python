document.addEventListener("DOMContentLoaded", function () {


    // =====================================================
    // 1. MENU LATERAL (SIDEBAR)
    // =====================================================

    const sidebarToggle = document.getElementById("sidebarToggle");
    const sidebar = document.getElementById("sidebar");

    function atualizarEstadoMenu() {
        if (!sidebar || !sidebarToggle) return;

        const mobile = window.innerWidth <= 768;

        // Remove os estados anteriores para evitar conflitos
        document.body.classList.remove(
            "sidebar-open",
            "sidebar-collapsed"
        );

        if (mobile) {
            // No celular, o menu começa fechado
            sidebarToggle.setAttribute("aria-expanded", "false");
            sidebarToggle.setAttribute("aria-label", "Abrir menu");
        } else {
            // No desktop, o menu começa expandido
            sidebarToggle.setAttribute("aria-expanded", "true");
            sidebarToggle.setAttribute("aria-label", "Fechar menu");
        }
    }

    if (sidebarToggle && sidebar) {

        sidebarToggle.addEventListener("click", function () {
            const mobile = window.innerWidth <= 768;

            if (mobile) {
                // Celular: abre ou fecha o menu abaixo da barra superior
                document.body.classList.toggle("sidebar-open");

                const aberto = document.body.classList.contains(
                    "sidebar-open"
                );

                sidebarToggle.setAttribute(
                    "aria-expanded",
                    String(aberto)
                );

                sidebarToggle.setAttribute(
                    "aria-label",
                    aberto ? "Fechar menu" : "Abrir menu"
                );

            } else {
                // Desktop: recolhe ou expande o menu lateral
                document.body.classList.toggle("sidebar-collapsed");

                const aberto = !document.body.classList.contains(
                    "sidebar-collapsed"
                );

                sidebarToggle.setAttribute(
                    "aria-expanded",
                    String(aberto)
                );

                sidebarToggle.setAttribute(
                    "aria-label",
                    aberto ? "Fechar menu" : "Abrir menu"
                );
            }
        });

        // Fecha o menu após selecionar uma opção no celular
        document.querySelectorAll(".sidebar-link").forEach(function (link) {
            link.addEventListener("click", function () {
                if (window.innerWidth <= 768) {
                    document.body.classList.remove("sidebar-open");

                    sidebarToggle.setAttribute("aria-expanded", "false");
                    sidebarToggle.setAttribute("aria-label", "Abrir menu");
                }
            });
        });

        // Atualiza o estado quando a tela muda de tamanho
        window.addEventListener("resize", atualizarEstadoMenu);

        // Inicializa o menu de acordo com a largura da tela
        atualizarEstadoMenu();
    }



    // =====================================================
    // 3. ELEMENTOS DO FORMULÁRIO DE PERFIL
    // =====================================================

    const formPerfil = document.getElementById("formPerfil");
    const btnSalvar = document.getElementById("btnSalvarPerfil");
    const previewFoto = document.getElementById("previewFotoPerfil");
    const inputFoto = document.getElementById("fotoPerfil");


    // =====================================================
    // 4. PRÉ-VISUALIZAÇÃO DA FOTO DE PERFIL
    // =====================================================

    if (inputFoto && previewFoto) {
        inputFoto.addEventListener("change", function () {
            const arquivo = inputFoto.files && inputFoto.files[0];

            if (!arquivo) return;

            if (!arquivo.type.startsWith("image/")) {
                mostrarMensagem(
                    "Selecione um arquivo de imagem válido.",
                    "aviso"
                );

                inputFoto.value = "";
                return;
            }

            const leitor = new FileReader();

            leitor.onload = function (evento) {
                previewFoto.src = evento.target.result;
            };

            leitor.onerror = function () {
                mostrarMensagem(
                    "Não foi possível carregar a imagem selecionada.",
                    "erro"
                );
            };

            leitor.readAsDataURL(arquivo);
        });
    }


    // =====================================================
    // 5. SALVAR ALTERAÇÕES DO PERFIL
    // =====================================================

    if (formPerfil) {
        formPerfil.addEventListener("submit", async function (event) {
            event.preventDefault();

            if (btnSalvar && btnSalvar.disabled) {
                return;
            }

            const textoOriginal = btnSalvar
                ? btnSalvar.textContent
                : "Salvar Alterações";

            const formData = new FormData(formPerfil);

            if (btnSalvar) {
                btnSalvar.disabled = true;
                btnSalvar.textContent = "Salvando...";
            }

            mostrarLoading("Salvando dados...");

            try {
                const url = formPerfil.action ||
                    "/painel/salvar-perfil";

                const response = await fetch(url, {
                    method: "POST",
                    body: formData,
                    headers: {
                        "X-Requested-With": "XMLHttpRequest"
                    }
                });

                let data;

                try {
                    data = await response.json();
                } catch {
                    throw new Error(
                        `O servidor retornou uma resposta inválida (HTTP ${response.status}).`
                    );
                }

                if (!response.ok) {
                    throw new Error(
                        data.mensagem ||
                        `Não foi possível salvar o perfil (HTTP ${response.status}).`
                    );
                }

                if (data.status === "sucesso") {
                    mostrarMensagem(
                        data.mensagem || "Perfil atualizado com sucesso!",
                        "sucesso"
                    );

                    // -------------------------------------
                    // ATUALIZAR O NOME NO CABEÇALHO
                    // -------------------------------------

                    if (data.nome) {
                    // Atualiza o nome do cabeçalho.
                    const nomeTopo = document.querySelector(
                        ".user-name, #nomeUsuarioTopo, #nomeUsuario"
                    );

                    if (nomeTopo) {
                        nomeTopo.textContent = data.nome;
                    }

                    // Atualiza outros elementos que exibem o nome.
                    document.querySelectorAll(".nome-usuario").forEach(function (elemento) {
                        elemento.textContent = data.nome;
                    });
                }

                    // -------------------------------------
                    // ATUALIZAR A FOTO DE PERFIL
                    // -------------------------------------

                    if (data.foto_url) {
                        document.querySelectorAll(
                            ".foto-perfil, #fotoPerfilAtual"
                        ).forEach(function (imagem) {
                            imagem.src = data.foto_url;
                        });

                        if (previewFoto) {
                            previewFoto.src = data.foto_url;
                        }
                    }

                    // -------------------------------------
                    // FECHAR O MODAL DE EDIÇÃO
                    // -------------------------------------

                    const modalEl = document.getElementById(
                        "modalEditarPerfil"
                    );

                    if (
                        modalEl &&
                        typeof bootstrap !== "undefined"
                    ) {
                        const modal = bootstrap.Modal.getInstance(modalEl);

                        if (modal) {
                            modal.hide();
                        }
                    }

                    // Recarrega a página somente se solicitado
                    // pela resposta da rota Flask.
                    if (data.recarregar === true) {
                        window.location.reload();
                    }

                } else {
                    mostrarMensagem(
                        data.mensagem ||
                        "Não foi possível atualizar o perfil.",
                        "aviso"
                    );
                }

            } catch (error) {
                console.error("Erro ao salvar o perfil:", error);

                mostrarMensagem(
                    error.message ||
                    "Erro ao salvar os dados do perfil.",
                    "erro"
                );

            } finally {
                if (btnSalvar) {
                    btnSalvar.disabled = false;
                    btnSalvar.textContent = textoOriginal;
                }

                ocultarLoading();
            }
        });
    }


    
   // =====================================================
   // 6. CONSULTA DE CEP — CADASTRO, EDIÇÃO E PERFIL
   // =====================================================

   const camposCep = document.querySelectorAll(
       'input[name="cep"], input#cep, input[data-mask="cep"]'
   );

   camposCep.forEach(function (campoCep) {
       campoCep.addEventListener("blur", async function () {
           const cep = campoCep.value.replace(/\D/g, "");

           if (!cep) return;

           if (cep.length !== 8) {
               mostrarMensagem("Informe um CEP válido.", "aviso");
               return;
           }

           const formulario = campoCep.closest("form") || document;

           function localizarCampo(seletores) {
               return formulario.querySelector(seletores);
           }

           const campoRua = localizarCampo(
               '[name="endereco"], [name="rua"], #rua'
           );

           const campoBairro = localizarCampo(
               '[name="bairro"], #bairro'
           );

           const campoCidade = localizarCampo(
               '[name="cidade"], #cidade'
           );

           const campoEstado = localizarCampo(
               '[name="estado"], #estado'
           );

           try {
               const response = await fetch(
                   `https://viacep.com.br/ws/${cep}/json/`
               );

               if (!response.ok) {
                   throw new Error("Falha na consulta do CEP.");
               }

               const dados = await response.json();

               if (dados.erro) {
                   mostrarMensagem("CEP não encontrado.", "aviso");
                   return;
               }

               if (campoRua) {
                   campoRua.value = dados.logradouro || "";
                   campoRua.dispatchEvent(
                       new Event("input", { bubbles: true })
                   );
               }

               if (campoBairro) {
                   campoBairro.value = dados.bairro || "";
                   campoBairro.dispatchEvent(
                       new Event("input", { bubbles: true })
                   );
               }

               if (campoCidade) {
                   campoCidade.value = dados.localidade || "";
                   campoCidade.dispatchEvent(
                       new Event("input", { bubbles: true })
                   );
               }

               if (campoEstado) {
                   campoEstado.value = dados.uf || "";
                   campoEstado.dispatchEvent(
                       new Event("input", { bubbles: true })
                   );
               }

           } catch (error) {
               console.error("Erro ao consultar CEP:", error);

               mostrarMensagem(
                   "Não foi possível consultar o CEP. Tente novamente.",
                   "erro"
               );
           }
       });
   });



    // =====================================================
    // 7. FORMULÁRIO DE CONFIGURAÇÕES
    // =====================================================

    const formConfiguracoes = document.getElementById(
        "formConfiguracoes"
    );

    if (formConfiguracoes) {
        formConfiguracoes.addEventListener("submit", async function (event) {
            event.preventDefault();

            const botao = formConfiguracoes.querySelector(
                'button[type="submit"]'
            );

            const textoOriginal = botao
                ? botao.textContent
                : "";

            if (botao) {
                botao.disabled = true;
                botao.textContent = "Salvando...";
            }

            try {
                const response = await fetch(
                    formConfiguracoes.action || window.location.href,
                    {
                        method: "POST",
                        body: new FormData(formConfiguracoes),
                        headers: {
                            "X-Requested-With": "XMLHttpRequest"
                        }
                    }
                );

                let data;

                try {
                    data = await response.json();
                } catch {
                    throw new Error(
                        "O servidor retornou uma resposta inválida."
                    );
                }

                if (!response.ok) {
                    throw new Error(
                        data.mensagem ||
                        "Não foi possível salvar as configurações."
                    );
                }

                
                if (data.status === "sucesso") {
                    await mostrarMensagem(
                        data.mensagem || "Configurações salvas com sucesso!",
                        "sucesso"
                    );

                    const modalElemento = document.getElementById(
                        "modalConfiguracoes"
                    );

                    if (modalElemento) {
                        const modalInstancia =
                            bootstrap.Modal.getInstance(modalElemento);

                        if (modalInstancia) {
                            modalInstancia.hide();
                        }
                    }
                } else {
                    mostrarMensagem(
                        data.mensagem ||
                        "Não foi possível salvar as configurações.",
                        "aviso"
                    );
                }


            } catch (error) {
                console.error(
                    "Erro ao salvar configurações:",
                    error
                );

                mostrarMensagem(
                    error.message ||
                    "Erro ao salvar as configurações.",
                    "erro"
                );

            } finally {
                if (botao) {
                    botao.disabled = false;
                    botao.textContent = textoOriginal;
                }
            }
        });
    }


    // =====================================================
    // 8. CONTROLES DE COR
    // =====================================================

    const controlesCor = document.querySelectorAll(
        'input[type="color"][data-color-target]'
    );

    controlesCor.forEach(function (controle) {
        controle.addEventListener("input", function () {
            const seletor = controle.dataset.colorTarget;

            if (!seletor) return;

            const elemento = document.querySelector(seletor);

            if (elemento) {
                elemento.style.backgroundColor = controle.value;
            }
        });
    });


    // =====================================================
    // 9. EXIBIR MENSAGENS
    // =====================================================

    
function mostrarMensagem(mensagem, tipo = "info") {
    if (!window.Mensagens) {
        console.error(
            "Mensagens.js não foi carregado corretamente."
        );
        return;
    }

    const funcoesMensagem = {
        sucesso: "sucesso",
        aviso: "aviso",
        erro: "erro",
        info: "info"
    };

    const nomeFuncao = funcoesMensagem[tipo] || "info";

    window.Mensagens[nomeFuncao](mensagem);
}


    // =====================================================
    // 10. INDICADOR DE CARREGAMENTO
    // =====================================================

    function mostrarLoading(mensagem = "Carregando...") {
        if (!window.Mensagens) {
            console.error(
                "Mensagens.js não foi carregado corretamente."
            );
            return;
        }

        window.Mensagens.carregar(mensagem);
    }

    function ocultarLoading() {
        if (!window.Mensagens) {
            console.error(
                "Mensagens.js não foi carregado corretamente."
            );
            return;
        }

        window.Mensagens.fecharCarregamento();
    }



    // =====================================================
    // MODAL DE CONFIGURAÇÕES — LOGO E ÍCONE
    // =====================================================

    const inputLogo = document.getElementById("logoSistema");
    const inputIcone = document.getElementById("iconeSistema");

    const previewLogo = document.querySelector(
        "#modalConfiguracoes .configuracoes-logo-preview"
    );

    const previewIcone = document.querySelector(
        "#modalConfiguracoes .configuracoes-icone-preview"
    );

    const btnTrocarLogo = document.getElementById("btnTrocarLogo");
    const btnTrocarIcone = document.getElementById("btnTrocarIcone");

    // Abre o seletor de arquivos ao clicar nos botões.
    if (btnTrocarLogo && inputLogo) {
        btnTrocarLogo.addEventListener("click", function () {
            inputLogo.click();
        });
    }

    if (btnTrocarIcone && inputIcone) {
        btnTrocarIcone.addEventListener("click", function () {
            inputIcone.click();
        });
    }

    // Pré-visualização da imagem selecionada.
    function configurarPreviewImagem(input, preview, descricao) {
        if (!input || !preview) return;

        input.addEventListener("change", function () {
            const arquivo = input.files[0];

            if (!arquivo) return;

            if (!arquivo.type.startsWith("image/")) {
                alert("Selecione um arquivo de imagem válido.");
                input.value = "";
                return;
            }

            const leitor = new FileReader();

            leitor.onload = function (evento) {
                preview.src = evento.target.result;
            };

            leitor.onerror = function () {
                alert("Não foi possível carregar a imagem selecionada.");
                input.value = "";
            };

            leitor.readAsDataURL(arquivo);
        });
    }

    configurarPreviewImagem(
        inputLogo,
        previewLogo,
        "logo"
    );

    configurarPreviewImagem(
        inputIcone,
        previewIcone,
        "ícone"
    );
});
