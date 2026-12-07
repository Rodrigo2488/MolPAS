from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMessageBox, QTreeWidgetItem
from menubar.dock_menu.ligand_prep_ui import JanelaPreparacaoLigantes
from menubar.dock_menu.ligand_prep_worker import WorkerMeeko, HAS_RDKIT, HAS_MEEKO
from menubar.edit_menu.edit_estrutura import _processar_textos_pdb_em_lote
from viewer.workspace_utils import extrair_ligantes_da_arvore


def iniciar_preparacao_ligantes(window):
    if not HAS_RDKIT or not HAS_MEEKO:
        QMessageBox.critical(
            window, "Missing Dependencies",
            "To prepare ligands, you need to install RDKit and Meeko.\n\n"
            "Run in your terminal:\npip install rdkit meeko"
        )
        return

    aba_atual = window.central_tabs.currentWidget()
    if not aba_atual or not hasattr(aba_atual, 'arvore_lateral'):
        QMessageBox.warning(window, "Error", "No workspace active.")
        return

    arvore = aba_atual.arvore_lateral
    ligantes = extrair_ligantes_da_arvore(arvore)

    if not ligantes:
        QMessageBox.warning(
            window, "Error",
            "No ligands found in the workspace.\nPlease load a ligand (SDF, MOL, PDB) to prepare."
        )
        return

    def ao_clicar_preparar(janela):
        parametros = janela.obter_parametros()
        janela.worker = WorkerMeeko(aba_atual, parametros)

        janela.worker.sinal_log.connect(janela.adicionar_log)
        janela.worker.sinal_progresso.connect(janela.atualizar_progresso)

        def ao_dar_erro(msg):
            janela.adicionar_log("FATAL ERROR:", "#d32f2f")
            janela.adicionar_log(msg, "#d32f2f")
            janela.fase_atual = "CANCELAR"
            janela.gerenciar_clique()

        janela.worker.sinal_erro.connect(ao_dar_erro)

        def ao_terminar(resultados):
            janela.resultados_finais = resultados
            janela.finalizar_sucesso()
            janela.btn_acao.clicked.disconnect()
            janela.btn_acao.clicked.connect(lambda: exportar_para_workspace(janela, resultados, window))

        janela.worker.sinal_concluido.connect(ao_terminar)
        janela.worker.start()

    janela = JanelaPreparacaoLigantes(ligantes, callback_calculo=ao_clicar_preparar, parent=window)
    janela.exec()


class RegistroLigantePreparado:
    def __init__(self, nome, conteudo_pdbqt, mol, id=0):
        from rdkit import Chem
        self.id = id
        self.nome = nome
        self.formato = 'sdf'
        try:
            self.conteudo = Chem.MolToMolBlock(mol) if mol else ""
        except Exception:
            self.conteudo = ""
        self.pdbqt_payload = conteudo_pdbqt
        self.mol_rdkit_preparada = mol
        self.is_prepared = True
        self.tipo = 'LIGANTE'
        self.num_modelos = 1
        self.caminho = None
        self.metadados = {}
        try:
            if mol:
                self.metadados['smiles'] = Chem.MolToSmiles(mol)
        except Exception:
            pass


def exportar_para_workspace(janela, resultados, window):
    aba_atual = window.central_tabs.currentWidget()
    if not aba_atual or not hasattr(aba_atual, 'registros'):
        janela.accept()
        return

    nomes_sucesso = []
    for res in resultados:
        nome_original = res['nome_original']
        texto_pdbqt = res['pdbqt']
        mol_rdkit = res['mol_rdkit']

        nome_seguro = nome_original
        if nome_seguro.lower().endswith(('.sdf', '.mol', '.mol2', '.pdb', '.pdbqt')):
            nome_seguro = nome_seguro.rsplit('.', 1)[0]
        if nome_seguro.endswith("_Prep"):
            nome_seguro = nome_seguro[:-5]

        nomes_sucesso.append(nome_seguro)

        bloco_sdf = ""
        if mol_rdkit:
            try:
                from rdkit import Chem
                bloco_sdf = Chem.MolToMolBlock(mol_rdkit)
            except Exception:
                pass

        encontrou = False
        for reg in aba_atual.registros:
            if reg.nome == nome_seguro or f"{reg.nome}.{reg.formato}" == nome_original or reg.nome == nome_original or reg.nome == f"{nome_seguro}_Prep":
                reg.formato = 'sdf'
                if bloco_sdf:
                    reg.conteudo = bloco_sdf
                reg.pdbqt_payload = texto_pdbqt
                reg.mol_rdkit_preparada = mol_rdkit
                reg.nome = nome_seguro
                reg.is_prepared = True
                reg.tipo = 'LIGANTE'
                encontrou = True
                if reg not in aba_atual.registros:
                    aba_atual.registros.append(reg)
                break

        if not encontrou:
            novo_registro = RegistroLigantePreparado(nome_seguro, texto_pdbqt, mol_rdkit, id=len(aba_atual.registros))
            aba_atual.registros.append(novo_registro)

    janela.accept()

    cavidades_salvas = (
        getattr(getattr(aba_atual, 'arvore_lateral', None), 'cavidades_p2rank', None)
        or getattr(aba_atual, 'cavidades_p2rank', None)
    )

    def atualizar_e_limpar_tela():
        itens_remover = [QTreeWidgetItem([n]) for n in nomes_sucesso]
        for idx, reg in enumerate(aba_atual.registros):
            if getattr(reg, 'is_prepared', False) or getattr(reg, 'is_receptor_prepared', False):
                continue
            if reg.formato in ['pdb', 'pdbqt', 'cif', 'mmcif']:
                _processar_textos_pdb_em_lote(itens_remover, aba_atual, idx)

        for i in range(len(aba_atual.registros) - 1, -1, -1):
            reg = aba_atual.registros[i]
            conteudo_str = getattr(reg, 'conteudo', '')
            tem_atomos = any(l.startswith(("ATOM", "HETATM")) for l in conteudo_str.splitlines())
            if not tem_atomos and not getattr(reg, 'is_prepared', False):
                del aba_atual.registros[i]
                continue
            if reg.formato not in ['pdb', 'pdbqt', 'cif', 'mmcif']:
                if not getattr(reg, 'is_prepared', False) and reg.nome not in nomes_sucesso:
                    del aba_atual.registros[i]

        for novo_id, reg in enumerate(aba_atual.registros):
            reg.id = novo_id

        if hasattr(aba_atual, 'recarregar_estrutura'):
            aba_atual.recarregar_estrutura()
        elif hasattr(aba_atual, 'inserir_moleculas'):
            aba_atual.inserir_moleculas([])
        elif hasattr(aba_atual, 'arvore_lateral') and hasattr(aba_atual.arvore_lateral, 'atualizar_arvore'):
            aba_atual.arvore_lateral.atualizar_arvore()

        if cavidades_salvas and hasattr(aba_atual, 'arvore_lateral'):
            if hasattr(aba_atual.arvore_lateral, 'adicionar_cavidades'):
                aba_atual.arvore_lateral.adicionar_cavidades(cavidades_salvas)

    QTimer.singleShot(100, atualizar_e_limpar_tela)
