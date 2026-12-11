import os
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QApplication
from PyQt6.QtCore import Qt
from menubar.file_menu.registro import RegistroMolecula, sanitizar_nome
from menubar.file_menu.libraries import bibliotecas
from menubar.file_menu.open_dialog import DialogoSelecaoComplexo, DialogoSelecaoBiblioteca

# Inspeciona cadeias, ligantes e aguas dentro de um arquivo PDB
def _inspecionar_pdb(conteudo):
    cadeias, ligantes, qtd_aguas = set(), set(), 0
    for l in conteudo.splitlines():
        if l.startswith("ATOM") and len(l) >= 22:
            cadeias.add(l[21].strip() or "A")
        elif l.startswith("HETATM") and len(l) >= 26:
            resn = l[17:20].strip()
            if resn in ["HOH", "WAT"]:
                qtd_aguas += 1
            else:
                ligantes.add(f"{resn} ({l[22:26].strip()})")
    return {"cadeias": cadeias, "ligantes": ligantes, "qtd_aguas": qtd_aguas}

# Filtra o conteudo bruto PDB com base na selecao confirmada
def _filtrar_pdb(conteudo, selecao):
    linhas_novas = []
    for l in conteudo.splitlines():
        if l.startswith("ATOM") and len(l) >= 22:
            cad = l[21].strip() or "A"
            if cad in selecao.get("cadeias", set()):
                linhas_novas.append(l)
        elif l.startswith("HETATM") and len(l) >= 26:
            resn = l[17:20].strip()
            if resn in ["HOH", "WAT"]:
                if selecao.get("aguas", False):
                    linhas_novas.append(l)
            else:
                chave_lig = f"{resn} ({l[22:26].strip()})"
                if chave_lig in selecao.get("ligantes", set()) or resn in selecao.get("ligantes", set()):
                    linhas_novas.append(l)
        elif l.startswith("CONECT") or not l.startswith(("ATOM", "HETATM")):
            linhas_novas.append(l)
    return "\n".join(linhas_novas)

# Abre qualquer formato molecular de forma unificada e inteligente
def open_file(window, window_name="Open Molecular Structure(s)", caminho_direto=None, start_id=0, destino_padrao="new"):
    if caminho_direto:
        caminhos = [caminho_direto]
    else:
        suporta_mpas = hasattr(window, "protein_view") and destino_padrao != "current"
        if suporta_mpas:
            filtros = (
                "All Supported Files (*.pdb *.pdbqt *.cif *.mmcif *.sdf *.mol *.mol2 *.csv *.mpas);;"
                "MolPAS Project (*.mpas);;"
                "Protein Format (*.pdb *.pdbqt *.cif *.mmcif);;"
                "Ligand / Library Format (*.sdf *.mol *.mol2 *.csv);;"
                "All Files (*)"
            )
        else:
            filtros = (
                "All Supported Files (*.pdb *.pdbqt *.cif *.mmcif *.sdf *.mol *.mol2 *.csv);;"
                "Protein Format (*.pdb *.pdbqt *.cif *.mmcif);;"
                "Ligand / Library Format (*.sdf *.mol *.mol2 *.csv);;"
                "All Files (*)"
            )
        caminhos, _ = QFileDialog.getOpenFileNames(window, window_name, "", filtros)

    moleculas_catalogadas = []
    aba_atual = window.central_tabs.currentWidget() if (hasattr(window, 'central_tabs') and window.central_tabs.count() > 0) else None
    from viewer.view import Molecule3DViewer
    tem_workspace = isinstance(aba_atual, Molecule3DViewer)
    destino_escolhido = destino_padrao if (destino_padrao == "current" and tem_workspace) else "new"
    if not caminhos:
        return moleculas_catalogadas, destino_escolhido

    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        for caminho in caminhos:
            nome_molecula = os.path.basename(caminho)
            nome_puro, extensao = os.path.splitext(nome_molecula)
            nome_seguro = sanitizar_nome(nome_puro)
            formato_limpo = extensao.replace('.', '').lower()

            try:
                # 0. Projetos dedicados do MolPAS (.mpas)
                if formato_limpo == 'mpas':
                    QApplication.restoreOverrideCursor()
                    if hasattr(window, "protein_view"):
                        from menubar.file_menu.open_mpas import abrir_mpas
                        abrir_mpas(window, caminho)
                    else:
                        QMessageBox.warning(window, "Invalid Format", f"'{nome_molecula}' cannot be imported here. Use File -> Open.")
                    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
                    continue

                # 1. Tratamento para bibliotecas e ligantes multiplos (SDF / CSV)
                if formato_limpo in ('sdf', 'csv'):
                    reg_temp = RegistroMolecula(id=-1, nome=nome_seguro, formato=formato_limpo, caminho=caminho, conteudo='', biblioteca=True)
                    compostos = bibliotecas(reg_temp)
                    if not compostos:
                        QMessageBox.warning(window, "Empty or invalid file", f"No valid molecules were found in {nome_molecula}.")
                        continue

                    if len(compostos) > 1 or formato_limpo == 'csv':
                        QApplication.restoreOverrideCursor()
                        dlg = DialogoSelecaoBiblioteca(nome_molecula, compostos, tem_workspace_ativo=tem_workspace, destino_padrao=destino_padrao, parent=window)
                        if dlg.exec() and dlg.compostos_selecionados:
                            destino_escolhido = dlg.destino
                            if destino_escolhido == "current" and tem_workspace:
                                start_id = len(aba_atual.arvore_lateral.registros)
                            for mol in dlg.compostos_selecionados:
                                mol.id = start_id + len(moleculas_catalogadas)
                                moleculas_catalogadas.append(mol)
                        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
                    else:
                        compostos[0].id = start_id + len(moleculas_catalogadas)
                        compostos[0].nome = nome_seguro
                        moleculas_catalogadas.append(compostos[0])

                # 2. Tratamento para complexos macromoleculares (PDB / CIF)
                elif formato_limpo in ('pdb', 'pdbqt', 'cif', 'mmcif'):
                    with open(caminho, 'r', encoding='utf-8', errors='replace') as arquivo:
                        conteudo = arquivo.read()

                    entidades = _inspecionar_pdb(conteudo)
                    eh_complexo = (bool(entidades["cadeias"]) and (bool(entidades["ligantes"]) or entidades["qtd_aguas"] > 0))

                    if eh_complexo:
                        QApplication.restoreOverrideCursor()
                        dlg = DialogoSelecaoComplexo(nome_molecula, entidades, tem_workspace_ativo=tem_workspace, destino_padrao=destino_padrao, parent=window)
                        if dlg.exec():
                            destino_escolhido = dlg.destino
                            if destino_escolhido == "current" and tem_workspace:
                                start_id = len(aba_atual.arvore_lateral.registros)
                            conteudo = _filtrar_pdb(conteudo, dlg.selecao)
                            reg = RegistroMolecula(
                                id=start_id + len(moleculas_catalogadas),
                                nome=nome_seguro,
                                formato=formato_limpo,
                                caminho=caminho,
                                conteudo=conteudo,
                                num_modelos=1
                            )
                            moleculas_catalogadas.append(reg)
                        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
                    else:
                        reg = RegistroMolecula(
                            id=start_id + len(moleculas_catalogadas),
                            nome=nome_seguro,
                            formato=formato_limpo,
                            caminho=caminho,
                            conteudo=conteudo,
                            num_modelos=1
                        )
                        moleculas_catalogadas.append(reg)

                # 3. Tratamento para ligantes individuais simples (MOL / MOL2)
                else:
                    linhas_l = []
                    with open(caminho, 'r', encoding='utf-8', errors='replace') as arquivo:
                        if formato_limpo == 'mol2':
                            contador = 0
                            for l in arquivo:
                                if l.startswith("@<TRIPOS>MOLECULE"):
                                    contador += 1
                                    if contador == 2: break
                                linhas_l.append(l)
                            conteudo = "".join(linhas_l)
                        else:
                            conteudo = arquivo.read()

                    reg = RegistroMolecula(
                        id=start_id + len(moleculas_catalogadas),
                        nome=nome_seguro,
                        formato=formato_limpo,
                        caminho=caminho,
                        conteudo=conteudo,
                        num_modelos=1
                    )
                    moleculas_catalogadas.append(reg)

            except Exception as e:
                print(f"[Erro] Falha ao ler {nome_molecula}: {e}")
                QMessageBox.warning(window, "Error reading file", f"Could not read {nome_molecula}.")

    finally:
        QApplication.restoreOverrideCursor()

    return moleculas_catalogadas, destino_escolhido

# Insere moleculas na aba 3D ativa ou cria uma nova aba de visualizacao
def despachar_moleculas(window, moleculas, destino="new"):
    if not moleculas:
        return
    from viewer.view import Molecule3DViewer
    from menubar.file_menu.recentes import adicionar_recente
    aba_atual = window.central_tabs.currentWidget() if (hasattr(window, "central_tabs") and window.central_tabs.count() > 0) else None
    if destino == "current" and isinstance(aba_atual, Molecule3DViewer):
        arvore = getattr(aba_atual, "arvore_lateral", None)
        if arvore:
            arvore.blockSignals(True)
        aba_atual.inserir_moleculas(moleculas)
        if arvore:
            arvore.blockSignals(False)
    else:
        if len(moleculas) == 1:
            nome_aba = moleculas[0].nome
        elif all(getattr(m, "categoria", "") == "Ligands" for m in moleculas):
            nome_aba = f"Library ({len(moleculas)})"
        else:
            nome_aba = f"Complex ({len(moleculas)})"
        window.protein_view(nome_aba, Molecule3DViewer(moleculas))
    for mol in moleculas:
        if getattr(mol, "caminho", None):
            adicionar_recente(window, mol.caminho)
