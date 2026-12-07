# MolPAS — Licensing & Third-Party Notices

## MolPAS License

**MolPAS (Molecular Prediction & Analysis Studio)**  
Copyright (C) 2026 Rodrigo Santos

The original source code of **MolPAS** is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License** as published by the Free Software Foundation, either **version 3 of the License, or (at your option) any later version** (`GPL-3.0-or-later`).

This program is distributed in the hope that it will be useful, but **WITHOUT ANY WARRANTY**; without even the implied warranty of **MERCHANTABILITY** or **FITNESS FOR A PARTICULAR PURPOSE**. See the [LICENSE](./LICENSE) file for the full text of the GNU General Public License, version 3.

### Bundled Binary Distributions

Precompiled binary distributions of MolPAS (such as `MolPAS_Setup_*.exe` and `MolPAS_Payload.zip`) include **PyQt6** and **PyQt6-WebEngine**, which are licensed under the **GNU General Public License v3.0 only (`GPL-3.0-only`)**. Accordingly, the combined binary distribution of MolPAS is distributed under the terms of the **GNU General Public License, version 3 (`GPL-3.0`)**.

- Official repository: https://github.com/Rodrigo2488/MolPAS
- Full license text: [LICENSE](./LICENSE)

---

## Third-Party Components

MolPAS integrates and/or bundles the following open-source libraries, web components, and external command-line tools. All copyrights remain the property of their respective authors.

### 1. Python Libraries (Bundled in Application Runtime)

| Component | Version | License | Project / Source |
| :--- | :--- | :--- | :--- |
| **PyQt6** | 6.11.0 | GPL-3.0-only | https://www.riverbankcomputing.com/software/pyqt/ |
| **PyQt6-WebEngine** | 6.11.0 | GPL-3.0-only | https://www.riverbankcomputing.com/software/pyqtwebengine/ |
| **Qt 6 (PyQt6-Qt6 / WebEngine)** | 6.11.1 | LGPL-3.0 | https://www.qt.io/ |
| **MDAnalysis** | 2.10.0 | LGPL-3.0-or-later | https://github.com/MDAnalysis/mdanalysis |
| **Meeko** | 0.7.1 | LGPL-2.1-or-later | https://github.com/forlilab/Meeko |
| **OpenMM** | 8.6.0 | MIT (API/CPU) & LGPL-3.0 (GPU platforms) | https://github.com/openmm/openmm (see `licenses/OpenMM-LICENSE.txt`) |
| **PDBFixer** | 1.12.0 | MIT | https://github.com/openmm/pdbfixer |
| **ProLIF** | 2.2.1 | Apache-2.0 | https://github.com/chemosim-lab/ProLIF |
| **RDKit** | 2026.3.2 | BSD-3-Clause | https://github.com/rdkit/rdkit |
| **Biopython** | 1.87 | Biopython License Agreement (BSD-like) | https://github.com/biopython/biopython |
| **ProDy** | 2.6.1 | MIT | https://github.com/prody/ProDy |
| **NumPy** | 2.4.6 | BSD-3-Clause | https://github.com/numpy/numpy |
| **SciPy** | 1.18.0 | BSD-3-Clause | https://github.com/scipy/scipy |
| **pandas** | 3.0.3 | BSD-3-Clause | https://github.com/pandas-dev/pandas |
| **Pillow** | 12.2.0 | MIT-CMU | https://github.com/python-pillow/Pillow |

### 2. Web / Visualization Libraries

| Component | Version | License | Copyright & Source |
| :--- | :--- | :--- | :--- |
| **3Dmol.js** | 2.5.3 | BSD-3-Clause | Copyright (c) 2014, University of Pittsburgh and contributors — https://github.com/3dmol/3Dmol.js (see `viewer/3Dmol-min.js.LICENSE.txt`) |

### 3. External Binaries & Runtimes (`bin/`)

The following standalone tools are executed by MolPAS as separate processes and are redistributed alongside the application under their respective licenses:

| Component | Location | License | Copyright / Source Code |
| :--- | :--- | :--- | :--- |
| **AutoDock Vina 1.2.7** | `bin/vina/` | Apache-2.0 | Center for Computational Structural Biology (CCSB), Scripps Research — https://github.com/ccsb-scripps/AutoDock-Vina (see `bin/vina/LICENSE`) |
| **AutoGrid4** | `bin/autogrid/` | GPL-2.0-or-later | The Scripps Research Institute (Olson Lab / CCSB) — https://github.com/ccsb-scripps/AutoGrid (see `bin/autogrid/LICENSE`) |
| **P2Rank 2.5.1** | `bin/p2rank/` | MIT | Copyright (c) 2017-2025 Radoslav Krivák, David Hoksza, Lukáš Jendele, Petr Škoda and contributors — https://github.com/rdk/p2rank (see `bin/p2rank/LICENSE.txt`) |
| **Eclipse Temurin JRE 21** | `bin/jre/` | GPL-2.0 WITH Classpath-exception-2.0 | Eclipse Adoptium — https://github.com/adoptium/jdk21u (see `bin/jre/NOTICE` and `bin/jre/legal/`) |

---

## Notice for Redistributed GPL / LGPL Software

In accordance with the GNU General Public License (GPL) and GNU Lesser General Public License (LGPL), corresponding source code for MolPAS and all redistributed GPL/LGPL components (including PyQt6, Qt 6, MDAnalysis, Meeko, OpenMM, AutoGrid4, and Eclipse Temurin JRE) is publicly available from the official upstream repositories listed above.

Where third-party licenses apply, full copyright notices and license texts are preserved in the packaged distribution under `_internal/*.dist-info/` (in the root of each `.dist-info` folder or its `licenses/` subdirectory, collected via PyInstaller `--collect-all` and `--copy-metadata`), as well as in `licenses/OpenMM-LICENSE.txt`, `viewer/3Dmol-min.js.LICENSE.txt`, `bin/vina/LICENSE`, `bin/autogrid/LICENSE`, `bin/p2rank/LICENSE.txt`, and `bin/jre/` (`NOTICE` and `legal/`).
