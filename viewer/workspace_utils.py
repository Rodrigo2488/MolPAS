import sys
import io
from PyQt6.QtCore import Qt
from rdkit import (Chem, rdBase)
from contextlib import contextmanager

def extrair_ligantes_da_arvore(arvore):
    ligantes_encontrados = []
    
    if hasattr(arvore, 'root_item') and arvore.root_item.text(0) == "Compounds":
        for i in range(arvore.root_item.childCount()):
            filho = arvore.root_item.child(i)
            ligantes_encontrados.append(filho.text(0))
        return ligantes_encontrados

    for i in range(arvore.topLevelItemCount()):
        item_raiz = arvore.topLevelItem(i)
        if item_raiz.text(0) == "Ligands":
            for j in range(item_raiz.childCount()):
                filho = item_raiz.child(j)
                nome_texto = filho.text(0)
                dado_item = filho.data(0, Qt.ItemDataRole.UserRole)
                if isinstance(dado_item, dict) and ('model' in dado_item or 'hetflag' in dado_item):
                     ligantes_encontrados.append(nome_texto)
            break
            
    return ligantes_encontrados

rdBase.LogToPythonStderr()

@contextmanager
def capturar_erros_rdkit():
    velho_stderr = sys.stderr
    captura = io.StringIO()
    sys.stderr = captura
    try:
        yield captura
    finally:
        sys.stderr = velho_stderr

def parse_string_to_mol(texto_puro, dicionario_metadados=None, formato=""):
    mol = None
    texto = texto_puro.rstrip() if texto_puro else ""
    dicionario_metadados = dicionario_metadados or {}
    formato = formato.lower() if formato else ""
    
    if not texto:
        if "smiles" in dicionario_metadados:
            mol = Chem.MolFromSmiles(dicionario_metadados["smiles"].strip())
        return mol

    def reconstruir_mol2_customizado(texto_mol2):
        from rdkit.Geometry import Point3D
        
        rw_mol = Chem.RWMol()
        conf = Chem.Conformer()
        linhas = texto_mol2.splitlines()
        
        modo = None
        idx_map = {} 
        
        for linha in linhas:
            linha = linha.strip()
            if not linha: continue
            
            if linha.startswith('@<TRIPOS>ATOM'):
                modo = 'ATOM'
                continue
            elif linha.startswith('@<TRIPOS>BOND'):
                modo = 'BOND'
                continue
            elif linha.startswith('@<TRIPOS>'):
                modo = None
                continue
                
            # 1. Extração de Átomos e Coordenadas
            if modo == 'ATOM':
                partes = linha.split()
                if len(partes) >= 6:
                    id_tripos = partes[0]
                    simbolo = partes[5].split('.')[0].capitalize() 
                    if simbolo == 'Hn': simbolo = 'H' 
                    
                    atom = Chem.Atom(simbolo)
                    
                    # Preserva a carga original se existir no arquivo
                    if len(partes) >= 9:
                        atom.SetProp("_TriposPartialCharge", partes[8])
                        
                    idx_rdkit = rw_mol.AddAtom(atom)
                    idx_map[id_tripos] = idx_rdkit
                    
                    x, y, z = float(partes[2]), float(partes[3]), float(partes[4])
                    conf.SetAtomPosition(idx_rdkit, Point3D(x, y, z))
                    
            # 2. Extração de Ligações
            elif modo == 'BOND':
                partes = linha.split()
                if len(partes) >= 4:
                    origem = partes[1]
                    destino = partes[2]
                    tipo_tripos = partes[3].lower()
                    
                    if origem in idx_map and destino in idx_map:
                        tipo_rdkit = Chem.BondType.SINGLE
                        if tipo_tripos == '2': tipo_rdkit = Chem.BondType.DOUBLE
                        elif tipo_tripos == '3': tipo_rdkit = Chem.BondType.TRIPLE
                        elif tipo_tripos == 'ar': tipo_rdkit = Chem.BondType.AROMATIC
                        
                        rw_mol.AddBond(idx_map[origem], idx_map[destino], tipo_rdkit)
        
        # 3. Montagem Final e Sanitização
        rw_mol.AddConformer(conf, assignId=True)
        mol_construida = rw_mol.GetMol()
        
        try:
            # Tenta sanitizar normalmente
            Chem.SanitizeMol(mol_construida)
        except:

            try:
                from rdkit.Chem import rdDetermineBonds
                mol_simples = rw_mol.GetMol()
                for bond in mol_simples.GetBonds():
                    bond.SetBondType(Chem.BondType.SINGLE)
                    bond.SetIsAromatic(False)
                for atom in mol_simples.GetAtoms():
                    atom.SetIsAromatic(False)
                
                rdDetermineBonds.DetermineConnectivity(mol_simples)
                rdDetermineBonds.DetermineBondOrders(mol_simples)
                mol_construida = mol_simples
            except:
                pass
                
        return mol_construida

    # 1. Tentativa Direta pelo Formato Conhecido
    if formato in ['mol', 'sdf']:
        mol = Chem.MolFromMolBlock(texto, sanitize=True)
        if not mol: mol = Chem.MolFromMolBlock(texto, sanitize=False)
    elif formato == 'mol2':
        mol = reconstruir_mol2_customizado(texto) # CHAMA O SEU RECONSTRUTOR!
    elif formato in ['pdb', 'pdbqt']:
        mol = Chem.MolFromPDBBlock(texto, sanitize=True)
        if not mol: mol = Chem.MolFromPDBBlock(texto, sanitize=False)

    # 2. Fallback: Se falhou, tenta adivinhar pelas assinaturas
    if not mol:
        if "V2000" in texto or "V3000" in texto or "M  END" in texto:
            texto_limpo = texto.replace('$$$$', '').strip()
            mol = Chem.MolFromMolBlock(texto_limpo, sanitize=True)
            if not mol: mol = Chem.MolFromMolBlock(texto_limpo, sanitize=False)
        elif "@<TRIPOS>" in texto:
            mol = reconstruir_mol2_customizado(texto) 
        elif texto.startswith("ATOM") or texto.startswith("HETATM") or "COMPND" in texto:
            mol = Chem.MolFromPDBBlock(texto, sanitize=True)
            if not mol: mol = Chem.MolFromPDBBlock(texto, sanitize=False)
        elif "\n" not in texto:
            mol = Chem.MolFromSmiles(texto)

    # 3. Fallback Metadados
    if not mol and "smiles" in dicionario_metadados:
        mol = Chem.MolFromSmiles(dicionario_metadados["smiles"].strip())

    if mol:
        mol.UpdatePropertyCache(strict=False)
        
    return mol


# EXTRAÇÃO PRINCIPAL
def extrair_mol_rdkit(nome_ligante, aba_atual):
    mol = None
    arvore = getattr(aba_atual, 'arvore_lateral', None)
    dado_item = None
    
    if not arvore:
        return None, "Erro: Árvore lateral não encontrada."

    if hasattr(arvore, 'root_item') and arvore.root_item.text(0) == "Compounds":
        for j in range(arvore.root_item.childCount()):
            if arvore.root_item.child(j).text(0) == nome_ligante:
                dado_item = arvore.root_item.child(j).data(0, Qt.ItemDataRole.UserRole)
                break
    else:
        for i in range(arvore.topLevelItemCount()):
            pai = arvore.topLevelItem(i)
            if pai.text(0) == "Ligands":
                for j in range(pai.childCount()):
                    if pai.child(j).text(0) == nome_ligante:
                        dado_item = pai.child(j).data(0, Qt.ItemDataRole.UserRole)
                        break
                break

    with capturar_erros_rdkit() as log_rdkit:
        
        if hasattr(arvore, 'catalogo') and isinstance(dado_item, int):
            try:
                mol_registro = arvore.catalogo[dado_item]
                conteudo = getattr(mol_registro, 'conteudo', '')
                metadados = getattr(mol_registro, 'metadados', {})
                formato_lib = getattr(mol_registro, 'formato', 'sdf') # Descobre o formato
                
                mol = parse_string_to_mol(conteudo, metadados, formato=formato_lib)
            except Exception as e:
                pass

        elif hasattr(arvore, 'registros') and dado_item is not None:
            conteudo_puro = None
            formato = None
            model_index = dado_item.get('model', -1) if isinstance(dado_item, dict) else dado_item

            try:
                if 0 <= model_index < len(arvore.registros):
                    registro_atual = arvore.registros[model_index]
                    conteudo_puro = registro_atual.conteudo
                    formato = registro_atual.formato.lower()
            except Exception as e:
                pass

            if conteudo_puro and formato:
                if formato in ['pdb', 'pdbqt'] and isinstance(dado_item, dict) and 'hetflag' in dado_item:
                    partes = nome_ligante.split()
                    if len(partes) >= 2 and ":" in partes[1]:
                        resn = partes[0]
                        chain = partes[1].split(":")[0]
                        resi = partes[1].split(":")[1]
                        
                        bloco_ligante = [linha for linha in conteudo_puro.splitlines() if linha.startswith("HETATM") and linha[17:20].strip() == resn and (linha[21].strip() or "A") == chain and linha[22:26].strip() == resi]
                        
                        if bloco_ligante:
                            mol = parse_string_to_mol("\n".join(bloco_ligante))
                else:
                    mol = parse_string_to_mol(conteudo_puro, formato=formato)
                    if mol is None and hasattr(registro_atual, 'caminho') and registro_atual.caminho:
                        try:
                            caminho = registro_atual.caminho
                            if formato in ['mol', 'sdf']:
                                mol = Chem.MolFromMolFile(caminho, sanitize=False)
                            elif formato == 'mol2':
                                mol = Chem.MolFromMol2File(caminho, sanitize=False)
                        except:
                            pass

    erros_capturados = log_rdkit.getvalue().strip()
    return mol, erros_capturados

def extrair_proteinas_da_arvore(arvore):
    proteinas_encontradas = []
    registros = getattr(arvore, 'registros', [])

    if not registros and hasattr(arvore, 'parent'):
        pai = arvore.parent()
        if hasattr(pai, 'registros'):
            registros = pai.registros
            
    if not registros:
        return []

    for i in range(arvore.topLevelItemCount()):
        item_raiz = arvore.topLevelItem(i)
        if item_raiz.text(0) in ["Proteins", "Receptors", "Macromolecules"]:
            for j in range(item_raiz.childCount()):
                filho = item_raiz.child(j)
                dado_item = filho.data(0, Qt.ItemDataRole.UserRole)
                
                idx = -1
                if isinstance(dado_item, dict) and 'model' in dado_item:
                    idx = dado_item['model']
                elif isinstance(dado_item, int):
                    idx = dado_item
                    
                if 0 <= idx < len(registros):
                    reg = registros[idx]
                    if reg not in proteinas_encontradas:
                        proteinas_encontradas.append(reg)
            break 
            
    if not proteinas_encontradas:
        for reg in registros:
            tipo = getattr(reg, 'tipo', '').upper()
            formato = getattr(reg, 'formato', '').lower()
            
            if tipo in ['PROTEINA', 'RECEPTOR', 'MACROMOLECULA'] or (formato == 'pdb' and tipo != 'LIGANTE'):
                if reg not in proteinas_encontradas:
                    proteinas_encontradas.append(reg)
                    
    return proteinas_encontradas