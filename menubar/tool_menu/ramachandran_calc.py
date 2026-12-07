import math
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple

@dataclass
class ResiduoRamachandran:
    chain: str
    resn: str
    resi: int
    phi: float
    psi: float
    categoria: str      # 'Favoured', 'Allowed', 'Outlier'
    regiao: str         # 'Alpha-Helix', 'Beta-Sheet', 'Left-Helix', 'Other'
    tipo_res: str       # 'General', 'Glycine', 'Proline'

# Calcula o produto vetorial entre dois vetores 3D
def _vetor_prod_vetorial(u: Tuple[float, float, float], v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (u[1]*v[2] - u[2]*v[1], u[2]*v[0] - u[0]*v[2], u[0]*v[1] - u[1]*v[0])

# Calcula o produto escalar entre dois vetores 3D
def _vetor_prod_escalar(u: Tuple[float, float, float], v: Tuple[float, float, float]) -> float:
    return u[0]*v[0] + u[1]*v[1] + u[2]*v[2]

# Calcula a norma de um vetor 3D
def _vetor_norma(v: Tuple[float, float, float]) -> float:
    return math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2])

# Calcula a distancia euclidiana entre dois pontos 3D
def _distancia_3d(p1: Tuple[float, float, float], p2: Tuple[float, float, float]) -> float:
    return math.sqrt((p1[0]-p2[0])**2 + (p1[1]-p2[1])**2 + (p1[2]-p2[2])**2)

# Calcula o angulo diedro entre 4 atomos em graus (-180 a +180)
def calcular_diedro(p1: Tuple[float, float, float], p2: Tuple[float, float, float],
                    p3: Tuple[float, float, float], p4: Tuple[float, float, float]) -> float:
    b1 = (p2[0]-p1[0], p2[1]-p1[1], p2[2]-p1[2])
    b2 = (p3[0]-p2[0], p3[1]-p2[1], p3[2]-p2[2])
    b3 = (p4[0]-p3[0], p4[1]-p3[1], p4[2]-p3[2])

    n1 = _vetor_prod_vetorial(b1, b2)
    n2 = _vetor_prod_vetorial(b2, b3)

    norma_b2 = _vetor_norma(b2)
    if norma_b2 < 1e-6:
        return 0.0

    b2_u = (b2[0]/norma_b2, b2[1]/norma_b2, b2[2]/norma_b2)
    n1_x_n2 = _vetor_prod_vetorial(n1, n2)

    x = _vetor_prod_escalar(n1, n2)
    y = _vetor_prod_escalar(n1_x_n2, b2_u)

    rad = math.atan2(y, x)
    return round(math.degrees(rad), 2)

# Classifica o residuo nas zonas de Ramachandran padrao
def classificar_ramachandran(resn: str, phi: float, psi: float) -> Tuple[str, str, str]:
    resn_u = resn.strip().upper()
    if resn_u == 'GLY':
        tipo = 'Glycine'
        # Glicina eh simetrica, permitida em ambos os lados
        if ((-110 <= phi <= -30 and -75 <= psi <= -10) or (30 <= phi <= 110 and 10 <= psi <= 75)):
            return 'Favoured', 'Alpha-Helix', tipo
        if ((-180 <= phi <= -45 and (70 <= psi <= 180 or -180 <= psi <= -160)) or
            (45 <= phi <= 180 and (-180 <= psi <= -70 or 160 <= psi <= 180))):
            return 'Favoured', 'Beta-Sheet', tipo
        if ((-140 <= phi <= -20 and -95 <= psi <= 20) or (20 <= phi <= 140 and -20 <= psi <= 95) or
            (-180 <= phi <= -30 and (50 <= psi <= 180 or -180 <= psi <= -140)) or
            (30 <= phi <= 180 and (-180 <= psi <= -50 or 140 <= psi <= 180))):
            return 'Allowed', 'Allowed Zone', tipo
        return 'Outlier', 'Disallowed', tipo

    elif resn_u == 'PRO':
        tipo = 'Proline'
        # Prolina tem anel rigido restringindo phi entre -95 e -35
        if -85 <= phi <= -45 and -60 <= psi <= -15:
            return 'Favoured', 'Alpha-Helix', tipo
        if -90 <= phi <= -45 and (110 <= psi <= 180 or -180 <= psi <= -160):
            return 'Favoured', 'Beta-Sheet', tipo
        if -110 <= phi <= -30 and (-80 <= psi <= 0 or 90 <= psi <= 180 or -180 <= psi <= -150):
            return 'Allowed', 'Allowed Zone', tipo
        return 'Outlier', 'Disallowed', tipo

    else:
        tipo = 'General'
        # Residuos padrao (Lovell et al. 2003 / MolProbity standard)
        if -100 <= phi <= -35 and -70 <= psi <= -15:
            return 'Favoured', 'Alpha-Helix', tipo
        if -180 <= phi <= -45 and (75 <= psi <= 180 or -180 <= psi <= -165):
            return 'Favoured', 'Beta-Sheet', tipo
        if 35 <= phi <= 90 and 15 <= psi <= 75:
            return 'Favoured', 'Left-Helix', tipo

        # Regioes permitidas estendidas
        if -140 <= phi <= -20 and -90 <= psi <= 10:
            return 'Allowed', 'Alpha-Helix (ext)', tipo
        if -180 <= phi <= -30 and (50 <= psi <= 180 or -180 <= psi <= -150):
            return 'Allowed', 'Beta-Sheet (ext)', tipo
        if 20 <= phi <= 115 and -10 <= psi <= 95:
            return 'Allowed', 'Left-Helix (ext)', tipo
        return 'Outlier', 'Disallowed', tipo

# Extrai os angulos phi e psi de uma proteina em formato PDB
def extrair_angulos_diedros_pdb(conteudo_pdb: str) -> List[ResiduoRamachandran]:
    cadeias: Dict[str, Dict[int, Dict[str, Tuple[float, float, float]]]] = {}
    nomes_res: Dict[Tuple[str, int], str] = {}

    for l in conteudo_pdb.splitlines():
        if l.startswith("ATOM") and len(l) >= 54:
            nome_atomo = l[12:16].strip().upper()
            if nome_atomo in ("N", "CA", "C", "O"):
                resn = l[17:20].strip().upper()
                chain = l[21].strip() or "A"
                try:
                    resi = int(l[22:26].strip())
                    x = float(l[30:38])
                    y = float(l[38:46])
                    z = float(l[46:54])
                except ValueError:
                    continue

                if chain not in cadeias:
                    cadeias[chain] = {}
                if resi not in cadeias[chain]:
                    cadeias[chain][resi] = {}

                cadeias[chain][resi][nome_atomo] = (x, y, z)
                nomes_res[(chain, resi)] = resn

    resultado: List[ResiduoRamachandran] = []

    for chain, residuos in cadeias.items():
        res_ordenados = sorted(residuos.keys())
        tot_res = len(res_ordenados)

        for i, resi in enumerate(res_ordenados):
            res_atual = residuos[resi]
            if "N" not in res_atual or "CA" not in res_atual or "C" not in res_atual:
                continue

            resn = nomes_res.get((chain, resi), "UNK")
            phi, psi = None, None

            # Calculo de Phi: C(i-1) - N(i) - CA(i) - C(i)
            if i > 0:
                resi_ant = res_ordenados[i - 1]
                res_ant = residuos[resi_ant]
                if "C" in res_ant and _distancia_3d(res_ant["C"], res_atual["N"]) <= 2.1:
                    phi = calcular_diedro(res_ant["C"], res_atual["N"], res_atual["CA"], res_atual["C"])

            # Calculo de Psi: N(i) - CA(i) - C(i) - N(i+1)
            if i < tot_res - 1:
                resi_prox = res_ordenados[i + 1]
                res_prox = residuos[resi_prox]
                if "N" in res_prox and _distancia_3d(res_atual["C"], res_prox["N"]) <= 2.1:
                    psi = calcular_diedro(res_atual["N"], res_atual["CA"], res_atual["C"], res_prox["N"])

            if phi is not None and psi is not None:
                cat, reg, tipo_r = classificar_ramachandran(resn, phi, psi)
                resultado.append(ResiduoRamachandran(
                    chain=chain,
                    resn=resn,
                    resi=resi,
                    phi=phi,
                    psi=psi,
                    categoria=cat,
                    regiao=reg,
                    tipo_res=tipo_r
                ))

    return resultado

# Calcula percentuais agregados das categorias
def calcular_estatisticas(residuos: List[ResiduoRamachandran]) -> Dict[str, float]:
    tot = len(residuos)
    if tot == 0:
        return {"total": 0, "favoured": 0.0, "allowed": 0.0, "outliers": 0.0, "favoured_count": 0, "allowed_count": 0, "outliers_count": 0}

    fav = sum(1 for r in residuos if r.categoria == 'Favoured')
    allw = sum(1 for r in residuos if r.categoria == 'Allowed')
    out = sum(1 for r in residuos if r.categoria == 'Outlier')

    return {
        "total": tot,
        "favoured_count": fav,
        "allowed_count": allw,
        "outliers_count": out,
        "favoured": round((fav / tot) * 100, 1),
        "allowed": round((allw / tot) * 100, 1),
        "outliers": round((out / tot) * 100, 1)
    }
