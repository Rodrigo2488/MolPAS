import urllib.request
from rdkit import Chem
from rdkit.Chem import rdDetermineBonds
from rdkit.Chem import AllChem

def precisa_reparo(mol, nome_origem=""):
    """
    Avalia se a molécula precisa de reconstrução de ordens de ligação.
    """
    if mol is None:
        return False
        
    # 1. Se veio explicitamente de um arquivo PDB
    if isinstance(nome_origem, str) and nome_origem.lower().endswith('.pdb'):
        return True
        
    # 2. Heurística Inteligente para ligantes extraídos
    if mol.GetNumAtoms() > 4:
        tipos_ligacao = [bond.GetBondType() for bond in mol.GetBonds()]
        tem_dupla_ou_aromatica = (Chem.rdchem.BondType.DOUBLE in tipos_ligacao) or (Chem.rdchem.BondType.AROMATIC in tipos_ligacao)
        
        # Conta se há hidrogênios (PDBs brutos não têm, SDF/SMILES têm)
        num_h = sum(1 for atom in mol.GetAtoms() if atom.GetAtomicNum() == 1)
        
        # Só manda para o reparo se for puramente simples E não tiver hidrogênios
        if not tem_dupla_ou_aromatica and num_h == 0:
            return True
            
    return False

def obter_template_rcsb(codigo):
    """
    Busca o SDF ideal de um ligante diretamente no banco de dados do RCSB PDB,
    e o prepara removendo os hidrogênios para parear com a cristalografia.
    """
    url = f"https://files.rcsb.org/ligands/view/{codigo}_ideal.sdf"
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'MolPAS/1.0'})
        with urllib.request.urlopen(req, timeout=5) as response:
            sdf_data = response.read().decode('utf-8')
            
            mol_template = Chem.MolFromMolBlock(sdf_data)
            if mol_template:
                # A MÁGICA AQUI: Removemos os H's do template ideal para que a 
                # contagem de átomos "pesados" bata perfeitamente com o PDB.
                return Chem.RemoveHs(mol_template)
                
    except Exception as e:
        print(f"Erro na rede ao buscar template {codigo}: {e}")
        
    return None

def reparar_ligante(mol, nome_residuo=""):
    """
    1º Tenta buscar o template CCD no RCSB PDB para copiar as ordens de ligação perfeitas.
    2º Faz o fallback para adivinhação geométrica 3D se o template falhar.
    """
    # Limpa o nome para pegar apenas o código do ligante (ex: "NAG A:1538" -> "NAG")
    codigo_alvo = ""
    if isinstance(nome_residuo, str) and nome_residuo.strip():
        # Pega a primeira palavra antes de espaços ou sublinhados
        codigo_alvo = nome_residuo.replace('_', ' ').split()[0].upper()

    mol_copia = Chem.Mol(mol)

    # ==========================================
    # TENTATIVA 1: Template RCSB (A prova de balas)
    # ==========================================
    if codigo_alvo and len(codigo_alvo) <= 5: # Códigos PDB têm no máximo 5 caracteres
        template_mol = obter_template_rcsb(codigo_alvo)
        
        if template_mol:
            try:
                # Transfere as ligações e cargas do template ideal para a nossa molécula 3D
                mol_reparada = AllChem.AssignBondOrdersFromTemplate(template_mol, mol_copia)
                return mol_reparada, True
            except:
                pass

    # ==========================================
    # TENTATIVA 2: Fallback Geométrico (Plano B)
    # ==========================================
    try:
        rdDetermineBonds.DetermineConnectivity(mol_copia)
        rdDetermineBonds.DetermineBondOrders(mol_copia)
        return mol_copia, True
        
    except:
        return mol, False