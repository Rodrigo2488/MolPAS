from PyQt6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor
from PyQt6.QtWidgets import QMenu
from PyQt6.QtCore import Qt
from menubar.edit_menu import visualizacao

# ==========================================================
# 1. FÁBRICAS DE ÍCONES
# ==========================================================
def criar_icone_cor(cor_hex):
    pixmap = QPixmap(16, 16)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setBrush(QColor(cor_hex))
    painter.setPen(QColor(100, 100, 100)) # Borda cinza
    painter.drawRect(0, 0, 15, 15)
    painter.end()
    return QIcon(pixmap)

def criar_icone_multicolorido():
    pixmap = QPixmap(16, 16)
    painter = QPainter(pixmap)
    painter.fillRect(0, 0, 8, 8, QColor("#FF0000"))
    painter.fillRect(8, 0, 8, 8, QColor("#00FF00"))
    painter.fillRect(0, 8, 8, 8, QColor("#0000FF"))
    painter.fillRect(8, 8, 8, 8, QColor("#FFFF00"))
    painter.setPen(QColor(100, 100, 100))
    painter.drawRect(0, 0, 15, 15)
    painter.end()
    return QIcon(pixmap)


# ==========================================================
# 2. FUNÇÕES PARA ALTERAR CORES NO 3DMOL (JAVASCRIPT)
# ==========================================================
def obter_aba_atual(app):
    if not hasattr(app, 'central_tabs') or app.central_tabs.count() == 0: return None
    aba = app.central_tabs.currentWidget()
    if hasattr(aba, 'page'): return aba
    if hasattr(aba, 'viewer') and hasattr(aba.viewer, 'page'): return aba
    return None

def aplicar_cor_proteina(app, cor_hex, registrar=True):
    aba = obter_aba_atual(app)
    if not aba: return
    if registrar:
        from menubar.edit_menu import historico
        antiga = getattr(aba, 'cor_ativa_proteina', 'original')
        if cor_hex != antiga:
            historico.registrar_undo(aba, 'color', {'alvo': 'protein', 'anterior': antiga, 'novo': cor_hex})
    aba.cor_ativa_proteina = cor_hex
    visualizacao.atualizar_visual(aba)

def aplicar_cor_ligante(app, cor_hex, registrar=True):
    aba = obter_aba_atual(app)
    if not aba: return
    if registrar:
        from menubar.edit_menu import historico
        antiga = getattr(aba, 'cor_ativa_ligante', 'original')
        if cor_hex != antiga:
            historico.registrar_undo(aba, 'color', {'alvo': 'ligand', 'anterior': antiga, 'novo': cor_hex})
    aba.cor_ativa_ligante = cor_hex
    visualizacao.atualizar_visual(aba)

def aplicar_cor_fundo(app, cor_hex, registrar=True):
    aba = obter_aba_atual(app)
    if not aba: return
    if registrar:
        from menubar.edit_menu import historico
        antiga = getattr(aba, 'cor_ativa_fundo', 'original')
        if cor_hex != antiga:
            historico.registrar_undo(aba, 'color', {'alvo': 'background', 'anterior': antiga, 'novo': cor_hex})
    aba.cor_ativa_fundo = cor_hex

    hex_final = "#FFFFFF" if cor_hex == "original" else cor_hex

    js = f"""
    (() => {{
        try {{
            window.molpasBgColor = '{hex_final}';
            if (document.body) document.body.style.backgroundColor = '{hex_final}';
            var el = document.getElementById('viewer_3D');
            if (el) el.style.backgroundColor = '{hex_final}';
            var v = window.visualizador || window.viewer;
            if (v && typeof v.setBackgroundColor === 'function') {{
                v.setBackgroundColor('{hex_final}');
                v.render();
                return 'SUCCESS_VIEWER_RENDERED';
            }}
            return 'SUCCESS_EL_ONLY';
        }} catch(e) {{
            return 'ERR:' + e.message;
        }}
    }})()
    """
    pg = aba.page() if hasattr(aba, 'page') else (aba.viewer.page() if hasattr(aba, 'viewer') and hasattr(aba.viewer, 'page') else None)
    if pg:
        def _cb_retorno(resultado):
            pass
        pg.runJavaScript(js, _cb_retorno)


# ==========================================================
# 3. CONSTRUÇÃO DOS MENUS DE COR
# ==========================================================
def criar_submenu_color(app):
    color_submenu = QMenu("Color", app)
    
    # Lista mestra de cores. Fica fácil adicionar mais depois!
    lista_cores = [
        ("Original", "original"),
        ("White", "#FFFFFF"),
        ("Gray", "#808080"),
        ("Black", "#000000"),
        ("Blue", "#0000FF"),
        ("Green", "#00FF00"),
        ("Yellow", "#FFFF00"),
        ("Red", "#FF0000")
    ]
    
    # Um dicionário com os três submenus e as funções correspondentes
    alvos = {
        "Protein": aplicar_cor_proteina,
        "Ligand": aplicar_cor_ligante,
        "Background": aplicar_cor_fundo
    }
    
    # O "Mágica" do Python: Criamos os 3 menus em um loop limpo!
    for nome_alvo, funcao_acao in alvos.items():
        submenu = QMenu(nome_alvo, app)
        
        for nome_cor, hex_code in lista_cores:
            icone = criar_icone_multicolorido() if hex_code == "original" else criar_icone_cor(hex_code)
            acao = QAction(icone, nome_cor, app)
            
            # O parâmetro default (c=hex_code, f=funcao_acao) no lambda garante 
            # que a cor certa vá para a função certa quando o botão for clicado no futuro
            acao.triggered.connect(lambda checked, c=hex_code, f=funcao_acao: f(app, c))
            
            submenu.addAction(acao)
            
        color_submenu.addMenu(submenu)
        
    return color_submenu