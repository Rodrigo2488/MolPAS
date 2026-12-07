import numpy as np
from rdkit import Chem
from typing import (Optional, Tuple, List)
from viewer.workspace_utils import parse_string_to_mol
from rdkit.Chem import (rdMolAlign, rdMolTransforms, rdFMCS)
from menubar.tool_menu.rmsd_config import (RMSDConfig, RMSDResult, _interpretar_rmsd)

def _calc_rmsd_numpy(prb: Chem.Mol, ref: Chem.Mol, atom_map: List[Tuple[int, int]]) -> Tuple[float, float]:
    conf_prb = prb.GetConformer()
    conf_ref = ref.GetConformer()
    # atom_map convenção: (prb_idx, ref_idx)
    pts_prb = np.array([conf_prb.GetAtomPosition(p_idx) for p_idx, _ in atom_map])
    pts_ref = np.array([conf_ref.GetAtomPosition(r_idx) for _, r_idx in atom_map])
    diff = pts_prb - pts_ref
    dist_sq = np.sum(diff**2, axis=1)
    rmsd = float(np.sqrt(np.mean(dist_sq)))
    max_dev = float(np.sqrt(np.max(dist_sq))) if len(dist_sq) > 0 else 0.0
    return rmsd, max_dev


def _simplificar_para_esqueleto(mol: Chem.Mol) -> Chem.Mol:
    """Gera uma cópia simplificada da molécula: ligações simples, sem aromaticidade,

    cargas neutralizadas e hidrogênios zerados. Reconcilia diferenças de percepção
    entre arquivos PDB (sem ordens de ligação) e SDF/MOL2 (com ordens e cargas explícitas).
    """
    rw = Chem.RWMol(mol)
    for b in rw.GetBonds():
        b.SetBondType(Chem.BondType.SINGLE)
        b.SetIsAromatic(False)
    for a in rw.GetAtoms():
        a.SetIsAromatic(False)
        a.SetFormalCharge(0)
        a.SetNumExplicitHs(0)
        a.SetNoImplicit(False)
    m = rw.GetMol()
    try:
        Chem.SanitizeMol(m, sanitizeOps=Chem.SANITIZE_NONE)
    except Exception:
        pass
    return m


def _mapear_via_mcs(prb_work: Chem.Mol, ref_work: Chem.Mol, total_atoms: int) -> Optional[List[Tuple[int, ...]]]:
    """Fallback robusto via Maximum Common Substructure (MCS) baseado em elementos químicos.

    Permite mapear átomos 1-para-1 mesmo se houver discrepâncias graves de conectividade no PDB.
    """
    try:
        mcs = rdFMCS.FindMCS(
            [prb_work, ref_work],
            atomCompare=rdFMCS.AtomCompare.CompareElements,
            bondCompare=rdFMCS.BondCompare.CompareAny,
            ringMatchesRingOnly=False,
            completeRingsOnly=False,
            timeout=5
        )
        if mcs.numAtoms == total_atoms:
            mcs_mol = Chem.MolFromSmarts(mcs.smartsString)
            prb_m = prb_work.GetSubstructMatch(mcs_mol)
            ref_m = ref_work.GetSubstructMatch(mcs_mol)
            if prb_m and ref_m and len(prb_m) == total_atoms and len(ref_m) == total_atoms:
                ref_to_prb = {ref_m[k]: prb_m[k] for k in range(total_atoms)}
                return [tuple(ref_to_prb[i] for i in range(total_atoms))]
    except Exception:
        pass
    return None


def _verificar_inversao_quiral(ref_mol: Chem.Mol, prb_mol: Chem.Mol, atom_map: List[Tuple[int, int]]) -> bool:
    """Verifica se algum centro estereogênico teve quiralidade invertida entre referência e probe."""
    try:
        centers_ref = dict(Chem.FindMolChiralCenters(ref_mol, includeUnassigned=False))
        centers_prb = dict(Chem.FindMolChiralCenters(prb_mol, includeUnassigned=False))
        if not centers_ref or not centers_prb:
            return False

        map_dict = {r_idx: p_idx for p_idx, r_idx in atom_map}
        for r_idx, r_tag in centers_ref.items():
            p_idx = map_dict.get(r_idx)
            if p_idx in centers_prb:
                if centers_prb[p_idx] != r_tag:
                    return True
    except Exception:
        pass
    return False


def _parse_mol_with_hs(conteudo: str, formato: str) -> Optional[Chem.Mol]:
    """Lê a molécula preservando hidrogênios explícitos presentes no arquivo original."""
    fmt = formato.lower() if formato else ""
    mol = None
    if fmt in ['sdf', 'mol']:
        mol = Chem.MolFromMolBlock(conteudo, sanitize=True, removeHs=False)
        if not mol:
            mol = Chem.MolFromMolBlock(conteudo, sanitize=False, removeHs=False)
    elif fmt in ['pdb', 'pdbqt']:
        mol = Chem.MolFromPDBBlock(conteudo, sanitize=True, removeHs=False)
        if not mol:
            mol = Chem.MolFromPDBBlock(conteudo, sanitize=False, removeHs=False)
    if not mol:
        mol = parse_string_to_mol(conteudo, formato=formato)
    return mol


def calcular_rmsd(ref_registro, prb_registro, config: Optional[RMSDConfig] = None) -> RMSDResult:
    """Calcula o RMSD científico entre duas conformações ou poses da MESMA molécula.

    Formula: RMSD = sqrt( (1/N) * sum(|| r1_i - r2_i ||^2) )
    Suporta modo In-situ (Pose RMSD para validação de docking) e Kabsch (superposição 3D).
    Preserva hidrogênios integrais na exportação da estrutura alinhada.
    """
    if config is None:
        config = RMSDConfig()

    ref_mol = _parse_mol_with_hs(ref_registro.conteudo, formato=ref_registro.formato)
    prb_mol = _parse_mol_with_hs(prb_registro.conteudo, formato=prb_registro.formato)

    if ref_mol is None:
        raise ValueError(
            f"Could not parse reference structure '{ref_registro.nome}' with RDKit.\n"
            f"Verify that the file format is valid."
        )
    if prb_mol is None:
        raise ValueError(
            f"Could not parse target structure '{prb_registro.nome}' with RDKit.\n"
            f"Verify that the file format is valid."
        )

    if ref_mol.GetNumConformers() == 0:
        raise ValueError(f"Reference molecule '{ref_registro.nome}' has no 3D coordinates.")
    if prb_mol.GetNumConformers() == 0:
        raise ValueError(f"Target molecule '{prb_registro.nome}' has no 3D coordinates.")

    total_ref_raw = ref_mol.GetNumAtoms()
    total_prb_raw = prb_mol.GetNumAtoms()

    # Tratamento de auto-RMSD (mesma estrutura selecionada)
    e_mesmo_conteudo = (ref_registro.conteudo == prb_registro.conteudo and
                        ref_registro.formato == prb_registro.formato)

    if config.heavy_atoms_only:
        ref_work = Chem.RemoveHs(ref_mol)
        prb_work = Chem.RemoveHs(prb_mol)
    else:
        ref_work = Chem.Mol(ref_mol)
        prb_work = Chem.Mol(prb_mol)

    total_ref = ref_work.GetNumAtoms()
    total_prb = prb_work.GetNumAtoms()

    # Validação de número de átomos
    if total_ref != total_prb:
        if not config.heavy_atoms_only:
            ref_heavy = Chem.RemoveHs(ref_mol).GetNumAtoms()
            prb_heavy = Chem.RemoveHs(prb_mol).GetNumAtoms()
            if ref_heavy == prb_heavy:
                h_ref = total_ref - ref_heavy
                h_prb = total_prb - prb_heavy
                raise ValueError(
                    f"Hydrogen count mismatch:\n\n"
                    f"  • '{ref_registro.nome}': {h_ref} hydrogens (total: {total_ref})\n"
                    f"  • '{prb_registro.nome}': {h_prb} hydrogens (total: {total_prb})\n\n"
                    f"To calculate RMSD including hydrogens, both structures must have explicit hydrogens.\n"
                    f"Tip: Enable 'Heavy atoms only' to calculate over non-hydrogen atoms."
                )

        raise ValueError(
            f"Structural incompatibility (different atom counts):\n\n"
            f"  • Reference '{ref_registro.nome}': {total_ref} {'heavy' if config.heavy_atoms_only else 'total'} atoms\n"
            f"  • Target '{prb_registro.nome}': {total_prb} {'heavy' if config.heavy_atoms_only else 'total'} atoms\n\n"
            f"Standard scientific RMSD is only valid between conformations or poses of the SAME molecule."
        )

    # Caso rápido: auto-comparação exata (mesmo arquivo)
    if e_mesmo_conteudo:
        interp, cor = _interpretar_rmsd(0.0, config.align)
        metodo = "Self-Comparison (Identical File, RMSD = 0.0 Å)"
        return RMSDResult(
            rmsd=0.0,
            max_deviation=0.0,
            aligned_atoms=total_ref,
            total_atoms=total_ref,
            total_atoms_raw=total_ref_raw,
            method_used=metodo,
            interpretation="0.0 Å: Identical structures (self-comparison baseline)",
            status_color="#28a745",
            ref_block=Chem.MolToMolBlock(ref_mol),
            aligned_prb_block=Chem.MolToMolBlock(prb_mol),
            ref_format="sdf",
            prb_format="sdf",
            is_aligned=config.align,
            is_identical=True
        )

    # 1. Correspondência direta de subestrutura
    matches = prb_work.GetSubstructMatches(ref_work, uniquify=False, maxMatches=config.max_matches)

    # 2. Fallback de esqueleto molecular (neutralização de cargas e ordens de ligação)
    if not matches:
        ref_simpl = _simplificar_para_esqueleto(ref_work)
        prb_simpl = _simplificar_para_esqueleto(prb_work)
        matches = prb_simpl.GetSubstructMatches(ref_simpl, uniquify=False, maxMatches=config.max_matches)

    # 3. Fallback de MCS (Maximum Common Substructure) por elemento químico
    if not matches:
        matches = _mapear_via_mcs(prb_work, ref_work, total_ref)

    if not matches:
        raise ValueError(
            f"Both structures have {total_ref} atoms, but represent different chemical compounds "
            f"(connectivity graphs do not match).\n\n"
            f"Standard RMSD requires conformations or poses of the same chemical entity."
        )

    # Seleção do mapeamento atômico
    best_map = None
    min_rms = float('inf')

    if config.symmetry and len(matches) > 1:
        if config.align:
            metodo_str = f"RDKit Kabsch Superposition (Symmetry, {len(matches)} mappings)"
        else:
            metodo_str = f"RDKit In-Situ Pose RMSD (Symmetry, {len(matches)} mappings)"

        for m in matches:
            atom_map = [(m[k], k) for k in range(len(m))]
            if config.align:
                clone = Chem.Mol(prb_work)
                rms = rdMolAlign.AlignMol(clone, ref_work, atomMap=atom_map)
            else:
                rms, _ = _calc_rmsd_numpy(prb_work, ref_work, atom_map)

            if rms < min_rms:
                min_rms = rms
                best_map = atom_map
    else:
        # Quando simetria estiver desativada ou houver apenas 1 match:
        # Testa se o mapeamento identidade por índice é válido
        e_identidade_valida = True
        for i in range(total_ref):
            if prb_work.GetAtomWithIdx(i).GetAtomicNum() != ref_work.GetAtomWithIdx(i).GetAtomicNum():
                e_identidade_valida = False
                break

        if not config.symmetry and e_identidade_valida:
            best_map = [(i, i) for i in range(total_ref)]
            metodo_str = "RDKit Direct Atom Index Mapping (Identity Order)"
        else:
            first_match = matches[0]
            best_map = [(first_match[k], k) for k in range(len(first_match))]
            if config.align:
                metodo_str = "RDKit Kabsch Superposition (First Isomorphic Match)"
            else:
                metodo_str = "RDKit In-Situ Pose RMSD (First Isomorphic Match)"

    # Execução do cálculo final e alinhamento tridimensional
    if config.align and best_map:
        # Extrai a transformação afim 4x4 calculada nos átomos pesados
        rms_val, trans = rdMolAlign.GetAlignmentTransform(prb_work, ref_work, atomMap=best_map)
        # Aplica a rotação/translação tanto ao modelo de trabalho quanto ao ligante completo (com Hs)
        rdMolTransforms.TransformConformer(prb_work.GetConformer(), trans)
        rdMolTransforms.TransformConformer(prb_mol.GetConformer(), trans)
        rmsd_val, max_dev = _calc_rmsd_numpy(prb_work, ref_work, best_map)
    else:
        rmsd_val, max_dev = _calc_rmsd_numpy(prb_work, ref_work, best_map)

    # Auditoria de quiralidade
    chiral_inverted = False
    if config.check_chirality and best_map:
        chiral_inverted = _verificar_inversao_quiral(ref_work, prb_work, best_map)

    interp, cor = _interpretar_rmsd(rmsd_val, config.align)
    aligned_atoms_count = len(best_map) if best_map else total_ref

    # Exportação: prb_mol contém todos os hidrogênios originais e a geometria correta (in-situ ou rotacionada)
    return RMSDResult(
        rmsd=round(rmsd_val, 4),
        max_deviation=round(max_dev, 4),
        aligned_atoms=aligned_atoms_count,
        total_atoms=total_ref,
        total_atoms_raw=max(total_ref_raw, total_prb_raw),
        method_used=metodo_str,
        interpretation=interp,
        status_color=cor,
        ref_block=Chem.MolToMolBlock(ref_mol),
        aligned_prb_block=Chem.MolToMolBlock(prb_mol),
        ref_format="sdf",
        prb_format="sdf",
        is_aligned=config.align,
        chiral_inverted=chiral_inverted,
        is_identical=False
    )
