import re
import unicodedata
from dataclasses import dataclass, field

# Limpa caracteres especiais mantendo apenas letras, numeros, _, -, ,, .
def sanitizar_nome(nome: str) -> str:
    if not nome:
        return "Molecule"
    nome_norm = unicodedata.normalize('NFKD', str(nome)).encode('ASCII', 'ignore').decode('ASCII')
    nome_limpo = re.sub(r'[^a-zA-Z0-9_\-,\.]', '_', nome_norm)
    nome_limpo = re.sub(r'_+', '_', nome_limpo).strip('_')
    return nome_limpo or "Molecule"

# Estrutura padronizada para catalogar qualquer arquivo molecular lido
@dataclass
class RegistroMolecula:
    id: int
    nome: str
    formato: str
    caminho: str
    conteudo: str
    biblioteca: bool = False
    num_modelos: int = 1
    metadados: dict = field(default_factory=dict)
    categoria: str = ""
