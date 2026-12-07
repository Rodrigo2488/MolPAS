from typing import Tuple
from dataclasses import dataclass

@dataclass
class RMSDConfig:
    """Scientific parameters for molecular RMSD alignment and calculation.
    
    Attributes:
        align: If True, superimposes 3D coordinates of probe onto reference (Kabsch least-squares rotation).
               If False (default for docking benchmarks like CASF/DUD-E), computes in-situ pose RMSD without roto-translation.
        heavy_atoms_only: If True, computes RMSD exclusively over heavy atoms (standard in medicinal chemistry).
        symmetry: If True, evaluates topological automorphisms (chemical symmetry) to find the minimum RMSD.
        max_matches: Maximum symmetry permutations to evaluate for symmetric groups/rings.
        check_chirality: If True, audits stereocenters for chiral inversion between reference and probe.
    """
    align: bool = False              # Default: In-situ pose RMSD (docking benchmark standard)
    heavy_atoms_only: bool = True    # Use only heavy atoms (standard in medicinal chemistry and docking)
    symmetry: bool = True            # Account for chemical symmetry / topological automorphisms via RDKit
    max_matches: int = 1000          # Maximum symmetry permutations to evaluate
    check_chirality: bool = True     # Audit stereocenters for chiral inversion


@dataclass
class RMSDResult:
    """Structured result of a molecular RMSD calculation."""
    rmsd: float
    max_deviation: float        # Maximum atomic displacement (d_max in Ångströms)
    aligned_atoms: int          # Number of atoms actually evaluated in RMSD
    total_atoms: int            # Total atoms in working molecule (after H removal if heavy_only)
    total_atoms_raw: int        # Total atoms in original molecule (including hydrogens)
    method_used: str
    interpretation: str
    status_color: str
    ref_block: str
    aligned_prb_block: str
    ref_format: str
    prb_format: str
    is_aligned: bool = False
    chiral_inverted: bool = False
    is_identical: bool = False
    error_message: str = ""


def _interpretar_rmsd(rmsd_val: float, is_aligned: bool) -> Tuple[str, str]:
    """Retorna interpretação científica rigorosa do RMSD conforme o modo de cálculo."""
    if is_aligned:
        if rmsd_val <= 2.0:
            return "≤ 2.0 Å: High conformational shape similarity (superimposed)", "#28a745"
        elif rmsd_val <= 4.0:
            return "2.0 – 4.0 Å: Moderate conformational deviation (superimposed)", "#fd7e14"
        else:
            return "> 4.0 Å: Distinct conformations (superimposed)", "#dc3545"
    else:
        if rmsd_val <= 2.0:
            return "≤ 2.0 Å: Successful docking pose (CASF/DUD-E benchmark standard)", "#28a745"
        elif rmsd_val <= 4.0:
            return "2.0 – 4.0 Å: Moderate pose deviation (partial binding pocket drift)", "#fd7e14"
        else:
            return "> 4.0 Å: Divergent docking pose (docking failure / alternative site)", "#dc3545"
