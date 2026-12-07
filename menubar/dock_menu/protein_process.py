import os
import sys
import math
import tempfile
import subprocess
from io import StringIO
from pdbfixer import PDBFixer
from openmm.app import PDBFile
from PyQt6.QtCore import (QThread, pyqtSignal)
from menubar.dock_menu.protein_cofactor import processar_cofatores_pdbqt


class WorkerProteinPrep(QThread):
    sinal_log = pyqtSignal(str, str)
    sinal_progresso = pyqtSignal(int, str)
    sinal_concluido = pyqtSignal(dict)
    sinal_erro = pyqtSignal(str)

    def __init__(self, proteina, parametros):
        super().__init__()
        self.proteina = proteina
        self.parametros = parametros
        self._cancelado = False

    def cancelar(self):
        self._cancelado = True

    def run(self):
        try:
            self.sinal_log.emit(f"Starting preparation for {self.proteina.nome}...", "#1e5aab")
            self.sinal_progresso.emit(15, "Cleaning up structure...")
            linhas_pdb = self.proteina.conteudo.splitlines()

            linhas_proteina = []
            grupos_cofatores = {}
            aguas_removidas, ligantes_removidos, altlocs_removidos = 0, 0, 0

            cofatores_selecionados = set(self.parametros.get('cofatores_selecionados', []))

            altloc_por_residuo = {}
            for l in linhas_pdb:
                if (l.startswith("ATOM") or l.startswith("HETATM")) and len(l) >= 26:
                    al = l[16].strip()
                    if al:
                        k = (l[21], l[22:26].strip())
                        if k not in altloc_por_residuo:
                            altloc_por_residuo[k] = al

            for linha in linhas_pdb:
                if linha.startswith("ATOM") or linha.startswith("HETATM") or linha.startswith("TER"):
                    if len(linha) < 26:
                        linhas_proteina.append(linha)
                        continue

                    if linha.startswith("ATOM") or linha.startswith("HETATM"):
                        alt_loc = linha[16].strip()
                        if alt_loc:
                            chave_res = (linha[21], linha[22:26].strip())
                            altloc_alvo = altloc_por_residuo.get(chave_res, 'A')
                            if alt_loc != altloc_alvo:
                                altlocs_removidos += 1
                                continue
                            else:
                                linha = linha[:16] + ' ' + linha[17:]

                    is_hetatm = linha.startswith("HETATM")
                    res_name = linha[17:20].strip()
                    chain = linha[21]
                    res_seq = linha[22:26].strip()

                    if self.parametros.get('chain', 'ALL') != "ALL" and chain != self.parametros['chain']:
                        continue
                    if self.parametros.get('remove_water', True) and res_name in ["HOH", "WAT", "H2O", "DOD"]:
                        aguas_removidas += 1
                        continue

                    if is_hetatm:
                        chave_cof = (chain, res_name, res_seq)
                        if chave_cof in cofatores_selecionados:
                            grupos_cofatores.setdefault(chave_cof, []).append(linha)
                        else:
                            ligantes_removidos += 1
                    else:
                        linhas_proteina.append(linha)

            pdb_proteina_str = "\n".join(linhas_proteina)

            self.sinal_log.emit(f" + Removed {aguas_removidas} waters & {ligantes_removidos} ligand atoms.", "black")
            if grupos_cofatores:
                self.sinal_log.emit(f" + Retained {len(grupos_cofatores)} cofactor(s) for rigid receptor integration.", "black")

            if self._cancelado:
                return

            with tempfile.TemporaryDirectory() as tmpdir:
                repaired_receptor_only = os.path.join(tmpdir, "repaired_receptor_only.pdb")
                out_pdbqt_receptor = os.path.join(tmpdir, "prepared_receptor.pdbqt")

                # Reparo da Proteína via PDBFixer
                self.sinal_progresso.emit(40, "Repairing protein via PDBFixer...")
                self.sinal_log.emit(" + PDBFixer: Identifying missing atoms & loops...", "black")
                fixer = PDBFixer(pdbfile=StringIO(pdb_proteina_str))
                fixer.findMissingResidues()
                fixer.findMissingAtoms()
                fixer.addMissingAtoms()

                self.sinal_log.emit(" + PDBFixer: Adding polar hydrogens (pH 7.4)...", "black")
                fixer.addMissingHydrogens(7.4)

                with open(repaired_receptor_only, 'w') as f:
                    PDBFile.writeFile(fixer.topology, fixer.positions, f)

                with open(repaired_receptor_only, 'r') as f:
                    linhas_fixer = f.readlines()

                coords_ca, coords_oxt = {}, {}
                for l in linhas_fixer:
                    if l.startswith("ATOM"):
                        res_key = (l[21], l[22:26].strip())
                        at_name = l[12:16].strip()
                        if at_name == "CA":
                            coords_ca[res_key] = (float(l[30:38]), float(l[38:46]), float(l[46:54]))
                        elif at_name == "OXT":
                            coords_oxt[res_key] = (float(l[30:38]), float(l[38:46]), float(l[46:54]))

                chaves_oxt_clashing = set()
                for k, p_oxt in coords_oxt.items():
                    if k in coords_ca:
                        p_ca = coords_ca[k]
                        dist = math.sqrt((p_oxt[0]-p_ca[0])**2 + (p_oxt[1]-p_ca[1])**2 + (p_oxt[2]-p_ca[2])**2)
                        if dist < 2.0:
                            chaves_oxt_clashing.add(k)

                if chaves_oxt_clashing:
                    linhas_filtradas = [
                        l for l in linhas_fixer
                        if not (l.startswith("ATOM") and l[12:16].strip() == "OXT" and (l[21], l[22:26].strip()) in chaves_oxt_clashing)
                    ]
                    with open(repaired_receptor_only, 'w') as f:
                        f.writelines(linhas_filtradas)

                if self._cancelado:
                    return

                # Processamento isolado de cofatores
                pdbqt_cofator_str = ""
                if grupos_cofatores:
                    self.sinal_progresso.emit(60, "Processing selected cofactors...")
                    pdbqt_cofator_str = processar_cofatores_pdbqt(grupos_cofatores, self.sinal_log)

                if self._cancelado:
                    return

                self.sinal_progresso.emit(75, "Generating Receptor PDBQT via Meeko...")
                self.sinal_log.emit(" + Meeko Engine: Calculating partial charges...", "black")

                cmd = ["mk_prepare_receptor", "-i", repaired_receptor_only, "--write_pdbqt", out_pdbqt_receptor]
                candidatos_mk = [
                    os.path.join(getattr(sys, '_MEIPASS', ''), "mk_prepare_receptor.exe"),
                    os.path.join(os.path.dirname(sys.executable), "mk_prepare_receptor.exe"),
                    os.path.join(getattr(sys, '_MEIPASS', ''), "bin", "mk_prepare_receptor.exe"),
                    os.path.join(os.path.dirname(sys.executable), "bin", "mk_prepare_receptor.exe")
                ]
                for c in candidatos_mk:
                    if os.path.exists(c):
                        cmd[0] = c
                        break

                flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
                res_proc = None
                try:
                    res_proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True, creationflags=flags)
                except Exception:
                    pass

                # Fallback direto via Python se binário CLI não estiver disponível
                if not os.path.exists(out_pdbqt_receptor):
                    try:
                        from meeko.cli import mk_prepare_receptor
                        argv_bkp = sys.argv
                        sys.argv = ["mk_prepare_receptor", "-i", repaired_receptor_only, "--write_pdbqt", out_pdbqt_receptor]
                        mk_prepare_receptor.main()
                        sys.argv = argv_bkp
                    except Exception:
                        pass

                if os.path.exists(out_pdbqt_receptor):
                    with open(out_pdbqt_receptor, "r") as f:
                        pdbqt_proteina_str = f.read()
                    self.sinal_log.emit(" + Meeko Engine: Protein preparation successful!", "#388e3c")
                else:
                    log_falha = (res_proc.stdout.strip() + "\n" + res_proc.stderr.strip()) if res_proc else "Executable not found and module fallback failed."
                    raise FileNotFoundError(f"Meeko failed to write PDBQT. Log:\n{log_falha}")

                pdbqt_final_str = pdbqt_proteina_str.strip()

                if pdbqt_cofator_str:
                    ultimo_serial = 0
                    for linha in pdbqt_final_str.splitlines():
                        if linha.startswith(("ATOM", "HETATM")):
                            try:
                                s = int(linha[6:11].strip())
                                if s > ultimo_serial:
                                    ultimo_serial = s
                            except ValueError:
                                pass

                    linhas_cof_ajustadas = []
                    for linha in pdbqt_cofator_str.strip().splitlines():
                        if linha.startswith(("ATOM", "HETATM")):
                            ultimo_serial += 1
                            nova_linha = f"HETATM{ultimo_serial:>5}" + linha[11:]
                            linhas_cof_ajustadas.append(nova_linha)
                        else:
                            linhas_cof_ajustadas.append(linha)

                    pdbqt_final_str += "\nTER\n" + "\n".join(linhas_cof_ajustadas)

                pdbqt_final_str += "\nTER\n"

            self.sinal_progresso.emit(100, "Preparation Complete!")
            repaired_pdb_str = ""
            if os.path.exists(repaired_receptor_only):
                with open(repaired_receptor_only, 'r') as f:
                    repaired_pdb_str = f.read()
            resultados = {
                "nome_original": self.proteina.nome,
                "pdbqt_payload": pdbqt_final_str,
                "repaired_pdb": repaired_pdb_str,
                "cofatores_mantidos": list(grupos_cofatores.keys())
            }
            self.sinal_concluido.emit(resultados)

        except subprocess.CalledProcessError as e:
            self.sinal_log.emit(" ! Meeko Engine failed.", "#d32f2f")
            if e.stderr:
                self.sinal_log.emit(e.stderr.strip(), "#d32f2f")
            self.sinal_erro.emit("Meeko process aborted.")
        except Exception as e:
            import traceback
            traceback.print_exc()
            self.sinal_erro.emit(f"Error: {str(e)}")
