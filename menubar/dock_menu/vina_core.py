import os
import sys
import math
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from PyQt6.QtCore import QThread, pyqtSignal
from menubar.dock_menu.vina_core2 import executar_vina_run
from menubar.dock_menu.vina_flex import preparar_particionamento_flexivel
from menubar.dock_menu.autogrid_core import precomputar_mapas_ad4
from menubar.dock_menu.docking_reconstruct import separar_linhas_pose

def _extrair_heavy_pdb_e_coords(pdbqt_text, flex_res_list=None):
    """Extrai linhas PDB de átomos pesados do ligante e suas coordenadas (x, y, z)."""
    linhas_lig, _, _ = separar_linhas_pose(pdbqt_text, flex_res_list)
    linhas_pesadas, coords = [], []
    for linha in linhas_lig:
        elem = linha[76:78].strip().upper()
        nome_at = linha[12:16].strip().upper()
        if elem == "H" or (not elem and nome_at.startswith("H")):
            continue
        try:
            coords.append((float(linha[30:38]), float(linha[38:46]), float(linha[46:54])))
            linhas_pesadas.append(linha)
        except ValueError:
            continue
    return linhas_pesadas, coords

def _obter_automorfismos_heavy(linhas_pesadas):
    """Calcula mapeamentos de simetria dos átomos pesados com fallback identidade."""
    n = len(linhas_pesadas)
    if n == 0:
        return []
    try:
        from rdkit import Chem
        mol = Chem.MolFromPDBBlock("\n".join(linhas_pesadas), sanitize=False, removeHs=False)
        if mol and mol.GetNumAtoms() == n:
            matches = mol.GetSubstructMatches(mol, uniquify=False, maxMatches=64)
            if matches:
                return matches
    except Exception:
        pass
    return [tuple(range(n))]

def _calcular_rmsd_poses(coords_a, coords_b, automorfismos):
    """Calcula o menor RMSD 3D sem alinhamento entre duas conformações."""
    n = len(coords_a)
    if n == 0 or n != len(coords_b):
        return float("inf")
    melhor_sq = float("inf")
    for mapa in automorfismos or [tuple(range(n))]:
        soma_sq = 0.0
        for i, j in enumerate(mapa):
            dx, dy, dz = coords_a[i][0] - coords_b[j][0], coords_a[i][1] - coords_b[j][1], coords_a[i][2] - coords_b[j][2]
            soma_sq += dx * dx + dy * dy + dz * dz
            if soma_sq >= melhor_sq:
                break
        if soma_sq < melhor_sq:
            melhor_sq = soma_sq
    return math.sqrt(melhor_sq / n)

class DockingWorker(QThread):
    sinal_log = pyqtSignal(str, str) 
    sinal_progresso_geral = pyqtSignal(int, str) 
    sinal_progresso_batch = pyqtSignal(str, int, int, int) 
    sinal_nova_pose = pyqtSignal(str, int, int, int, float, float, str)
    sinal_script = pyqtSignal(str) 
    sinal_terminal_raw = pyqtSignal(str)
    sinal_finalizado = pyqtSignal(bool) 

    def __init__(self, pacote_docking):
        super().__init__()
        self.pacote = pacote_docking
        self.config = self.pacote["config"]
        self.ligantes = self.pacote["ligantes_selecionados"]
        self.payloads = self.pacote["ligantes_payloads"]
        self._is_running = True 
        self.processos_ativos = set()

    def registrar_processo(self, proc):
        self.processos_ativos.add(proc)

    def remover_processo(self, proc):
        self.processos_ativos.discard(proc) 

    def run(self):
        try:
            self.sinal_log.emit("Starting docking pipeline...", "#333333")
            
            with tempfile.TemporaryDirectory() as temp_dir:
                self.sinal_log.emit("Temporary workspace created.", "#888888")
                
                rec_path = os.path.join(temp_dir, "receptor.pdbqt")
                with open(rec_path, "w", encoding="utf-8") as f:
                    f.write(self.pacote["receptor_payload"])

                flex_path = None
                if self.config.get("flexible_residues_enabled") and self.config.get("flexible_residues"):
                    r_p, f_p = preparar_particionamento_flexivel(
                        temp_dir, self.pacote, self.config["flexible_residues"], self.sinal_log.emit
                    )
                    if r_p and f_p:
                        rec_path, flex_path = r_p, f_p

                lig_paths = {}
                ligantes_validos = []

                for lig in self.ligantes:
                    payload = self.payloads.get(lig) or self.payloads.get(f"{lig}.pdbqt") or self.payloads.get(lig.replace(".pdbqt", "")) or self.payloads.get(f"{lig}.pdb")
                    if not payload:
                        self.sinal_log.emit(f"Error: 3D coordinates not found for '{lig}'. Skipping...", "#d32f2f")
                        continue
                    caminho_lig = os.path.join(temp_dir, f"{lig}.pdbqt")
                    with open(caminho_lig, "w", encoding="utf-8") as f:
                        f.write(payload) 
                    lig_paths[lig] = caminho_lig
                    ligantes_validos.append(lig)
                    
                self.ligantes = ligantes_validos

                maps_prefix = None
                if self.config.get("scoring", "").lower() == "ad4":
                    try:
                        maps_prefix = precomputar_mapas_ad4(
                            temp_dir, rec_path, list(lig_paths.values()), self.config, self.sinal_log.emit
                        )
                    except Exception as e:
                        self.sinal_log.emit(f"AutoGrid4 error: {e}", "#d32f2f")
                        self.sinal_finalizado.emit(False)
                        return

                batch_mode = self.config["concurrent_batch"]
                threads_por_vina = self.config["cpu_threads"]
                total_runs = self.config["runs"]
                
                max_paralelo = 1
                if batch_mode:
                    total_sistema = os.cpu_count() or 4
                    max_paralelo = max(1, total_sistema // threads_por_vina)
                
                self.sinal_log.emit(f"Parallel execution limits: {max_paralelo} concurrent operations (using {threads_por_vina} threads each).", "#2b78e4")
                tarefas = []
                for i in range(0, len(self.ligantes), max_paralelo):
                    lote_ligantes = self.ligantes[i:i + max_paralelo]
                    for run_idx in range(1, total_runs + 1):
                        for lig in lote_ligantes:
                            tarefas.append((lig, lig_paths[lig], run_idx))
                            
                self.total_tarefas = len(tarefas)
                self.tarefas_concluidas = 0
                self.progressos_ativos = {}
                self.acumulador_poses = {lig: [] for lig in self.ligantes}
                self.runs_concluidas_por_ligante = {lig: 0 for lig in self.ligantes}

                def gerenciar_progresso_parcial(lig, run, pct_busca):
                    self.progressos_ativos[(lig, run)] = pct_busca
                    total_parcial = sum(self.progressos_ativos.values()) / 100.0
                    pct_geral = int(((self.tarefas_concluidas + total_parcial) / self.total_tarefas) * 100)
                    pct_geral = min(99, pct_geral)
                    
                    if len(self.ligantes) == 1:
                        self.sinal_progresso_geral.emit(pct_geral, f"Computing {self.ligantes[0]} (Run {self.tarefas_concluidas}/{self.total_tarefas})...")
                    else:
                        self.sinal_progresso_geral.emit(pct_geral, f"Batch Processing: {self.tarefas_concluidas}/{self.total_tarefas} runs completed...")

                with ThreadPoolExecutor(max_workers=max_paralelo) as executor:
                    futuros = {
                        executor.submit(
                            executar_vina_run, 
                            self.config, temp_dir, rec_path, lig, path, run,
                            self.sinal_log.emit, self.sinal_script.emit, self.sinal_progresso_batch.emit,
                            self.sinal_terminal_raw.emit, gerenciar_progresso_parcial,
                            flex_path=flex_path, maps_prefix=maps_prefix,
                            cb_registrar_processo=self.registrar_processo,
                            cb_remover_processo=self.remover_processo
                        ): (lig, run) for (lig, path, run) in tarefas
                    }
                    for futuro in as_completed(futuros):
                        if not self._is_running:
                            executor.shutdown(wait=False, cancel_futures=True)
                            return

                        lig, run = futuros[futuro]
                        if (lig, run) in self.progressos_ativos:
                            del self.progressos_ativos[(lig, run)]

                        try:
                            sucesso, seed, poses = futuro.result()
                            if sucesso:
                                self.sinal_log.emit(f"[{lig}] Run {run} completed successfully.", "#388e3c")
                                for p in poses:
                                    p["run"] = run
                                    p["seed"] = seed
                                    self.acumulador_poses[lig].append(p)
                            else:
                                self.sinal_log.emit(f"[{lig}] Run {run} failed.", "#d32f2f")
                        except Exception as e:
                            self.sinal_log.emit(f"Error in {lig} Run {run}: {str(e)}", "#d32f2f")

                        self.tarefas_concluidas += 1
                        self.runs_concluidas_por_ligante[lig] += 1
                        
                        concluidas_deste = self.runs_concluidas_por_ligante[lig]
                        self.sinal_progresso_batch.emit(lig, concluidas_deste, total_runs, 100)
                        
                        pct = int((self.tarefas_concluidas / self.total_tarefas) * 100)
                        self.sinal_progresso_geral.emit(pct, f"Completed {self.tarefas_concluidas}/{self.total_tarefas} runs.")

                if not self._is_running:
                    return

                self.sinal_log.emit("All AutoDock Vina runs finished! Clustering and selecting best poses...", "#2b78e4")
                self.processar_e_emitir_ranking_final()

            self.sinal_progresso_geral.emit(100, "Docking completed successfully!")
            self.sinal_log.emit("Docking process completed.", "#388e3c")
            self.sinal_finalizado.emit(True)

        except Exception as e:
            self.sinal_log.emit(f"Fatal error in Docking Worker: {str(e)}", "#d32f2f")
            self.sinal_finalizado.emit(False)

    def processar_e_emitir_ranking_final(self):
        max_retornadas = self.config.get("max_poses_returned", 5)
        use_min_rmsd = self.config.get("use_min_rmsd", True)
        min_rmsd = self.config.get("min_rmsd", 1.0)
        use_energy = self.config.get("use_energy_range", True)
        energy_range = self.config.get("energy_range", 3.0)
        flex_res = self.config.get("flexible_residues", []) if self.config.get("flexible_residues_enabled") else []

        for lig in self.ligantes:
            todas_poses = self.acumulador_poses.get(lig, [])
            if not todas_poses:
                continue
            todas_poses.sort(key=lambda x: (x["affinity"], x["run"], x["pose"]))
            melhor_energia = todas_poses[0]["affinity"]

            poses_filtradas = [
                p for p in todas_poses
                if not use_energy or (p["affinity"] - melhor_energia) <= energy_range
            ]

            poses_finais = []
            if use_min_rmsd and poses_filtradas:
                linhas_0, _ = _extrair_heavy_pdb_e_coords(poses_filtradas[0].get("pdbqt_text", ""), flex_res)
                automorfismos = _obter_automorfismos_heavy(linhas_0)
                coords_eleitas = []
                for p in poses_filtradas:
                    if len(poses_finais) >= max_retornadas:
                        break
                    _, coords_p = _extrair_heavy_pdb_e_coords(p.get("pdbqt_text", ""), flex_res)
                    if any(_calcular_rmsd_poses(coords_p, c_el, automorfismos) < min_rmsd for c_el in coords_eleitas):
                        continue
                    poses_finais.append(p)
                    coords_eleitas.append(coords_p)
            else:
                poses_finais = poses_filtradas[:max_retornadas]

            for p in poses_finais:
                self.sinal_nova_pose.emit(
                    lig, p["run"], p["pose"], p["seed"], p["affinity"], p["rmsd"], p["pdbqt_text"]
                )

            self.sinal_log.emit(
                f"[{lig}] Filtered {len(poses_finais)} poses from {len(todas_poses)} total conformations.",
                "#2b78e4"
            )

    def cancelar(self):
        self.parar()

    def parar(self):
        self._is_running = False
        for proc in list(self.processos_ativos):
            try:
                proc.kill()
            except Exception:
                pass
        self.processos_ativos.clear()
