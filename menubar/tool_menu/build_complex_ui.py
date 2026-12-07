from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFileDialog, QMessageBox, QSplitter, QTableWidget, 
                             QTableWidgetItem)
from viewer.view import Simple3DViewer
from menubar.file_menu.registro import RegistroMolecula
from menubar.tool_menu.build_complex_loader import (processar_arquivos_complexo, decompor_nome_pose, 
                                                    extrair_rmsd_real)
from menubar.tool_menu.build_complex_widgets import (CheckboxPoseDelegate, criar_card_receptor, criar_card_detalhes,
                                                     configurar_tabela_poses, criar_botoes_acao)

class BuildComplexTab(QWidget):
    """Aba de montagem e inspeção tridimensional de complexos proteína-ligante."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.proteina_atual = None
        self.ligantes_atuais = []
        self.registros = []
        self.tipo_aba = "3D"
        self.cor_ativa_fundo = "original"
        self.cor_ativa_proteina = "original"
        self.cor_ativa_ligante = "original"
        self.estilo_ativo_proteina = "cartoon"
        self.estilo_ativo_ligante = "stick"

        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(5, 5, 5, 5)
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Painel Esquerdo (Estilo Padronizado) ────────────────────────────
        painel_esq = QWidget()
        painel_esq.setObjectName("painelEsquerdo")
        painel_esq.setFixedWidth(380)
        painel_esq.setStyleSheet(
            "#painelEsquerdo { background-color: #f8f9fa; border-right: 1px solid #ddd; }"
        )
        layout_esq = QVBoxLayout(painel_esq)
        layout_esq.setContentsMargins(14, 15, 14, 14)
        layout_esq.setSpacing(10)

        # 1. Cabeçalho com Badge
        h_header = QHBoxLayout()
        h_header.setSpacing(8)
        badge = QLabel("COMPLEX BUILDER")
        badge.setStyleSheet(
            "background-color: #2b78e4; color: white; font-size: 9px; font-weight: bold; "
            "padding: 2px 7px; border-radius: 3px; border: none;"
        )
        badge.setFixedHeight(18)
        lbl_titulo = QLabel("<b>MOLECULAR COMPLEX</b>")
        lbl_titulo.setStyleSheet("color: #2b78e4; font-size: 13px; border: none;")
        h_header.addWidget(badge)
        h_header.addWidget(lbl_titulo)
        h_header.addStretch()
        layout_esq.addLayout(h_header)

        # 2. Card do Receptor (Macromolécula)
        card_rec, self.lbl_receptor, self.lbl_receptor_badge = criar_card_receptor()
        layout_esq.addWidget(card_rec)

        # 3. Card de Detalhes do Complexo
        lbl_det = QLabel("<b>COMPLEX DETAILS</b>")
        lbl_det.setStyleSheet("color: #2b78e4; font-size: 11px; margin-top: 4px; border: none;")
        layout_esq.addWidget(lbl_det)

        (card_det, self.lbl_det_pose, self.lbl_det_affinity, self.lbl_det_count,
         self.container_rmsd, self.lbl_det_rmsd) = criar_card_detalhes()
        layout_esq.addWidget(card_det)

        # 4. Tabela de Poses (Expandida dinamicamente)
        lbl_camadas = QLabel("<b>LIGAND POSES & DOCKING RUNS</b>")
        lbl_camadas.setStyleSheet("color: #2b78e4; font-size: 11px; margin-top: 4px; border: none;")
        layout_esq.addWidget(lbl_camadas)

        self.tabela_ligantes = QTableWidget(0, 4)
        self.delegate_poses = CheckboxPoseDelegate(self.tabela_ligantes)
        configurar_tabela_poses(self.tabela_ligantes, self.delegate_poses)
        self.tabela_ligantes.cellClicked.connect(self._ao_clicar_celula)
        self.tabela_ligantes.itemChanged.connect(self.gerenciar_exclusividade)
        layout_esq.addWidget(self.tabela_ligantes, stretch=1)

        lbl_legenda = QLabel("● Cartoon: Receptor  |  ● Sticks: Active Ligand Pose")
        lbl_legenda.setStyleSheet("color: #555; font-size: 10px; font-style: italic; border: none;")
        lbl_legenda.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_esq.addWidget(lbl_legenda)

        # 5. Botões de Ação Padronizados
        (self.btn_export, self.btn_import, self.btn_limpar,
         h_botoes) = criar_botoes_acao(self.exportar_complexo, self.importar_arquivos, self.limpar_workspace)
        layout_esq.addWidget(self.btn_export)
        layout_esq.addLayout(h_botoes)

        # ── Painel Direito (Visualizador 3D) ───────────────────────────────
        painel_dir = QWidget()
        layout_dir = QVBoxLayout(painel_dir)
        layout_dir.setContentsMargins(0, 0, 0, 0)
        self.viewer = Simple3DViewer(
            mensagem_padrao_vazio="No structure loaded. Import a complex to view."
        )
        layout_dir.addWidget(self.viewer)

        splitter.addWidget(painel_esq)
        splitter.addWidget(painel_dir)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        layout_principal.addWidget(splitter)

        self._atualizar_interface_receptor()
        self.renderizar_selecionados()

    def _atualizar_interface_receptor(self):
        if self.proteina_atual:
            nome = self.proteina_atual.get("nome", "Receptor")
            self.lbl_receptor.setText(f"🧬 {nome}")
            self.lbl_receptor.setStyleSheet("font-size: 16px; font-weight: bold; color: #28a745; border: none;")
            self.lbl_receptor_badge.setText("✓ Receptor Active (Macromolecule Frame)")
            self.lbl_receptor_badge.setStyleSheet(
                "font-size: 11px; color: #ffffff; background: #28a745; "
                "padding: 4px 8px; border-radius: 4px; border: none; font-weight: bold;"
            )
        else:
            self.lbl_receptor.setText("None loaded")
            self.lbl_receptor.setStyleSheet("font-size: 16px; font-weight: bold; color: #888; border: none; font-style: italic;")
            self.lbl_receptor_badge.setText("Awaiting receptor structure")
            self.lbl_receptor_badge.setStyleSheet(
                "font-size: 11px; color: #ffffff; background: #6c757d; "
                "padding: 4px 8px; border-radius: 4px; border: none; font-weight: bold;"
            )
        self._atualizar_resumo_detalhes()

    def _atualizar_resumo_detalhes(self):
        total_poses = len(self.ligantes_atuais)
        self.lbl_det_count.setText(f"{total_poses} loaded" if total_poses > 0 else "0")

        pose_ativa_nome = "None"
        afinidade_ativa = "N/A"
        rmsd_num = None

        for i in range(self.tabela_ligantes.rowCount()):
            item_lig = self.tabela_ligantes.item(i, 0)
            if item_lig and item_lig.checkState() == Qt.CheckState.Checked:
                idx = item_lig.data(Qt.ItemDataRole.UserRole)
                if 0 <= idx < len(self.ligantes_atuais):
                    lig = self.ligantes_atuais[idx]
                    pose_ativa_nome = lig.get("nome", f"Pose #{i+1}")
                    aff = lig.get("affinity", "N/A")
                    afinidade_ativa = f"{aff} kcal/mol" if aff != "N/A" else "N/A"
                    rmsd_num = extrair_rmsd_real(lig)
                break

        self.lbl_det_pose.setText(pose_ativa_nome)
        self.lbl_det_affinity.setText(afinidade_ativa)

        if rmsd_num is not None:
            cor = "#28a745" if rmsd_num <= 2.0 else ("#fd7e14" if rmsd_num <= 4.0 else "#dc3545")
            self.lbl_det_rmsd.setText(f"{rmsd_num:.3f} Å")
            self.lbl_det_rmsd.setStyleSheet(f"color: {cor}; font-size: 11px; font-weight: bold; border: none;")
            self.container_rmsd.setVisible(True)
        else:
            self.container_rmsd.setVisible(False)

    def _ao_clicar_celula(self, row: int, col: int):
        item_lig = self.tabela_ligantes.item(row, 0)
        if item_lig:
            item_lig.setCheckState(Qt.CheckState.Checked)

    def importar_arquivos(self, caminhos_via_codigo=None):
        caminhos = caminhos_via_codigo or QFileDialog.getOpenFileNames(
            self, "Import Complex Files", "", "Molecular Files (*.pdb *.pdbqt *.sdf *.mol2 *.mpas)"
        )[0]
        if not caminhos:
            return

        try:
            self.tabela_ligantes.blockSignals(True)
            self.tabela_ligantes.setSortingEnabled(False)

            prot, poses = processar_arquivos_complexo(caminhos)
            if prot:
                self.proteina_atual = prot
            if poses:
                self.ligantes_atuais.extend(poses)
                for i, pose in enumerate(self.ligantes_atuais):
                    self._adicionar_linha_tabela(pose["nome"], pose.get("affinity", "N/A"), i)

            self.tabela_ligantes.setSortingEnabled(True)
            self.tabela_ligantes.blockSignals(False)
            self._atualizar_interface_receptor()
            self.renderizar_selecionados()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load files:\n{str(e)}")

    def _adicionar_linha_tabela(self, nome_completo, afinidade, idx_memoria):
        linha = self.tabela_ligantes.rowCount()
        self.tabela_ligantes.insertRow(linha)
        ligand_name, run_val, pose_val = decompor_nome_pose(nome_completo)

        item_lig = QTableWidgetItem(ligand_name)
        item_lig.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
        item_lig.setCheckState(Qt.CheckState.Checked if linha == 0 else Qt.CheckState.Unchecked)
        item_lig.setData(Qt.ItemDataRole.UserRole, idx_memoria)

        def _criar_item(valor, is_float=False):
            it = QTableWidgetItem()
            try:
                it.setData(Qt.ItemDataRole.DisplayRole, float(valor) if is_float else int(valor))
            except ValueError:
                it.setData(Qt.ItemDataRole.DisplayRole, valor)
            it.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            return it

        self.tabela_ligantes.setItem(linha, 0, item_lig)
        self.tabela_ligantes.setItem(linha, 1, _criar_item(run_val))
        self.tabela_ligantes.setItem(linha, 2, _criar_item(pose_val))
        self.tabela_ligantes.setItem(linha, 3, _criar_item(afinidade, is_float=True))

    def gerenciar_exclusividade(self, item):
        if item.column() == 0 and item.checkState() == Qt.CheckState.Checked:
            self.tabela_ligantes.blockSignals(True)
            for i in range(self.tabela_ligantes.rowCount()):
                outro = self.tabela_ligantes.item(i, 0)
                if outro and outro != item:
                    outro.setCheckState(Qt.CheckState.Unchecked)
            self.tabela_ligantes.blockSignals(False)

        self._atualizar_resumo_detalhes()
        self.renderizar_selecionados()

    def renderizar_selecionados(self):
        if not hasattr(self, 'viewer') or not self.viewer:
            return
        registros = []
        if self.proteina_atual:
            registros.append(RegistroMolecula(
                id=0, nome=self.proteina_atual.get("nome", "Receptor"),
                formato=self.proteina_atual.get("formato", "pdb"),
                caminho="", conteudo=self.proteina_atual.get("conteudo", ""),
                categoria="Receptor"
            ))
        for i in range(self.tabela_ligantes.rowCount()):
            it = self.tabela_ligantes.item(i, 0)
            if it and it.checkState() == Qt.CheckState.Checked:
                idx = it.data(Qt.ItemDataRole.UserRole)
                if 0 <= idx < len(self.ligantes_atuais):
                    lig = self.ligantes_atuais[idx]
                    registros.append(RegistroMolecula(
                        id=len(registros), nome=lig.get("nome", "Ligand"),
                        formato=lig.get("formato", "sdf"),
                        caminho="", conteudo=lig.get("conteudo", ""),
                        categoria="Ligand"
                    ))
        self.registros = registros
        if registros:
            self.viewer.carregar_moleculas(registros)
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(120, self.aplicar_estilos_visuais)
        else:
            self.viewer.mostrar_mensagem_vazio("No structure loaded. Import a complex to view.")

    def aplicar_estilos_visuais(self):
        if not hasattr(self, 'viewer') or not self.viewer or not getattr(self, 'registros', None):
            return
        from menubar.edit_menu.visualizacao import _obter_estilo_proteina, _obter_estilo_ligante
        estilo_prot, estilo_lig = _obter_estilo_proteina(self), _obter_estilo_ligante(self)
        js_cmds = ["(() => { try { if (typeof viewer !== 'undefined' && viewer) { viewer.setStyle({}, {});"]
        if self.proteina_atual:
            js_cmds.append(f"viewer.setStyle({{model: 0}}, {estilo_prot});")
            if len(self.registros) > 1:
                js_cmds.append(f"viewer.setStyle({{model: 1}}, {estilo_lig});")
        elif len(self.registros) > 0:
            js_cmds.append(f"viewer.setStyle({{model: 0}}, {estilo_lig});")
        js_cmds.append("viewer.render(); } return true; } catch(e) { return false; } })()")
        def _cb_estilos(res): pass
        self.viewer.page().runJavaScript("\n".join(js_cmds), _cb_estilos)

    def exportar_complexo(self):
        if not self.proteina_atual:
            QMessageBox.warning(self, "Export Complex", "No receptor loaded to build the complex.")
            return
        filtro = "Protein Databank Complex (*.pdb);;All Files (*)"
        caminho, _ = QFileDialog.getSaveFileName(self, "Save Complex As PDB", "Complex.pdb", filtro)
        if caminho:
            try:
                from menubar.file_menu.save import exportar_complexo_pdb
                exportar_complexo_pdb(self, caminho)
                QMessageBox.information(self, "Success", f"Complex successfully saved at:\n{caminho}")
            except Exception as e:
                QMessageBox.critical(self, "Export Error", f"Failed to save complex:\n{str(e)}")

    def limpar_workspace(self):
        self.proteina_atual, self.ligantes_atuais, self.registros = None, [], []
        self.tabela_ligantes.setRowCount(0)
        self._atualizar_interface_receptor()
        self.renderizar_selecionados()

    def page(self):
        return self.viewer.page()
