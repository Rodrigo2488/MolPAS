import urllib.request
from PyQt6.QtWidgets import QInputDialog, QMessageBox, QApplication
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from menubar.file_menu.registro import RegistroMolecula

class PdbDownloadWorker(QThread):
    sucesso = pyqtSignal(str, str)
    erro = pyqtSignal(str, str)

    def __init__(self, codigo):
        super().__init__()
        self.codigo = codigo

    def run(self):
        url = f"https://files.rcsb.org/view/{self.codigo}.pdb"
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'MolPAS/1.0'})
            with urllib.request.urlopen(req, timeout=20) as resposta:
                conteudo = resposta.read().decode('utf-8')
            self.sucesso.emit(self.codigo, conteudo)
        except Exception as e:
            self.erro.emit(self.codigo, str(e))

def online_pdb(window):
    codigo_pdb, ok = QInputDialog.getText(
        window, 
        "Import from the PDB (RCSB)", 
        "Enter the PDB code (e.g., 1BNA):"
    )
    if not (ok and codigo_pdb.strip()):
        return []

    codigo = codigo_pdb.strip().upper()
    nome_aba = f"{codigo} (Online)"
    
    # 1. Cria a janela do 3Dmol imediatamente e ativa a bolinha de carregamento
    from viewer.view import Molecule3DViewer
    status_msg = f"Downloading {codigo} from RCSB PDB..."
    aba_3d = Molecule3DViewer([], status_carregando=status_msg)
    window.protein_view(nome_aba, aba_3d)
    aba_3d.mostrar_carregando(status_msg)
    QApplication.processEvents()

    # 2. Worker para baixar em segundo plano sem travar a interface
    worker = PdbDownloadWorker(codigo)
    aba_3d._worker = worker

    def ao_sucesso(cod, conteudo):
        aba_3d.mostrar_carregando("Rendering 3D model...")
        reg = RegistroMolecula(
            id=0,
            nome=cod,
            formato='pdb',
            caminho=f"RCSB Server ({cod})",
            conteudo=conteudo,
            num_modelos=1
        )
        aba_3d.inserir_moleculas([reg])

    def ao_erro(cod, erro_msg):
        window.fechar_aba_especifica(aba_3d)
        QMessageBox.warning(
            window,
            "Download Error",
            f"Could not download '{cod}'.\nCheck your internet connection or if the PDB code is valid."
        )

    worker.sucesso.connect(ao_sucesso)
    worker.erro.connect(ao_erro)
    worker.start()
    return []
