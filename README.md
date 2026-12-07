<p align="center">
  <img src="logo.png" alt="MolPAS Logo" width="140" />
</p>

<h1 align="center">MolPAS</h1>

<p align="center">
  <strong>Molecular Prediction &amp; Analysis Studio</strong><br />
  An integrated desktop environment that brings command-line structural biology and cheminformatics workflows into a single visual interface.
</p>

<p align="center">
  <a href="https://github.com/Rodrigo2488/MolPAS/releases"><img src="https://img.shields.io/badge/release-v0.0.2-1e5aab" alt="Release v0.0.2" /></a>
  <img src="https://img.shields.io/badge/platform-Windows%20x64-334155" alt="Platform Windows x64" />
  <a href="./LICENSE"><img src="https://img.shields.io/badge/license-GPLv3+-166534" alt="License GPLv3+" /></a>
</p>

---

## Why MolPAS?

Structure-based molecular modeling routinely requires chaining multiple command-line utilities, maintaining incompatible file formats, and writing custom scripts to inspect results. Moving a single receptor–ligand system from raw crystal coordinates to validated binding interactions often means switching across separate terminals and standalone programs.

**MolPAS eliminates command-line friction.** It unifies established, peer-reviewed computational engines behind a clean desktop interface—allowing researchers, medicinal chemists, and students to execute complete molecular modeling pipelines visually, reproducibly, and without manual scripting.

| Traditional CLI Workflow | MolPAS Integrated Workflow |
| :--- | :--- |
| Manual PDB cleanup and protonation scripts | Point-and-click receptor repair and protonation (`OpenMM` + `PDBFixer`) |
| Command-line ligand parameterization and PDBQT conversion | Automated batch ligand and receptor preparation (`RDKit` + `Meeko`) |
| Separate Java CLI calls and CSV parsing for pocket detection | Blind binding-site detection rendered directly on the 3D structure (`P2Rank`) |
| Hand-edited grid boxes, GPF files, and docking config scripts | Interactive grid setup, automatic `AutoGrid4` maps, and `AutoDock Vina 1.2.7` execution |
| External tools for 2D diagrams, RMSD, and structural validation | Built-in 2D/3D interaction mapping (`ProLIF` + `MDAnalysis`), RMSD, and Ramachandran plots |

---

## End-to-End Scientific Workflow

```mermaid
flowchart LR
    A["1. Retrieve & Inspect<br/>RCSB PDB / Local Files"] --> B["2. Prepare Structures<br/>OpenMM · PDBFixer · RDKit · Meeko"]
    B --> C["3. Detect Cavities<br/>P2Rank AI"]
    C --> D["4. Molecular Docking<br/>AutoGrid4 · AutoDock Vina 1.2.7"]
    D --> E["5. Analyze & Evaluate<br/>ProLIF · MDAnalysis · RMSD · Ramachandran"]
```

### 1. Interactive 3D Visualization and Editing
Inspect macromolecular complexes and small molecules in a hardware-accelerated 3D viewport powered by **3Dmol.js**:
- Fetch structures directly from the **RCSB Protein Data Bank** or load local files into tabbed workspaces.
- Switch between protein styles (`cartoon`, `stick`, `ball-and-stick`, `spheres`, `lines`), ligand representations, and **molecular, hydrophobic, or electrostatic surfaces**.
- Select by chain, amino acid residue, or nonstandard residue, edit structure visibility with full **Undo/Redo** support, generate spin animations, and export publication-ready images.

### 2. Automated Structure Preparation
Prepare docking-ready systems without writing terminal commands:
- **Receptor preparation:** Repair missing atoms/residues, manage cofactors, and export clean PDBQT structures via **OpenMM**, **PDBFixer**, and **Meeko**.
- **Ligand preparation:** Sanitize, protonate, and parameterize single ligands or multi-ligand libraries with **RDKit** and **Meeko**.

### 3. Visual Cavity Detection and Molecular Docking
Configure and run complete docking campaigns from a guided interface:
- Run blind pocket prediction with **P2Rank** and immediately inspect ranked cavities on the 3D receptor.
- Perform **rigid or flexible molecular docking** using **AutoDock Vina 1.2.7** with `Vina`, `Vinardo`, and `AD4` scoring functions (including automatic **AutoGrid4** affinity map generation).
- Inspect binding affinities in sortable tables, compare poses directly in 3D, and reconstruct protein–ligand complexes for downstream analysis.

### 4. Post-Docking Analysis and Cheminformatics
Evaluate binding geometry, interactions, and molecular quality in one place:
- **Interaction analysis:** Generate **3D interaction views**, **2D vector ligand interaction maps**, and **2D interaction networks** powered by **ProLIF**, **MDAnalysis**, and **RDKit**.
- **Structural validation:** Build receptor–ligand complexes, compute **RMSD** across poses or references, and inspect **Ramachandran plots**.
- **Property prediction:** Compute **molecular descriptors** and screen compounds against **drug-likeness rules** (Lipinski, Veber, Ghose, and related filters).

---

## Interface Gallery

| 3D Molecular Workspace (`2GDZ`) | Blind Cavity Detection (`P2Rank AI`) |
| :---: | :---: |
| ![3D Workspace](imagens/workspace_3d.png) | ![Cavity Detection](imagens/cavity_detection.png) |
| **Molecular Docking Configuration (`AutoDock Vina`)** | **2D Vector Interaction Map (`ProLIF` + `RDKit`)** |
| ![Docking Configuration](imagens/docking_config.png) | ![2D Interaction Map](imagens/interactions_2d.png) |
| **3D Interaction View (`ASP 64 H-Bond`)** | **Ramachandran Plot & Outlier Analysis** |
| ![3D Interaction View](imagens/interactions_3d.png) | ![Ramachandran Plot](imagens/ramachandran.png) |

---

## Getting Started

### Windows Installer (Recommended)
No Python environment or command-line setup is required. All scientific engines and runtime dependencies are packaged automatically.

1. Download the latest installer (`MolPAS_Setup_*.exe`) from [**GitHub Releases**](https://github.com/Rodrigo2488/MolPAS/releases).
2. Run the setup wizard and launch **MolPAS**.

<details>
<summary><strong>Running from Source (Developers &amp; Custom Environments)</strong></summary>

#### Requirements
- Python 3.13 (64-bit)
- External scientific binaries placed in a local `bin/` directory (`bin/vina/vina_1.2.7_win.exe`, `bin/autogrid/autogrid4.exe`, `bin/p2rank/`, and `bin/jre/`).

```bash
git clone https://github.com/Rodrigo2488/MolPAS.git
cd MolPAS
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

For standalone Windows packaging, see `compilar.py` (PyInstaller) and `instalador_web.iss` (Inno Setup).

</details>

---

## Powered by Established Scientific Engines

MolPAS does not replace established computational methods—it orchestrates them transparently:

**AutoDock Vina 1.2.7** · **AutoGrid4** · **P2Rank 2.5.1** · **RDKit** · **Meeko** · **OpenMM** · **PDBFixer** · **MDAnalysis** · **ProLIF** · **Biopython** · **ProDy** · **3Dmol.js**

When reporting results obtained with MolPAS in scientific publications, please cite the underlying computational engines used in your protocol alongside MolPAS.

---

## License

Copyright (C) 2026 Rodrigo Santos. Licensed under the **GNU General Public License v3.0 or later** (precompiled binary releases bundled with PyQt6 are distributed under **GPL v3.0**). See [LICENSE](./LICENSE) and [THIRD_PARTY_LICENSES.md](./THIRD_PARTY_LICENSES.md) for full terms and third-party notices.
