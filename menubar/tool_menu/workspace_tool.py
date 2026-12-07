from PyQt6.QtCore import Qt

def gerenciar_workspace(window):
    if hasattr(window, 'workspace') and window.workspace is not None:
        
        # 1. Se o painel estiver escondido (fechado no X), nós o mostramos
        if window.workspace.isHidden():
            window.workspace.show()
            
        # 2. Se ele estiver flutuando como uma janela solta (undocked),
        # nós desativamos a flutuação.
        if window.workspace.isFloating():
            window.workspace.setFloating(False)
            
        # 3. Forçamos o encaixe na doca esquerda para garantir que volte
        # exatamente para a posição original, mesmo se tiver sido movido para a direita.
        window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, window.workspace)
            
        # 4. Traz o painel para o foco da tela
        window.workspace.raise_()