import os
from rdkit import Chem
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QFileDialog, QMessageBox)

# Função interna que funde proteínas e ligantes em um único PDB
def _gerar_texto_complexo(registros):
    texto_final = ""
    for reg in registros:
        if reg.formato in ['pdb', 'pdbqt']:
            linhas = []
            for linha in reg.conteudo.splitlines():
                if linha.startswith("END"):
                    continue
                    
                if reg.formato == 'pdbqt' and linha.startswith(("ATOM", "HETATM")):
                    nome_atomo = linha[12:16].strip()
                    elem_letras = ''.join([c for c in nome_atomo if c.isalpha()])
                    
                    # Padroniza variações de nomes para o elemento raiz
                    if elem_letras in ["HD", "HA"]: elem_letras = "H"
                    elif elem_letras in ["OA", "OS"]: elem_letras = "O"
                    elif elem_letras in ["NA", "NS", "NX"]: elem_letras = "N"
                    elif elem_letras in ["SA"]: elem_letras = "S"
                    
                    elemento = f"{elem_letras[:2].upper():>2}"
                    
                    # Pega a linha só até a coordenada/ocupância (coluna 66)
                    tronco = linha[:66].ljust(66)
                    # Reconstrói a linha com o Elemento nas colunas 77-78
                    linha = tronco.ljust(76) + f"{elemento:>2}  "
                    
                linhas.append(linha)
            texto_final += "\n".join(linhas) + "\n"
            
        elif reg.formato in ['sdf', 'mol', 'mol2']:
            try:
                from rdkit import Chem
                mol = Chem.MolFromMol2Block(reg.conteudo) if reg.formato == 'mol2' else Chem.MolFromMolBlock(reg.conteudo)
                if mol:
                    pdb_block = Chem.MolToPDBBlock(mol)
                    texto_final += f"REMARK   Ligand: {reg.nome}\n"
                    texto_final += pdb_block + "\n"
            except ImportError:
                print("[Erro] RDKit não encontrado. O ligante não foi fundido no complexo.")
    texto_final += "END\n"
    return texto_final

#Abre a janela para o usuário escolher o nome e local para salvar.
def executar_save_as(window):
    aba_atual = window.central_tabs.currentWidget()
    if not hasattr(aba_atual, 'registros') or not aba_atual.registros:
        return

    registros = aba_atual.registros
    # Define o nome e o formato sugerido
    if len(registros) == 1:
        reg = registros[0]
        nome_sugerido = f"{reg.nome}.{reg.formato}"
        filtros = f"Original Format (*.{reg.formato});;All Files (*)"
    else:
        nome_sugerido = "Complex.pdb"
        filtros = "Protein Databank Complex (*.pdb);;All Files (*)"

    caminho_salvar, _ = QFileDialog.getSaveFileName(
        window, "Save Molecular Structure As...", nome_sugerido, filtros
    )

    if not caminho_salvar:
        return 

    _salvar_no_disco(window, registros, caminho_salvar, mostrar_mensagem=True)

# Salva silenciosamente por cima do arquivo original. Se for um complexo, redireciona para o Save As.
def executar_save(window):
    aba_atual = window.central_tabs.currentWidget()
    if not hasattr(aba_atual, 'registros') or not aba_atual.registros:
        return

    registros = aba_atual.registros
    if len(registros) > 1:
        executar_save_as(window)
        return

    # Se for apenas 1 molécula, pegamos o caminho de onde ela veio
    caminho_original = registros[0].caminho
    # Verificação de segurança: Se o caminho estiver vazio ou for o PDB online
    if not caminho_original or "RCSB Server" in caminho_original:
        executar_save_as(window)
        return
    # Salva silenciosamente por cima
    _salvar_no_disco(window, registros, caminho_original, mostrar_mensagem=False)
    window.statusBar().showMessage(f"Saved: {os.path.basename(caminho_original)}", 3000)

# Escreve a string gerada no arquivo final.
def _salvar_no_disco(window, registros, caminho, mostrar_mensagem=True):
    try:
        if len(registros) == 1:
            texto_final = registros[0].conteudo
        else:
            texto_final = _gerar_texto_complexo(registros)

        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(texto_final)
            
        if mostrar_mensagem:
            QMessageBox.information(window, "Success", f"File saved successfully:\n{os.path.basename(caminho)}")

    except Exception as e:
        QMessageBox.critical(window, "Error", f"Failed to save file:\n{str(e)}")

def exportar_complexo_pdb(aba_complexo, caminho_salvar):
        if not aba_complexo.proteina_atual:
            raise ValueError("No receptor loaded to build the complex.")
            
        proteina_str = aba_complexo.proteina_atual["conteudo"]
        
        # 1. LIMPEZA DA PROTEÍNA
        linhas_prot_limpas = []
        ultimo_serial = 0
        
        for linha in proteina_str.split("\n"):
            # Removemos apenas os terminadores globais que impediriam o append do ligante
            if linha.startswith(("END", "MASTER")):
                continue
                
            # Monitora a numeração original e LIMPA a sujeira do PDBQT
            if linha.startswith(("ATOM", "HETATM")):
                try:
                    serial = int(linha[6:11].strip())
                    if serial > ultimo_serial:
                        ultimo_serial = serial
                except ValueError:
                    pass
                    
                nome_atomo = linha[12:16].strip()
                colunas_13_14 = linha[12:14].strip()
                metais_2_letras = ["FE", "ZN", "MG", "MN", "CA", "CL", "BR", "CU", "NI", "CO", "SE", "NA", "PT"]
                
                if colunas_13_14 in metais_2_letras:
                    elemento = colunas_13_14
                else:
                    letras = ''.join([c for c in nome_atomo if c.isalpha()])
                    elemento = letras[0] if letras else "C"
                
                tronco = linha[:66].ljust(66)
                # Formata a linha garantindo o alinhamento cravado do elemento na coluna 77-78
                linha = tronco.ljust(76) + f"{elemento:>2}  "
                
            linhas_prot_limpas.append(linha)

        while linhas_prot_limpas and (linhas_prot_limpas[-1].startswith("TER") or not linhas_prot_limpas[-1].strip()):
            linhas_prot_limpas.pop()
                    
        conteudo_final = "\n".join(linhas_prot_limpas) + "\nTER\n"
        
        # 2. CAPTURA DA POSE ÚNICA SELECIONADA
        pose_selecionada = None
        for i in range(aba_complexo.tabela_ligantes.rowCount()):
            item = aba_complexo.tabela_ligantes.item(i, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                idx = item.data(Qt.ItemDataRole.UserRole)
                pose_selecionada = aba_complexo.ligantes_atuais[idx]
                break
                
        # 3. NORMALIZAÇÃO RIGOROSA DO LIGANTE
        if pose_selecionada:
            mol_lig = None
            if pose_selecionada.get("formato") == "sdf":
                mol_lig = Chem.MolFromMolBlock(pose_selecionada["conteudo"], sanitize=False)
            else:
                mol_lig = Chem.MolFromPDBBlock(pose_selecionada["conteudo"], sanitize=False)

            linhas_atomos = []
            if mol_lig:
                bloco_lig_pdb = Chem.MolToPDBBlock(mol_lig)
                linhas_atomos = [l for l in bloco_lig_pdb.split("\n") if l.startswith(("ATOM", "HETATM"))]
            else:
                linhas_atomos = [l for l in pose_selecionada["conteudo"].splitlines() if l.startswith(("ATOM", "HETATM"))]

            for linha in linhas_atomos:
                ultimo_serial = (ultimo_serial + 1) % 100000
                nome_atomo = linha[12:16] if len(linha) >= 16 else " C  "
                alt_loc = linha[16:17] if len(linha) > 16 else " "
                x = linha[30:38] if len(linha) >= 38 else "   0.000"
                y = linha[38:46] if len(linha) >= 46 else "   0.000"
                z = linha[46:54] if len(linha) >= 54 else "   0.000"
                occ = linha[54:60] if len(linha) >= 60 else "  1.00"
                temp = linha[60:66] if len(linha) >= 66 else "  0.00"
                elemento = linha[76:78] if len(linha) >= 78 else (nome_atomo.strip()[:2].rjust(2))
                carga = linha[78:80] if len(linha) >= 80 else "  "

                nova_linha = (
                    f"HETATM{ultimo_serial:>5} "
                    f"{nome_atomo:<4}{alt_loc}"
                    f"LIG B   1    "
                    f"{x:>8}{y:>8}{z:>8}"
                    f"{occ:>6}{temp:>6}"
                    f"          "
                    f"{elemento:>2}{carga:>2}"
                )
                conteudo_final += nova_linha.ljust(80)[:80] + "\n"

            if linhas_atomos:
                conteudo_final += "TER\n"
                
        # Fecha o arquivo oficial
        conteudo_final += "END\n"
        
        # Gravação no disco
        with open(caminho_salvar, "w", encoding="utf-8") as f:
            f.write(conteudo_final)