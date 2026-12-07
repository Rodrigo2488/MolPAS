import os
from PyQt6.QtCore import QSettings
from PyQt6.QtGui import QAction

MAX_RECENTES = 5 

def adicionar_recente(window, caminho):
    settings = QSettings("MolPAS", "Configuracoes")
    recentes = settings.value("arquivos_recentes", [])
    
    # 1. BLINDAGEM DO PYQT6: Garante que o dado seja sempre uma lista do Python
    if recentes is None:
        recentes = []
    elif isinstance(recentes, str):
        recentes = [recentes]
    else:
        recentes = list(recentes)
        
    if caminho in recentes:
        recentes.remove(caminho)
        
    recentes.insert(0, caminho)
    recentes = recentes[:MAX_RECENTES] 
    
    settings.setValue("arquivos_recentes", recentes)
    atualizar_menu_recentes(window)

def atualizar_menu_recentes(window):
    if not hasattr(window, 'recent_menu'):
        return
        
    window.recent_menu.clear() 
    
    settings = QSettings("MolPAS", "Configuracoes")
    recentes = settings.value("arquivos_recentes", [])
    
    # Repete a blindagem na hora de ler
    if recentes is None:
        recentes = []
    elif isinstance(recentes, str):
        recentes = [recentes]
    else:
        recentes = list(recentes)
        
    # Filtra: Só exibe arquivos que ainda existem de verdade na sua máquina
    arquivos_validos = [caminho for caminho in recentes if os.path.exists(caminho)]
    
    if not arquivos_validos:
        acao_vazia = QAction("Nenhum arquivo recente", window)
        acao_vazia.setEnabled(False) # Deixa cinza (desabilitado)
        window.recent_menu.addAction(acao_vazia)
        return

    for caminho in arquivos_validos:
        nome_arquivo = os.path.basename(caminho)
        acao = QAction(nome_arquivo, window)
        acao.setToolTip(caminho) 
        
        acao.triggered.connect(lambda checked, p=caminho: abrir_arquivo_recente(window, p))
        window.recent_menu.addAction(acao)

def abrir_arquivo_recente(window, caminho):
    # Importacoes feitas aqui dentro para evitar erros de referencia circular
    from menubar.file_menu.open_file import open_file
    from viewer.view import Molecule3DViewer

    # Manda o caminho direto, desempacotando moleculas e destino
    moleculas, destino = open_file(window, caminho_direto=caminho)

    if moleculas:
        aba_atual = window.central_tabs.currentWidget() if (hasattr(window, 'central_tabs') and window.central_tabs.count() > 0) else None
        if destino == 'current' and isinstance(aba_atual, Molecule3DViewer):
            arvore = getattr(aba_atual, 'arvore_lateral', None)
            if arvore: arvore.blockSignals(True)
            aba_atual.inserir_moleculas(moleculas)
            if arvore: arvore.blockSignals(False)
        else:
            if len(moleculas) == 1:
                nome_aba = moleculas[0].nome
            elif all(getattr(m, 'categoria', '') == 'Ligands' for m in moleculas):
                nome_aba = f"Library ({len(moleculas)})"
            else:
                nome_aba = f"Complex ({len(moleculas)})"
            aba_3d = Molecule3DViewer(moleculas)
            window.protein_view(nome_aba, aba_3d)

        adicionar_recente(window, caminho)