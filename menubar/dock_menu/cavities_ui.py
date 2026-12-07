import os
import math
import json
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QGroupBox, QWidget, QLabel, 
                             QComboBox, QSpinBox, QCheckBox, QFrame, QSizePolicy, QMessageBox)
from PyQt6.QtCore import QThread, pyqtSignal

from menubar.dock_menu.p2rank_core import (rodar_p2rank, AMINOACIDOS_PADRAO)
from menubar.dock_menu.cavities_results import PainelResultadosCavidades


class WorkerP2Rank(QThread):
    resultado_pronto = pyqtSignal(list)
    erro_ocorrido = pyqtSignal(str)

    def __init__(self, pdb_conteudo, threads, max_cav, sort_by, cofatores=None):
        super().__init__()
        self.pdb_conteudo = pdb_conteudo
        self.threads = threads
        self.max_cav = max_cav
        self.sort_by = sort_by
        self.cofatores = cofatores or set()

    def run(self):
        try:
            resultados = rodar_p2rank(self.pdb_conteudo, self.threads, self.max_cav, self.sort_by, cofatores_permitidos=self.cofatores)
            self.resultado_pronto.emit(resultados)
        except Exception as e:
            self.erro_ocorrido.emit(str(e))


class JanelaDetectCavities(QDialog):
    def __init__(self, proteina_alvo, lista_ligantes, cofatores=None, parent=None):
        super().__init__(parent)
        self.proteina_alvo = proteina_alvo
        self.lista_ligantes = lista_ligantes
        self.cofatores = cofatores or set()
        self.aba_origem = parent.central_tabs.currentWidget() if parent and hasattr(parent, 'central_tabs') else None

        self.setWindowTitle(f"Detect Cavities - {self.proteina_alvo.nome}")
        self.resize(950, 650)

        self.layout_principal = QVBoxLayout(self)
        layout_superior = QHBoxLayout()

        painel_esq = QGroupBox("Protein Viewer")
        layout_esq = QVBoxLayout(painel_esq)
        self.frame_3d = QFrame()
        self.frame_3d.setStyleSheet("background-color: #eaeaea; border: 1px solid #ccc;")
        self.layout_esq_interno = QVBoxLayout(self.frame_3d)
        self.layout_esq_interno.setContentsMargins(0, 0, 0, 0)
        layout_esq.addWidget(self.frame_3d)
        layout_superior.addWidget(painel_esq, stretch=5)

        painel_dir = QWidget()
        layout_dir = QVBoxLayout(painel_dir)
        layout_dir.setContentsMargins(10, 0, 0, 0)
        layout_dir.setSpacing(15)

        grupo_ligante = QGroupBox("Targeted Docking (Reference Ligand)")
        layout_lig = QVBoxLayout(grupo_ligante)
        self.chk_targeted = QCheckBox("Focus on Reference Ligand")
        self.chk_targeted.setChecked(False)
        layout_lig.addWidget(self.chk_targeted)

        self.widget_seletor_lig = QWidget()
        layout_sel = QVBoxLayout(self.widget_seletor_lig)
        layout_sel.setContentsMargins(0, 0, 0, 0)
        layout_sel.addWidget(QLabel("Select co-crystallized ligand:"))
        self.combo_ligante = QComboBox()
        self.combo_ligante.addItems(self.lista_ligantes)
        layout_sel.addWidget(self.combo_ligante)
        layout_lig.addWidget(self.widget_seletor_lig)
        self.widget_seletor_lig.hide()

        if not self.lista_ligantes:
            self.chk_targeted.setEnabled(False)
            self.chk_targeted.setText("Focus on Reference Ligand (No ligands detected)")

        self.chk_targeted.toggled.connect(self._ao_alternar_targeted)
        layout_dir.addWidget(grupo_ligante)

        self.grupo_p2rank = QGroupBox("Blind Detection Parameters (P2Rank AI)")
        layout_p2 = QVBoxLayout(self.grupo_p2rank)
        num_cores = os.cpu_count() or 4
        self.spin_threads = QSpinBox()
        self.spin_threads.setRange(1, num_cores); self.spin_threads.setValue(max(1, num_cores // 2))

        self.combo_sort = QComboBox()
        self.combo_sort.addItems(["Druggability (Probability)", "Drug Score (Raw Score)", "SASA (Size)"])
        self.spin_max = QSpinBox()
        self.spin_max.setRange(1, 100); self.spin_max.setValue(5)

        for w in [QLabel("CPU Threads:"), self.spin_threads, QLabel("Sort pockets by:"), self.combo_sort, QLabel("Max Cavities to Output:"), self.spin_max]:
            layout_p2.addWidget(w)
        layout_dir.addWidget(self.grupo_p2rank)

        self.espacador_invisivel = QWidget()
        self.espacador_invisivel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        layout_dir.addWidget(self.espacador_invisivel)

        self.painel_resultados = PainelResultadosCavidades()
        self.painel_resultados.hide()
        layout_dir.addWidget(self.painel_resultados, stretch=10)
        layout_superior.addWidget(painel_dir, stretch=4)
        self.layout_principal.addLayout(layout_superior)

        layout_botao = QHBoxLayout()
        self.btn_acao = QPushButton("Detect Cavities")
        self.btn_acao.setMinimumHeight(40); self.btn_acao.setFixedWidth(300)
        self.btn_acao.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #2b78e4; color: white; border-radius: 5px; } QPushButton:disabled { background-color: #a0c4f2; }")
        layout_botao.addStretch(); layout_botao.addWidget(self.btn_acao); layout_botao.addStretch()
        self.layout_principal.addLayout(layout_botao)

        self.btn_acao.clicked.connect(self.iniciar_calculo_ia)
        self.painel_resultados.superficie_alterada.connect(self.desenhar_superficies_3d)

    def _ao_alternar_targeted(self, marcado):
        self.widget_seletor_lig.setVisible(marcado)
        self.grupo_p2rank.setEnabled(not marcado)
        self.spin_max.setValue(1 if marcado else 5)

    def _obter_centroide_ligante(self, nome_ligante):
        if not self.aba_origem or not hasattr(self.aba_origem, 'registros'):
            return None

        nome_limpo = nome_ligante.strip()
        reg_alvo = next((r for r in self.aba_origem.registros if r.nome == nome_limpo or f"{r.nome}.{r.formato}" == nome_limpo or (nome_limpo.endswith("_Prep") and r.nome == nome_limpo[:-5])), None)

        def _coords_pdb(conteudo, filtro_func=None):
            pts = []
            for l in conteudo.splitlines():
                if (l.startswith("ATOM") or l.startswith("HETATM")) and len(l) >= 54:
                    if not l[12:16].strip().startswith("H") and (not filtro_func or filtro_func(l)):
                        try: pts.append((float(l[30:38]), float(l[38:46]), float(l[46:54])))
                        except ValueError: pass
            return pts

        if reg_alvo:
            pts = []
            if reg_alvo.formato in ['pdb', 'pdbqt']:
                pts = _coords_pdb(reg_alvo.conteudo)
            elif reg_alvo.formato in ['sdf', 'mol']:
                linhas = reg_alvo.conteudo.splitlines()
                if len(linhas) > 3:
                    try:
                        n_at = int(linhas[3][:3].strip())
                        for p in [linhas[i].split() for i in range(4, min(4 + n_at, len(linhas)))]:
                            if len(p) >= 4 and not p[3].upper().startswith("H"):
                                pts.append((float(p[0]), float(p[1]), float(p[2])))
                    except Exception: pass
            elif reg_alvo.formato == 'mol2':
                in_at = False
                for l in reg_alvo.conteudo.splitlines():
                    if l.startswith("@<TRIPOS>ATOM"): in_at = True; continue
                    if l.startswith("@<TRIPOS>") and in_at: break
                    if in_at:
                        p = l.split()
                        if len(p) >= 6 and not p[1].upper().startswith("H"):
                            try: pts.append((float(p[2]), float(p[3]), float(p[4])))
                            except ValueError: pass
            if pts:
                return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts), sum(p[2] for p in pts)/len(pts))

        partes = nome_limpo.split()
        resn, chain, resi = "", "A", ""
        if len(partes) >= 2:
            resn = partes[0]
            ref = partes[1].replace("_Prep", "")
            chain, resi = ref.split(":", 1) if ":" in ref else ("A", ref)
        elif len(partes) == 1:
            resn = partes[0].replace("_Prep", "")

        def _filtro(l):
            r_n, r_c, r_s = l[17:20].strip(), l[21].strip() or "A", l[22:26].strip()
            return (not resn or r_n == resn) and (not chain or r_c == chain) and (not resi or r_s == resi)

        pts = []
        for reg in self.aba_origem.registros:
            if getattr(reg, 'formato', '') in ['pdb', 'pdbqt']:
                pts.extend(_coords_pdb(reg.conteudo, _filtro))

        return (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts), sum(p[2] for p in pts)/len(pts)) if pts else None

    def _obter_residuos_ignorar(self):
        residuos = set()
        if hasattr(self, 'proteina_alvo') and hasattr(self.proteina_alvo, 'conteudo'):
            for l in self.proteina_alvo.conteudo.splitlines():
                if (l.startswith("ATOM") or l.startswith("HETATM")) and len(l) >= 26:
                    if l.startswith("HETATM") or l[17:20].strip() not in AMINOACIDOS_PADRAO:
                        residuos.add(f"{l[21].strip() or 'A'}_{l[22:26].strip()}")
        if self.combo_ligante.currentText():
            p = self.combo_ligante.currentText().strip().split()
            if len(p) >= 2:
                r_c = p[1].replace("_Prep", "").split(":", 1)
                residuos.add(f"{r_c[0]}_{r_c[1]}" if len(r_c) == 2 else f"A_{r_c[0]}")
        return residuos

    def desenhar_superficies_3d(self):
        if not hasattr(self, 'viewer_3d'):
            return
        cavidades_marcadas = self.painel_resultados.obter_cavidades_marcadas()
        js_cmds = ["visualizador.removeAllSurfaces();"]
        cores = ['cyan', 'magenta', 'yellow', 'lime', 'hotpink']
        residuos_ignorar = self._obter_residuos_ignorar()

        for idx, lista_res in enumerate(cavidades_marcadas):
            cor = cores[idx % len(cores)]
            selecoes = []
            for res in lista_res:
                if res in residuos_ignorar:
                    continue
                partes = res.split('_')
                if len(partes) == 2:
                    chain, resi_str = partes[0], partes[1]
                    try:
                        resi_val = int(resi_str)
                    except ValueError:
                        resi_val = resi_str
                    selecoes.append({"chain": chain, "resi": resi_val})
            if selecoes:
                js_cmds.append(f"visualizador.addSurface($3Dmol.SurfaceType.VDW, {{opacity: 0.65, color: '{cor}'}}, {json.dumps({'or': selecoes})});")
        js_cmds.append("visualizador.render();")
        self.viewer_3d.page().runJavaScript("\n".join(js_cmds))

    def set_3d_viewer(self, widget_viewer):
        self.viewer_3d = widget_viewer
        self.layout_esq_interno.addWidget(widget_viewer)

    def iniciar_calculo_ia(self):
        self.btn_acao.setText("Predicting with AI... Please wait")
        self.btn_acao.setEnabled(False)
        self.btn_acao.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #888; color: white; border-radius: 5px; }")
        self.painel_resultados.hide()
        self.espacador_invisivel.show()

        threads = self.spin_threads.value()
        max_cav = self.spin_max.value() if not self.chk_targeted.isChecked() else 10
        sort_by = self.combo_sort.currentText()

        self.worker = WorkerP2Rank(self.proteina_alvo.conteudo, threads, max_cav, sort_by, cofatores=self.cofatores)
        self.worker.resultado_pronto.connect(self.ao_terminar_ia)
        self.worker.erro_ocorrido.connect(self.ao_dar_erro_ia)
        self.worker.start()

    def ao_terminar_ia(self, resultados):
        if resultados:
            if self.chk_targeted.isChecked():
                if self.combo_ligante.currentText():
                    c_lig = self._obter_centroide_ligante(self.combo_ligante.currentText())
                    if c_lig:
                        def _dist(cav):
                            try:
                                cx, cy, cz = map(float, cav.get('center', '0 0 0').split())
                                return math.sqrt((cx - c_lig[0])**2 + (cy - c_lig[1])**2 + (cz - c_lig[2])**2)
                            except Exception:
                                return 999999.0
                        resultados.sort(key=_dist)
                resultados = resultados[:1]

            self.resultados_salvos = resultados
            self.painel_resultados.popular_resultados(resultados)
            self.espacador_invisivel.hide()
            self.painel_resultados.show()

            self.btn_acao.setText("Return to Workspace")
            self.btn_acao.setEnabled(True)
            self.btn_acao.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #2196F3; color: white; border-radius: 5px; }")
            self.btn_acao.clicked.disconnect()
            self.btn_acao.clicked.connect(self.exportar_workspace)
        else:
            QMessageBox.information(self, "Result", "No cavities found by P2Rank.")
            self.restaurar_botao()

    def exportar_workspace(self):
        if self.aba_origem:
            residuos_ignorar = self._obter_residuos_ignorar()
            cavidades_limpas = []
            for cav in getattr(self, 'resultados_salvos', []):
                c_copy = dict(cav)
                c_copy["raw_res"] = [r for r in cav.get("raw_res", []) if r not in residuos_ignorar]
                cavidades_limpas.append(c_copy)

            self.aba_origem.cavidades_p2rank = cavidades_limpas
            if hasattr(self.aba_origem, 'arvore_lateral') and hasattr(self.aba_origem.arvore_lateral, 'adicionar_cavidades'):
                self.aba_origem.arvore_lateral.adicionar_cavidades(cavidades_limpas)
            from menubar.edit_menu import visualizacao
            visualizacao.atualizar_visual(self.aba_origem)
        self.accept()

    def ao_dar_erro_ia(self, mensagem_erro):
        QMessageBox.critical(self, "Execution Error", f"Failed to run P2Rank:\n{mensagem_erro}")
        self.restaurar_botao()

    def restaurar_botao(self):
        self.btn_acao.setText("Detect Cavities")
        self.btn_acao.setEnabled(True)
        self.btn_acao.setStyleSheet("QPushButton { font-weight: bold; font-size: 14px; background-color: #2b78e4; color: white; border-radius: 5px; }")
