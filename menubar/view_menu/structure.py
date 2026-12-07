from menubar.edit_menu import visualizacao

# Obtem a aba 3D ativa
def obter_aba_atual(app):
    if not hasattr(app, 'central_tabs') or app.central_tabs.count() == 0: return None
    aba = app.central_tabs.currentWidget()
    if hasattr(aba, 'page'): return aba
    return None

# Muda a representação estrutural da proteína respeitando a visibilidade
def mudar_estilo_proteina(app, estilo, registrar=True):
    aba = obter_aba_atual(app)
    if not aba: return
    if registrar:
        from menubar.edit_menu import historico
        antigo = getattr(aba, 'estilo_ativo_proteina', 'cartoon')
        if estilo != antigo:
            historico.registrar_undo(aba, 'structure', {'alvo': 'protein', 'anterior': antigo, 'novo': estilo})
    aba.estilo_ativo_proteina = estilo
    visualizacao.atualizar_visual(aba)

# Muda a representação estrutural do ligante respeitando a visibilidade
def mudar_estilo_ligante(app, estilo, registrar=True):
    aba = obter_aba_atual(app)
    if not aba: return
    if registrar:
        from menubar.edit_menu import historico
        antigo = getattr(aba, 'estilo_ativo_ligante', 'stick')
        if estilo != antigo:
            historico.registrar_undo(aba, 'structure', {'alvo': 'ligand', 'anterior': antigo, 'novo': estilo})
    aba.estilo_ativo_ligante = estilo
    visualizacao.atualizar_visual(aba)