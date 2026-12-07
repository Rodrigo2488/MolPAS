import math
import traceback
from PyQt6.QtCore import QThread, pyqtSignal
from menubar.dock_menu.ligand_repair import reparar_ligante
from viewer.workspace_utils import extrair_mol_rdkit

try:
    from rdkit import Chem
    from rdkit.Chem import AllChem
    HAS_RDKIT = True
except ImportError:
    HAS_RDKIT = False

try:
    from meeko import MoleculePreparation
    HAS_MEEKO = True
except ImportError:
    HAS_MEEKO = False


class WorkerMeeko(QThread):
    sinal_log = pyqtSignal(str, str)
    sinal_progresso = pyqtSignal(int, str)
    sinal_concluido = pyqtSignal(list)
    sinal_erro = pyqtSignal(str)

    def __init__(self, aba_atual, parametros):
        super().__init__()
        self.aba_atual = aba_atual
        self.parametros = parametros
        self._cancelado = False

    def cancelar(self):
        self._cancelado = True

    def run(self):
        ligantes_selecionados = self.parametros['ligantes']
        total = len(ligantes_selecionados)
        resultados_pdbqt = []

        self.sinal_progresso.emit(5, "Initializing engines...")

        try:
            for idx, nome_lig in enumerate(ligantes_selecionados):
                if self._cancelado:
                    self.sinal_log.emit("Worker received cancellation signal. Stopping...", "#d32f2f")
                    break

                passo_base = int((idx / total) * 90) + 5
                self.sinal_log.emit(f"--- Processing Ligand [{idx+1}/{total}]: {nome_lig} ---", "#1e5aab")
                self.sinal_progresso.emit(passo_base, f"Processing {nome_lig}...")

                try:
                    mol, erro = extrair_mol_rdkit(nome_lig, self.aba_atual)
                    if mol is None:
                        raise ValueError(f"Error extracting molecule: {erro}")

                    formato_origem = "pdb"
                    arvore = getattr(self.aba_atual, 'arvore_lateral', None)

                    if hasattr(self.aba_atual, 'registros'):
                        for reg in self.aba_atual.registros:
                            nome_na_arvore = f"{reg.nome}.{reg.formato}"
                            if reg.nome == nome_lig or nome_na_arvore == nome_lig:
                                formato_origem = reg.formato.lower()
                                break
                    elif arvore and hasattr(arvore, 'catalogo'):
                        for reg in arvore.catalogo:
                            if reg.nome == nome_lig:
                                formato_origem = reg.formato.lower()
                                break

                    if formato_origem in ['pdb', 'pdbqt']:
                        self.sinal_log.emit(f" + Format '{formato_origem.upper()}': Attempting structural repair...", "#ff9800")
                        mol_reparada, sucesso = reparar_ligante(mol, nome_residuo=nome_lig)
                        if sucesso:
                            mol = mol_reparada
                            self.sinal_log.emit("   -> Success: Bond orders reconstructed.", "#388e3c")
                        else:
                            self.sinal_log.emit("   -> Warning: Repair failed. Proceeding with original topology.", "#d32f2f")

                        self.sinal_log.emit(" + Verifying structure properties...", "black")
                        mol.UpdatePropertyCache(strict=False)
                        Chem.SanitizeMol(mol, catchErrors=True)

                    self.sinal_log.emit(" + RDKit: Checking/Adding polar hydrogens...", "black")
                    try:
                        mol = Chem.AddHs(mol, addCoords=True)
                    except Exception as e:
                        self.sinal_log.emit(f"   -> Warning during AddHs: {str(e)}. Proceeding...", "#ff9800")

                    if mol.GetNumConformers() == 0 or not mol.GetConformer().Is3D():
                        self.sinal_log.emit("   -> WARNING: Molecule is 2D! Generating 3D conformer with ETKDGv3...", "#ff5722")
                        AllChem.EmbedMolecule(mol, AllChem.ETKDGv3())
                        if mol.GetNumConformers() > 0:
                            self.sinal_log.emit("   -> Minimizing energy via Force Field (MMFF94/UFF)...", "black")
                            try:
                                if AllChem.MMFFOptimizeMolecule(mol, maxIters=500) != 0:
                                    AllChem.UFFOptimizeMolecule(mol, maxIters=500)
                            except Exception:
                                try:
                                    AllChem.UFFOptimizeMolecule(mol, maxIters=500)
                                except Exception:
                                    pass

                    if self.parametros.get('preserve_charges', False):
                        self.sinal_log.emit(" + Meeko: Preserving input partial charges...", "black")
                        cargas_encontradas = False
                        props_busca = ['_TriposPartialCharge', 'MULLIKEN_CHARGE', 'PARTIAL_CHARGE', 'CHARGE', 'charge', 'PartialCharge']

                        for atom in mol.GetAtoms():
                            carga_val = 0.0
                            for prop in props_busca:
                                if atom.HasProp(prop):
                                    try:
                                        val = float(atom.GetProp(prop))
                                        if not (math.isnan(val) or math.isinf(val)) and val != 0.0:
                                            carga_val = val
                                            cargas_encontradas = True
                                            break
                                    except Exception:
                                        pass
                            atom.SetDoubleProp('_GasteigerCharge', carga_val)

                        if not cargas_encontradas:
                            self.sinal_log.emit("   -> WARNING: No partial charges found in input file! Atoms set to 0.00.", "#ff9800")
                            self.sinal_log.emit("   -> TIP: Export with quantum charges or choose 'Compute Gasteiger Charges'.", "#ff9800")
                    else:
                        self.sinal_log.emit(" + RDKit: Computing Gasteiger partial charges...", "black")
                        try:
                            AllChem.ComputeGasteigerCharges(mol)
                        except Exception as e:
                            self.sinal_log.emit(f"   -> Warning during charges: {str(e)}", "#ff9800")

                        for atom in mol.GetAtoms():
                            carga_val = 0.0
                            try:
                                if atom.HasProp('_GasteigerCharge'):
                                    val = float(atom.GetProp('_GasteigerCharge'))
                                    if not (math.isnan(val) or math.isinf(val)):
                                        carga_val = val
                            except Exception:
                                pass
                            atom.SetDoubleProp('_GasteigerCharge', carga_val)

                    self.sinal_log.emit(" + Meeko: Detecting rotatable bonds and formatting to PDBQT...", "black")
                    meeko_kwargs = {}

                    if self.parametros.get('rigid_macro'):
                        meeko_kwargs['rigid_macrocycles'] = True
                    if self.parametros.get('rigid_amides'):
                        meeko_kwargs['rigidify_bonds_smarts'] = ["[CX3](=O)[NX3]"]
                        meeko_kwargs['rigidify_bonds_indices'] = [(0, 2)]

                    prep = MoleculePreparation(**meeko_kwargs)
                    preparations = prep.prepare(mol)

                    if isinstance(preparations, list) and len(preparations) > 0:
                        from meeko import PDBQTWriterLegacy
                        setup = preparations[0]
                        pdbqt_string, is_ok, err_msg = PDBQTWriterLegacy.write_string(setup)
                        if not is_ok:
                            raise RuntimeError(f"Meeko formatting error: {err_msg}")
                    else:
                        pdbqt_string = prep.write_pdbqt_string()

                    if not pdbqt_string or not pdbqt_string.strip():
                        raise RuntimeError("Meeko generated an empty PDBQT. Ligand topology or valences are invalid.")

                    self.sinal_log.emit(f"   -> Success! Generated PDBQT with {len(pdbqt_string.splitlines())} lines.", "#388e3c")

                    resultados_pdbqt.append({
                        'nome_original': nome_lig,
                        'pdbqt': pdbqt_string,
                        'mol_rdkit': mol
                    })

                except Exception as erro_quimico:
                    self.sinal_log.emit(f"   -> FAILED: {str(erro_quimico)}", "#d32f2f")
                    self.sinal_log.emit("   -> Skipping this ligand. Check terminal for unhandled structural errors.", "#ff9800")
                    continue

            if not self._cancelado:
                self.sinal_progresso.emit(100, "All valid ligands processed!")
                self.sinal_concluido.emit(resultados_pdbqt)

        except Exception as e:
            tb = traceback.format_exc()
            self.sinal_erro.emit(f"System Error: {str(e)}\n\n{tb}")
