from PyQt6.QtCore import Qt

# Monta os nós de cavidades preditas na arvore
def montar_nos_cavidades(arvore, lista_cavidades):
    raiz_cav = arvore._raiz("Cavities")
    for i in reversed(range(raiz_cav.childCount())):
        raiz_cav.removeChild(raiz_cav.child(i))

    for cav in lista_cavidades:
        nome_cavidade = f"Cavity {cav.get('id', '?')} ({cav.get('sasa', 0)} Å²)"
        filtros_or = [
            {"chain": r.split('_')[0], "resi": int(r.split('_')[1]) if r.split('_')[1].isdigit() else r.split('_')[1], "hetflag": False}
            for r in cav.get("raw_res", []) if len(r.split('_')) == 2
        ]
        dados_3dmol = {"or": filtros_or} if filtros_or else None
        no_cav = arvore._check(raiz_cav, nome_cavidade, dados_3dmol)
        no_cav.setCheckState(0, Qt.CheckState.Unchecked)

    raiz_cav.setExpanded(False)

# Adiciona cavidades na arvore e ativa a primeira
def adicionar_cavidades(arvore, lista_cavidades):
    arvore.cavidades_p2rank = lista_cavidades
    arvore.blockSignals(True)
    montar_nos_cavidades(arvore, lista_cavidades)
    raiz_cav = arvore._raiz("Cavities")
    if raiz_cav.childCount() > 0:
        raiz_cav.setCheckState(0, Qt.CheckState.Checked)
        raiz_cav.child(0).setCheckState(0, Qt.CheckState.Checked)
    arvore.blockSignals(False)
