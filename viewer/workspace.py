from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QTreeWidget, QTreeWidgetItem
from viewer.workspace_cav import montar_nos_cavidades, adicionar_cavidades as _adicionar_cavidades

class WorkspaceTree(QTreeWidget):
    def __init__(self, registros, view_widget=None):
        super().__init__()
        self.registros = registros if isinstance(registros, list) else [registros]
        self.view_widget = view_widget
        self.setHeaderLabel("Structure Hierarchy")
        self.itemChanged.connect(self.sincronizar_caixinhas)
        self.reconstruir_arvore()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            from menubar.edit_menu import edit_estrutura
            edit_estrutura.acao_global_delete(self.window())
            event.accept()
            return
        super().keyPressEvent(event)

    def obter_view_widget(self):
        if getattr(self, 'view_widget', None): return self.view_widget
        win = self.window()
        if hasattr(win, 'central_tabs'):
            w = win.central_tabs.currentWidget()
            if hasattr(w, 'page'): return w
        return None

    def sincronizar_caixinhas(self, item, column):
        if column != 0: return

        estado_antigo = Qt.CheckState.Unchecked if item.checkState(0) == Qt.CheckState.Checked else Qt.CheckState.Checked
        nos_afetados, p = [item], item.parent()
        def _coletar(no):
            for i in range(no.childCount()):
                nos_afetados.append(no.child(i))
                _coletar(no.child(i))
        _coletar(item)
        while p:
            nos_afetados.append(p)
            p = p.parent()

        estados_antigos = [(item, estado_antigo)] + [(no, no.checkState(0)) for no in nos_afetados[1:]]

        self.blockSignals(True)
        estado = item.checkState(0)

        # Trava de seguranca: no maximo 10 ligantes visiveis individualmente
        if item.parent() and item.parent().text(0) == "Ligands" and estado == Qt.CheckState.Checked:
            qtd = sum(1 for k in range(item.parent().childCount()) if item.parent().child(k).checkState(0) == Qt.CheckState.Checked)
            if qtd > 10:
                item.setCheckState(0, Qt.CheckState.Unchecked)
                self.blockSignals(False)
                from PyQt6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "Display Limit", "To prevent WebGL slowdown, at most 10 ligands can be displayed at once.")
                return

        pai = item.parent()
        if estado == Qt.CheckState.Checked:
            while pai:
                if pai.checkState(0) != Qt.CheckState.Checked: pai.setCheckState(0, Qt.CheckState.Checked)
                pai = pai.parent()
        elif estado == Qt.CheckState.Unchecked:
            while pai:
                if all(pai.child(k).checkState(0) == Qt.CheckState.Unchecked for k in range(pai.childCount())):
                    pai.setCheckState(0, Qt.CheckState.Unchecked)
                pai = pai.parent()

        def _propagar(no, estado_alvo):
            eh_pasta_lig = (no.text(0) == "Ligands")
            limite_lig = 10 if (eh_pasta_lig and estado_alvo == Qt.CheckState.Checked) else 999999
            for i in range(no.childCount()):
                filho = no.child(i)
                st = estado_alvo if (not eh_pasta_lig or i < limite_lig) else Qt.CheckState.Unchecked
                filho.setCheckState(0, st)
                _propagar(filho, st)

        _propagar(item, estado)
        self.blockSignals(False)

        vw = self.obter_view_widget()
        if vw and hasattr(vw, 'page'):
            from menubar.edit_menu import historico
            estados_novos = [(no, no.checkState(0)) for no, _ in estados_antigos]
            historico.registrar_undo(vw, 'visibility', {
                'estados_antigos': estados_antigos,
                'estados_novos': estados_novos
            })

    def reconstruir_arvore(self):
        estados_salvos, estados_texto = {}, {}

        def obter_caminho_unico(no):
            p, idx = no.parent(), (no.parent().indexOfChild(no) if no.parent() else self.indexOfTopLevelItem(no))
            c = f"{idx}_{no.text(0)}"
            while p:
                pp = p.parent()
                idx_p = pp.indexOfChild(p) if pp else self.indexOfTopLevelItem(p)
                c, p = f"{idx_p}_{p.text(0)}/" + c, pp
            return c

        def obter_caminho_texto(no):
            c, p = no.text(0), no.parent()
            while p:
                c, p = f"{p.text(0)}/{c}", p.parent()
            return c

        def _salvar_estado(no):
            if no is not None:
                estados_salvos[obter_caminho_unico(no)] = no.checkState(0)
                estados_texto[obter_caminho_texto(no)] = no.checkState(0)
                for i in range(no.childCount()):
                    _salvar_estado(no.child(i))

        for i in range(self.topLevelItemCount()):
            _salvar_estado(self.topLevelItem(i))

        self.clear()

        for idx_reg, reg in enumerate(self.registros):
            self.registro = reg
            self.model_index = getattr(reg, 'id', idx_reg)
            self._build_tree()

        cavs = getattr(self, 'cavidades_p2rank', None)
        if not cavs and hasattr(self, 'parent') and self.parent():
            cavs = getattr(self.parent(), 'cavidades_p2rank', None)
        if cavs:
            self._montar_nos_cavidades(cavs)

        def _restaurar_estado(no):
            if no is not None:
                caminho, txt_caminho = obter_caminho_unico(no), obter_caminho_texto(no)
                if caminho in estados_salvos:
                    no.setCheckState(0, estados_salvos[caminho])
                elif txt_caminho in estados_texto:
                    no.setCheckState(0, estados_texto[txt_caminho])
                for i in range(no.childCount()):
                    _restaurar_estado(no.child(i))

        self.blockSignals(True)
        for i in range(self.topLevelItemCount()):
            _restaurar_estado(self.topLevelItem(i))
        self.blockSignals(False)

    def _build_tree(self):
        eh_lig = getattr(self.registro, 'tipo', '').upper() == 'LIGANTE' or getattr(self.registro, 'is_prepared', False)
        if eh_lig or self.registro.formato not in ['pdb', 'pdbqt', 'cif', 'mmcif']:
            self._parse_ligand()
        else:
            self._parse_protein(self.registro.conteudo)

    def _parse_protein(self, conteudo):
        if self.registro.formato in ['cif', 'mmcif']:
            mol_item = QTreeWidgetItem(self, [f"Protein: {self.registro.nome}"])
            QTreeWidgetItem(mol_item, ["Format: mmCIF (Hierarquia detalhada em breve)"])
            mol_item.setExpanded(True); return

        cadeias_proteina, ligantes, aguas = {}, {}, {}
        cadeias_explicitas = set()
        for linha in conteudo.splitlines():
            if linha.startswith("ATOM") and len(linha) >= 26:
                cad_char, info_atomo = linha[21], (linha[12:16].strip(), linha[6:11].strip())
                cadeia = cad_char.strip() or "A"
                if cad_char.strip(): cadeias_explicitas.add(cad_char.strip())
                if cadeia not in cadeias_proteina: cadeias_proteina[cadeia] = {}
                chave_res = f"{linha[17:20].strip()} {linha[22:26].strip()}"
                if chave_res not in cadeias_proteina[cadeia]: cadeias_proteina[cadeia][chave_res] = []
                cadeias_proteina[cadeia][chave_res].append(info_atomo)

            elif linha.startswith("HETATM") and len(linha) >= 26:
                resn, cad_char = linha[17:20].strip(), linha[21].strip()
                info_atomo = (linha[12:16].strip(), linha[6:11].strip())
                is_wat = resn in ["HOH", "WAT"]
                pref = "Water" if is_wat else resn
                chave = f"{pref} {cad_char}:{linha[22:26].strip()}" if cad_char else f"{pref} {linha[22:26].strip()}"
                alvo_dict = aguas if is_wat else ligantes
                if chave not in alvo_dict: alvo_dict[chave] = []
                alvo_dict[chave].append(info_atomo)

        if cadeias_proteina:
            prot_root = self._raiz("Receptors") if getattr(self.registro, 'is_receptor_prepared', False) else self._raiz("Proteins")
            for cadeia, residuos in cadeias_proteina.items():
                filtro_cadeia = {"model": self.model_index, "hetflag": False}
                if cadeia and (cadeia in cadeias_explicitas or len(cadeias_proteina) > 1):
                    filtro_cadeia["chain"] = cadeia
                chain_item = self._check(prot_root, f"Chain {cadeia}", filtro_cadeia)
                self._popular(chain_item, residuos, dados_pai=filtro_cadeia)

        if ligantes:
            raiz_lig = self._raiz("Cofactors") if getattr(self.registro, 'is_receptor_prepared', False) else self._raiz("Ligands")
            self._popular(raiz_lig, ligantes, dados_pai={"model": self.model_index, "hetflag": True})

        if aguas:
            wat_root = self._raiz("Waters")
            wat_root.setData(0, Qt.ItemDataRole.UserRole, {"model": self.model_index, "resn": ["HOH", "WAT"]})
            self._popular(wat_root, aguas, dados_pai={"model": self.model_index, "resn": ["HOH", "WAT"]})

    def _check(self, pai_ou_arvore, texto, dados_3dmol=None, checado=True):
        no = QTreeWidgetItem(pai_ou_arvore, [texto])
        no.setFlags(no.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        no.setCheckState(0, Qt.CheckState.Checked if checado else Qt.CheckState.Unchecked)
        if dados_3dmol: no.setData(0, Qt.ItemDataRole.UserRole, dados_3dmol)
        return no

    def _popular(self, no_pai, dicionario_dados, prefixo="", dados_pai=None, checado=True):
        for chave, atomos in dicionario_dados.items():
            nome_no = f"{prefixo}{chave}" if prefixo else chave
            filtro_filho = dados_pai.copy() if dados_pai else {"model": self.model_index}
            if chave.startswith("Water "):
                filtro_filho["resn"], seg = ["HOH", "WAT"], chave[6:].strip()
            else:
                partes = chave.split(None, 1)
                filtro_filho["resn"] = partes[0] if partes else ""
                seg = partes[1] if len(partes) > 1 else ""
            if seg:
                if ":" in seg:
                    c_id, r_str = seg.split(":", 1)
                    if c_id: filtro_filho["chain"] = c_id
                else: r_str = seg
                try: filtro_filho["resi"] = int(r_str)
                except (ValueError, TypeError): filtro_filho["resi"] = r_str
            no_filho = self._check(no_pai, nome_no, filtro_filho, checado=checado)
            for idx, at in enumerate(atomos):
                f_at = filtro_filho.copy()
                if isinstance(at, tuple):
                    txt_at, s_str = at[0], at[1]
                    f_at["serial" if s_str.isdigit() else "index"] = int(s_str) if s_str.isdigit() else idx
                else: txt_at, f_at["index"] = str(at), idx
                self._check(no_filho, txt_at, f_at, checado=checado)

    def _raiz(self, texto):
        for i in range(self.topLevelItemCount()):
            if self.topLevelItem(i).text(0) == texto: return self.topLevelItem(i)
        return self._check(self, texto)

    def _parse_ligand(self):
        no_lig = self._raiz("Ligands")
        nome_completo = f"{self.registro.nome}" if getattr(self.registro, 'is_prepared', False) else f"{self.registro.nome}.{self.registro.formato}"
        filtro_ligante = {"model": self.model_index}
        deve_checar = (no_lig.childCount() == 0)
        mol_item = self._check(no_lig, nome_completo, filtro_ligante, checado=deve_checar)
        lista_atomos = self._atomos_ligante()
        if lista_atomos:
            for idx_atomo, atomo in enumerate(lista_atomos):
                self._check(mol_item, atomo, {"model": self.model_index, "index": idx_atomo}, checado=deve_checar)
        else: self._check(mol_item, "Entire Molecule", filtro_ligante, checado=deve_checar)

        if getattr(self.registro, 'num_modelos', 1) > 1: self._check(mol_item, f"Models: {self.registro.num_modelos}", checado=deve_checar)

    def possui_moleculas_calculaveis(self):
        return any(self.topLevelItem(i).text(0) == "Ligands" and self.topLevelItem(i).childCount() > 0 for i in range(self.topLevelItemCount()))

    def possui_proteina(self):
        return any(self.topLevelItem(i).text(0) in ["Proteins", "Receptors"] and self.topLevelItem(i).childCount() > 0 for i in range(self.topLevelItemCount()))

    def _atomos_ligante(self):
        atomos, contagem, linhas = [], {}, self.registro.conteudo.splitlines()
        try:
            if self.registro.formato in ['sdf', 'mol'] and len(linhas) > 3:
                for i in range(int(linhas[3][0:3].strip())):
                    elem = ''.join(c for c in linhas[4 + i][31:34] if c.isalpha())
                    contagem[elem] = contagem.get(elem, 0) + 1
                    atomos.append(f"{elem}{contagem[elem]}")
            elif self.registro.formato == 'mol2':
                in_atom = False
                for linha in linhas:
                    if linha.startswith("@<TRIPOS>ATOM"): in_atom = True; continue
                    if linha.startswith("@<TRIPOS>") and in_atom: break
                    if in_atom and len(linha.split()) >= 2:
                        elem = ''.join(c for c in linha.split()[1] if c.isalpha())
                        contagem[elem] = contagem.get(elem, 0) + 1
                        atomos.append(f"{elem}{contagem[elem]}")
            elif self.registro.formato == 'pdbqt':
                for linha in linhas:
                    if (linha.startswith("ATOM") or linha.startswith("HETATM")) and len(linha) >= 16:
                        elem = ''.join(c for c in linha[12:16].strip() if c.isalpha())
                        if elem:
                            contagem[elem] = contagem.get(elem, 0) + 1
                            atomos.append(f"{elem}{contagem[elem]}")
        except Exception: pass
        return atomos

    def _montar_nos_cavidades(self, lista_cavidades):
        montar_nos_cavidades(self, lista_cavidades)

    def adicionar_cavidades(self, lista_cavidades):
        _adicionar_cavidades(self, lista_cavidades)
