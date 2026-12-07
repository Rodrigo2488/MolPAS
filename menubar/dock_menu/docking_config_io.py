import os
import re

def extrair_dados_cavidades(lista_cavidades):
    """Extrai centros e tamanhos de caixa a partir da lista de cavidades."""
    mapa = {}
    if not lista_cavidades:
        return mapa
    for i, cav in enumerate(lista_cavidades, start=1):
        nome = f"Cavity {cav.get('id', '?')} ({cav.get('sasa', 0)} Å²)"
        c_bruto = str(cav.get("center", "0 0 0"))
        nums_c = re.findall(r'-?\d+\.?\d*', c_bruto)
        if len(nums_c) >= 3:
            cx, cy, cz = float(nums_c[0]), float(nums_c[1]), float(nums_c[2])
        else:
            cx = float(cav.get("center_x", 0.0))
            cy = float(cav.get("center_y", 0.0))
            cz = float(cav.get("center_z", 0.0))
        t_bruto = str(cav.get("box_size", "20.0 20.0 20.0"))
        nums_t = re.findall(r'-?\d+\.?\d*', t_bruto)
        if len(nums_t) >= 3:
            sx, sy, sz = float(nums_t[0]), float(nums_t[1]), float(nums_t[2])
        else:
            sx, sy, sz = 20.0, 20.0, 20.0
        mapa[i] = {"nome": nome, "center": (cx, cy, cz), "size": (sx, sy, sz)}
    return mapa

def coletar_configuracoes(w):
    """Monta o dicionário de configurações a partir dos widgets da UI."""
    return {
        "scoring": w.combo_scoring.currentText(),
        "spacing": w.spin_spacing.value(),
        "exhaustiveness": w.spin_exhaustiveness.value(),
        "center": (w.spin_cx.value(), w.spin_cy.value(), w.spin_cz.value()),
        "size": (w.spin_sx.value(), w.spin_sy.value(), w.spin_sz.value()),
        "runs": w.spin_runs.value(),
        "cpu_threads": w.spin_cpu.value(),
        "concurrent_batch": w.chk_batch.isChecked(),
        "max_poses_run": w.spin_poses_run.value(),
        "max_poses_returned": w.spin_poses_ret.value(),
        "use_energy_range": w.chk_energy.isChecked(),
        "energy_range": w.spin_energy.value(),
        "use_min_rmsd": w.chk_rmsd.isChecked(),
        "min_rmsd": w.spin_rmsd.value(),
        "seed": w.line_seed.text(),
        "flexible_residues_enabled": w.chk_flexible.isChecked(),
        "flexible_residues": getattr(w, 'residuos_flexiveis', []) if w.chk_flexible.isChecked() else [],
        "save_mpas": True,
        "save_table": w.chk_save_table.isChecked(),
        "table_format": w.combo_table_format.currentText(),
        "save_log": w.chk_save_log.isChecked(),
        "log_format": w.combo_log_format.currentText(),
        "save_poses_ext": w.combo_poses_ext.currentText(),
        "save_poses_format": w.combo_poses.currentText(),
        "output_dir": os.path.normpath(w.line_output.text().strip()) if w.line_output.text().strip() else ""
    }

def aplicar_setup_config(w, config):
    """Restaura campos da UI com base em dicionário de setup carregado."""
    if not config:
        return
    if "scoring" in config:
        w.combo_scoring.setCurrentText(config["scoring"])
    if "spacing" in config:
        w.spin_spacing.setValue(config["spacing"])
    if "exhaustiveness" in config:
        w.spin_exhaustiveness.setValue(config["exhaustiveness"])
    if "center" in config:
        cx, cy, cz = config["center"]
        w.spin_cx.setValue(cx); w.spin_cy.setValue(cy); w.spin_cz.setValue(cz)
    if "size" in config:
        sx, sy, sz = config["size"]
        w.spin_sx.setValue(sx); w.spin_sy.setValue(sy); w.spin_sz.setValue(sz)
    if "runs" in config:
        w.spin_runs.setValue(config["runs"])
    if "cpu_threads" in config:
        w.spin_cpu.setValue(config["cpu_threads"])
    if "concurrent_batch" in config:
        w.chk_batch.setChecked(config["concurrent_batch"])
    if "max_poses_run" in config:
        w.spin_poses_run.setValue(config["max_poses_run"])
    if "max_poses_returned" in config:
        w.spin_poses_ret.setValue(config["max_poses_returned"])
    if "use_energy_range" in config:
        w.chk_energy.setChecked(config["use_energy_range"])
    if "energy_range" in config:
        w.spin_energy.setValue(config["energy_range"])
    w.chk_rmsd.setChecked(config.get("use_min_rmsd", True))
    if "min_rmsd" in config:
        w.spin_rmsd.setValue(config["min_rmsd"])
    if "seed" in config:
        w.line_seed.setText(str(config["seed"]))
    if "flexible_residues_enabled" in config:
        w.chk_flexible.setChecked(config["flexible_residues_enabled"])
    if "flexible_residues" in config:
        w.residuos_flexiveis = config["flexible_residues"]
        qtd = len(w.residuos_flexiveis)
        w.btn_select_flex.setText(f"Select Residues ({qtd})" if qtd > 0 else "Select Residues...")
        w.btn_select_flex.setToolTip(f"Flexible: {', '.join(w.residuos_flexiveis)}" if qtd > 0 else "")
    if "save_table" in config:
        w.chk_save_table.setChecked(config["save_table"])
    if "table_format" in config:
        w.combo_table_format.setCurrentText(config["table_format"])
    if "save_log" in config:
        w.chk_save_log.setChecked(config["save_log"])
    if "log_format" in config:
        w.combo_log_format.setCurrentText(config["log_format"])
    if "save_poses_ext" in config:
        w.combo_poses_ext.setCurrentText(config["save_poses_ext"])
    if "save_poses_format" in config:
        w.combo_poses.setCurrentText(config["save_poses_format"])
