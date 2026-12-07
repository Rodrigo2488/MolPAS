import copy
from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMessageBox
from viewer.view import Simple3DViewer
from viewer.workspace_utils import extrair_proteinas_da_arvore
from menubar.dock_menu.protein_process import WorkerProteinPrep
from menubar.dock_menu.protein_prep_ui import JanelaPreparacaoProteina

def iniciar_preparacao_proteina(window):
    aba_atual = window.central_tabs.currentWidget()
    if not aba_atual or not hasattr(aba_atual, 'arvore_lateral'):
        QMessageBox.warning(window, "Error", "No workspace active.")
        return

    proteinas = extrair_proteinas_da_arvore(aba_atual.arvore_lateral)
    if not proteinas:
        QMessageBox.warning(window, "Error", "No protein found in the workspace.\nPlease load a PDB file to prepare.")
        return

    proteina_alvo = proteinas[0]

    def ao_clicar_preparar(janela):
        parametros = janela.obter_parametros()
        janela.worker = WorkerProteinPrep(proteina_alvo, parametros)
        janela.worker.sinal_log.connect(janela.adicionar_log)
        janela.worker.sinal_progresso.connect(janela.atualizar_progresso)

        def ao_dar_erro(msg):
            janela.adicionar_log("FATAL ERROR:", "#d32f2f")
            janela.adicionar_log(msg, "#d32f2f")
            janela.fase_atual = "CANCELAR"
            janela.gerenciar_clique()

        janela.worker.sinal_erro.connect(ao_dar_erro)

        def ao_terminar(resultados):
            janela.finalizar_sucesso()

            class DummyRecord:
                def __init__(self, cont, form):
                    self.conteudo = cont
                    self.formato = form

            registro_limpo = DummyRecord(resultados['pdbqt_payload'], "pdbqt")
            janela.viewer_3d.page().runJavaScript("visualizador.clear();")
            janela.viewer_3d.carregar_moleculas([registro_limpo])
            janela.viewer_3d.page().runJavaScript("""
                setTimeout(() => {
                    visualizador.setStyle({}, {cartoon: {color: 'spectrum'}});
                    visualizador.zoomTo();
                    visualizador.render();
                }, 300);
            """)

            try:
                janela.btn_acao.clicked.disconnect()
            except TypeError:
                pass
            janela.btn_acao.clicked.connect(lambda: exportar_proteina_workspace(janela, resultados, aba_atual))

        janela.worker.sinal_concluido.connect(ao_terminar)
        janela.worker.start()

    janela = JanelaPreparacaoProteina(proteina_alvo, callback_calculo=ao_clicar_preparar, parent=window)

    visualizador = Simple3DViewer()
    janela.set_3d_viewer(visualizador)
    visualizador.carregar_moleculas([proteina_alvo])
    visualizador.page().runJavaScript("""
        setTimeout(() => {
            visualizador.setStyle({}, {cartoon: {color: 'spectrum'}});
            visualizador.render();
        }, 300);
    """)

    janela.exec()
    try:
        visualizador.setPage(None)
        visualizador.deleteLater()
    except Exception:
        pass

def exportar_proteina_workspace(janela, resultados, aba_atual):
    nome_alvo = resultados['nome_original']
    registro_original = None
    if hasattr(aba_atual, 'registros'):
        for reg in aba_atual.registros:
            if reg.nome == nome_alvo or f"{reg.nome}.{reg.formato}" == nome_alvo:
                registro_original = reg
                break

    if registro_original:
        novo_registro = copy.copy(registro_original)
        novo_registro.id = len(aba_atual.registros)
        novo_registro.nome = registro_original.nome
        novo_registro.formato = "pdbqt"
        novo_registro.conteudo = resultados['pdbqt_payload']
        novo_registro.pdbqt_payload = resultados['pdbqt_payload']
        novo_registro.repaired_pdb = resultados.get('repaired_pdb', '')
        novo_registro.is_receptor_prepared = True

        cavidades_salvas = (
            getattr(getattr(aba_atual, 'arvore_lateral', None), 'cavidades_p2rank', None)
            or getattr(aba_atual, 'cavidades_p2rank', None)
        )

        janela.accept()

        def atualizar_e_limpar_tela():
            cofatores_mantidos = set(resultados.get('cofatores_mantidos', []))

            linhas_preservadas = []
            for linha in registro_original.conteudo.splitlines():
                if linha.startswith("ATOM"):
                    continue
                if linha.startswith("HETATM") and len(linha) >= 26:
                    resn = linha[17:20].strip()
                    if resn in ["HOH", "WAT", "H2O", "DOD"]:
                        continue
                    c = linha[21].strip() or "A"
                    r = linha[22:26].strip()
                    if (c, resn, r) in cofatores_mantidos:
                        continue
                linhas_preservadas.append(linha)

            sobraram_hetatms = any(l.startswith("HETATM") for l in linhas_preservadas)
            idx_velho = aba_atual.registros.index(registro_original)

            novo_registro.id = idx_velho
            aba_atual.registros[idx_velho] = novo_registro

            if sobraram_hetatms:
                reg_sobras = copy.copy(registro_original)
                reg_sobras.id = len(aba_atual.registros)
                reg_sobras.nome = f"{registro_original.nome}_Ligands"
                reg_sobras.conteudo = "\n".join(linhas_preservadas) + "\n"
                reg_sobras.formato = "pdb"
                reg_sobras.is_receptor_prepared = False
                aba_atual.registros.append(reg_sobras)

            for novo_id, reg in enumerate(aba_atual.registros):
                reg.id = novo_id

            if hasattr(aba_atual, 'recarregar_estrutura'):
                aba_atual.recarregar_estrutura()
            elif hasattr(aba_atual, 'inserir_moleculas'):
                aba_atual.inserir_moleculas([])

            if cavidades_salvas and hasattr(aba_atual, 'arvore_lateral'):
                if hasattr(aba_atual.arvore_lateral, 'adicionar_cavidades'):
                    aba_atual.arvore_lateral.adicionar_cavidades(cavidades_salvas)

        QTimer.singleShot(100, atualizar_e_limpar_tela)
    else:
        janela.accept()
