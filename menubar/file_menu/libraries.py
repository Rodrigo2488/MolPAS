import csv
import rdkit
import logging
from rdkit import Chem
from rdkit.Chem import AllChem
from rdkit import RDLogger
from menubar.file_menu.registro import RegistroMolecula

RDLogger.DisableLog('rdApp.*')
DELIMITADORES_CSV = [',', ';', '\t']

try:
    RDKIT_AVAILABLE = True
except ImportError:
    RDKIT_AVAILABLE = False

# Detecta o delimitador do csv
def delimitador(caminho: str) -> str:
    try:
        with open(caminho, newline='', encoding='utf-8') as f:
            amostra = f.read(4096)
        dialeto = csv.Sniffer().sniff(amostra, delimiters=''.join(DELIMITADORES_CSV))
        return dialeto.delimiter
    except Exception:
        return ','
# RECEBE O REGISTRO COMPLETO SDF
def biblioteca_sdf(registro: RegistroMolecula) -> list:
    moleculas = []
    # SDMolSupplier lê o arquivo de forma inteligente e segura
    fornecedor = Chem.SDMolSupplier(registro.caminho)
    
    for mol in fornecedor:
        # 1. FILTRO ANTI-LIXO: Ignora blocos corrompidos silenciosamente
        if mol is None:
            continue
        # 2. NOME SEGURO
        if mol.HasProp('_Name') and mol.GetProp('_Name').strip():
            compound_name = mol.GetProp('_Name').strip()
        else:
            compound_name = f"Ligante_{len(moleculas) + 1}"

        mol.SetProp('_Name', compound_name)
        # 3. RECONSTRUÇÃO
        clear_block = Chem.MolToMolBlock(mol)
        # 4. EMPACOTAMENTO: Agora usando RegistroMolecula (Correção 4)
        mol_registro = RegistroMolecula(
            id=len(moleculas), # ID provisorio de indice
            nome=compound_name,
            formato='sdf', # Extraímos como sdf (MolBlock)
            caminho=registro.caminho,
            conteudo=clear_block + "\n$$$$\n",
            categoria=registro.categoria,
            biblioteca=False # É uma molécula individual retirada da biblioteca
        )
        moleculas.append(mol_registro)

    return moleculas

# RECEBE O REGISTRO COMPLETO CSV
def biblioteca_csv(registro: RegistroMolecula) -> list:
    moleculas = []
    # Usa a função "delimitador"
    sep = delimitador(registro.caminho)
    
    try:
        with open(registro.caminho, newline='', encoding='utf-8') as csvfile:
            leitor = csv.reader(csvfile, delimiter=sep)
            cabecalhos = next(leitor, [])
            idx_smiles = -1
            idx_id = -1

            for i, coluna in enumerate(cabecalhos):
                col_limpa = coluna.strip().lower()
                if col_limpa == 'smiles':
                    idx_smiles = i
                elif col_limpa == 'id':
                    idx_id = i

            # Se não encontrar a coluna SMILES, aborta silenciosamente
            if idx_smiles == -1:
                return moleculas
            for linha in leitor:
                if len(linha) <= idx_smiles or not linha[idx_smiles].strip():
                    continue
                    
                smiles = linha[idx_smiles].strip()
                mol = Chem.MolFromSmiles(smiles)
                if mol is None:
                    continue
                # Gera estrutura 3d
                mol = Chem.AddHs(mol)
                AllChem.EmbedMolecule(mol, randomSeed=42)

                # 3. NOME SEGURO: Pega do ID ou cria um genérico
                if idx_id != -1 and len(linha) > idx_id and linha[idx_id].strip():
                    compound_name = linha[idx_id].strip()
                else:
                    compound_name = f"Compound_{len(moleculas) + 1}"
                    
                mol.SetProp('_Name', compound_name)
                clear_block = Chem.MolToMolBlock(mol)
                                                 
                # 4. EMPACOTAMENTO: Usando RegistroMolecula
                mol_registro = RegistroMolecula(
                    id=len(moleculas),
                    nome=compound_name,
                    formato='sdf', # Após a geração 3D, salvamos no formato SDF
                    caminho=registro.caminho,
                    conteudo=clear_block + "\n$$$$\n",
                    categoria=registro.categoria,
                    biblioteca=False
                )
                moleculas.append(mol_registro)
                
    except Exception:
        pass
        
    return moleculas

# Seleciona a função de leitura apropriada
def bibliotecas(registro: RegistroMolecula) -> list:
    if registro.formato == 'sdf':
        return biblioteca_sdf(registro)
    
    elif registro.formato == 'csv':
        return biblioteca_csv(registro)
    
    else:
        print(f"[Erro] Formato de biblioteca não suportado: {registro.formato}")
        return []