def obter_aba_atual(app):
    if not hasattr(app, 'central_tabs') or app.central_tabs.count() == 0:
        return None
    aba = app.central_tabs.currentWidget()
    return aba if hasattr(aba, 'page') else None

def _js_legenda(titulo, max_val, mid_val, min_val, gradiente):
    return f"""
    let old = document.getElementById('molpas-legend');
    if (old) old.remove();
    let leg = document.createElement('div');
    leg.id = 'molpas-legend';
    leg.style.cssText = 'position:absolute;bottom:20px;left:20px;z-index:1000;background:rgba(255,255,255,0.85);padding:10px 14px;border-radius:6px;font-family:Arial,sans-serif;font-size:12px;color:#000;box-shadow:0 2px 5px rgba(0,0,0,0.2);pointer-events:none;';
    leg.innerHTML = '<strong>{titulo}</strong><div style="display:flex;align-items:stretch;margin-top:6px;"><div style="display:flex;flex-direction:column;justify-content:space-between;height:110px;margin-right:8px;text-align:right;"><span>{max_val}</span><span>{mid_val}</span><span>{min_val}</span></div><div style="width:16px;border-radius:2px;border:1px solid #999;background:{gradiente};"></div></div>';
    document.body.appendChild(leg);
    """

def limpar_superficies(app, registrar=True):
    aba = obter_aba_atual(app)
    if not aba:
        return
    if registrar:
        from menubar.edit_menu import historico
        antiga = getattr(aba, 'tipo_superficie_ativa', None)
        if antiga:
            historico.registrar_undo(aba, 'surface', {'anterior': antiga, 'novo': None})
    aba.tipo_superficie_ativa = None
    aba.superficie_ativa = False
    js = """
    (function() {
        if (typeof viewer !== 'undefined') { viewer.removeAllSurfaces(); viewer.render(); }
        let leg = document.getElementById('molpas-legend');
        if (leg) leg.remove();
    })();
    """
    aba.page().runJavaScript(js)

def gerar_superficie_molecular(app, registrar=True):
    aba = obter_aba_atual(app)
    if not aba:
        return
    if registrar:
        from menubar.edit_menu import historico
        antiga = getattr(aba, 'tipo_superficie_ativa', None)
        if antiga != 'molecular':
            historico.registrar_undo(aba, 'surface', {'anterior': antiga, 'novo': 'molecular'})
    aba.tipo_superficie_ativa = 'molecular'
    aba.superficie_ativa = True
    js = """
    (function() {
        if (typeof viewer === 'undefined') return;
        viewer.removeAllSurfaces();
        let leg = document.getElementById('molpas-legend');
        if (leg) leg.remove();
        let m = viewer.getModel();
        if (m && m.selectedAtoms({hetflag: false}).length > 0) {
            viewer.addSurface($3Dmol.SurfaceType.VDW, {opacity: 0.6, color: 'lightgray'}, {hetflag: false});
            viewer.render();
        }
    })();
    """
    aba.page().runJavaScript(js)

def gerar_superficie_hidrofobica(app, registrar=True):
    aba = obter_aba_atual(app)
    if not aba:
        return
    if registrar:
        from menubar.edit_menu import historico
        antiga = getattr(aba, 'tipo_superficie_ativa', None)
        if antiga != 'hydrophobic':
            historico.registrar_undo(aba, 'surface', {'anterior': antiga, 'novo': 'hydrophobic'})
    aba.tipo_superficie_ativa = 'hydrophobic'
    aba.superficie_ativa = True
    leg_js = _js_legenda('Hydrophobicity', ' 4.5', ' 0.0', '-4.5', 'linear-gradient(to bottom, #ff8000, #ffffff, #32cd32)')
    js = f"""
    (function() {{
        if (typeof viewer === 'undefined') return;
        viewer.removeAllSurfaces();
        let m = viewer.getModel();
        if (!m) return;
        let atoms = m.selectedAtoms({{hetflag: false}});
        if (atoms.length === 0) return;
        const kdScale = {{'ILE':4.5,'VAL':4.2,'LEU':3.8,'PHE':2.8,'CYS':2.5,'MET':1.9,'ALA':1.8,'GLY':-0.4,'THR':-0.7,'SER':-0.8,'TRP':-0.9,'TYR':-1.3,'PRO':-1.6,'HIS':-3.2,'GLU':-3.5,'GLN':-3.5,'ASP':-3.5,'ASN':-3.5,'LYS':-3.9,'ARG':-4.5}};
        let colorMap = {{}};
        for (let res in kdScale) {{
            let val = kdScale[res], r = 255, g = 255, b = 255;
            if (val > 0) {{
                let t = val / 4.5; g = Math.floor(255 - 127 * t); b = Math.floor(255 - 255 * t);
            }} else {{
                let t = Math.abs(val) / 4.5; r = Math.floor(255 - 205 * t); g = Math.floor(255 - 50 * t); b = Math.floor(255 - 205 * t);
            }}
            colorMap[res] = "#" + (1 << 24 | r << 16 | g << 8 | b).toString(16).slice(1);
        }}
        viewer.addSurface($3Dmol.SurfaceType.VDW, {{opacity: 0.85, colorscheme: {{prop: 'resn', map: colorMap}}}}, {{hetflag: false}});
        viewer.render();
        {leg_js}
    }})();
    """
    aba.page().runJavaScript(js)

def gerar_superficie_eletrostatica(app, registrar=True):
    aba = obter_aba_atual(app)
    if not aba:
        return
    if registrar:
        from menubar.edit_menu import historico
        antiga = getattr(aba, 'tipo_superficie_ativa', None)
        if antiga != 'electrostatic':
            historico.registrar_undo(aba, 'surface', {'anterior': antiga, 'novo': 'electrostatic'})
    aba.tipo_superficie_ativa = 'electrostatic'
    aba.superficie_ativa = True
    leg_js = _js_legenda('Electrostatics', '+1.0', ' 0.0', '-1.0', 'linear-gradient(to bottom, #0000ff, #ffffff, #ff0000)')
    js = f"""
    (function() {{
        if (typeof viewer === 'undefined') return;
        viewer.removeAllSurfaces();
        let m = viewer.getModel();
        if (!m) return;
        let atoms = m.selectedAtoms({{hetflag: false}});
        if (atoms.length === 0) return;
        atoms.forEach(function(a) {{
            a.charge_proxy = 0.0;
            if ((a.resn === 'ASP' || a.resn === 'GLU') && a.elem === 'O') a.charge_proxy = -1.0;
            else if ((a.resn === 'ARG' || a.resn === 'LYS' || a.resn === 'HIS') && a.elem === 'N') a.charge_proxy = 1.0;
            if (a.atom === 'O') a.charge_proxy = -0.4;
            if (a.atom === 'N') a.charge_proxy = 0.4;
            if (a.charge_proxy === 0.0) {{
                if (a.elem === 'O') a.charge_proxy = -0.2;
                if (a.elem === 'N') a.charge_proxy = 0.2;
            }}
        }});
        viewer.addSurface($3Dmol.SurfaceType.VDW, {{
            opacity: 0.85,
            colorscheme: {{prop: 'charge_proxy', gradient: 'rwb', min: -1.0, max: 1.0}}
        }}, {{hetflag: false}});
        viewer.render();
        {leg_js}
    }})();
    """
    aba.page().runJavaScript(js)
