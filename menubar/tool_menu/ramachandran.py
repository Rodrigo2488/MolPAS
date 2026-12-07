from PyQt6.QtWidgets import QMessageBox
from menubar.view_menu.interactions_parser import obter_aba_atual, extrair_texto_pdb_da_aba
from menubar.tool_menu.ramachandran_calc import extrair_angulos_diedros_pdb
from menubar.tool_menu.ramachandran_ui import RamachandranTab

# Ponto de entrada para abrir a analise de Ramachandran na aba central
def iniciar_ramachandran(window):
    aba = obter_aba_atual(window)
    if not aba:
        QMessageBox.warning(window, "Aviso", "Nenhum workspace ativo encontrado.")
        return

    conteudo_pdb, nome_proteina = extrair_texto_pdb_da_aba(aba)
    if not conteudo_pdb:
        QMessageBox.warning(window, "Aviso", "Nenhuma estrutura de proteina (PDB) encontrada no workspace ativo.")
        return

    residuos = extrair_angulos_diedros_pdb(conteudo_pdb)
    if not residuos:
        QMessageBox.information(
            window,
            "Informacao",
            "Nenhum residuo peptidico valido (N-CA-C continuo) encontrado para plotagem de Ramachandran."
        )
        return

    nome_aba = nome_proteina or "Protein"
    aba_rama = RamachandranTab(residuos, nome_aba, parent=window)
    window.protein_view(f"Ramachandran - {nome_aba}", aba_rama)
