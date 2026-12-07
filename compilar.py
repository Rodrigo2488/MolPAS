import os
import sys
import subprocess

APP_VERSION = "v0.0.2"

def verificar_dependencias():
    # Valida bibliotecas essenciais no ambiente Python ativo
    modulos = [
        ("PyQt6", "PyQt6"),
        ("rdkit", "RDKit"),
        ("meeko", "Meeko"),
        ("openmm", "OpenMM"),
        ("pdbfixer", "PDBFixer"),
        ("Bio", "Biopython"),
        ("scipy", "SciPy"),
        ("numpy", "NumPy"),
        ("MDAnalysis", "MDAnalysis"),
        ("prolif", "ProLIF")
    ]
    for mod, nome in modulos:
        try:
            __import__(mod)
        except ImportError:
            print(f"[ALERTA] Módulo '{nome}' ({mod}) não foi encontrado no Python atual.")

def compilar():
    print("=" * 60)
    print(f"MolPAS {APP_VERSION} - Compilador Otimizado para Executável Windows")
    print(f"Python em uso: {sys.executable}")
    print("=" * 60)

    verificar_dependencias()

    raiz_projeto = os.path.dirname(os.path.abspath(__file__))
    icone_path = os.path.join(raiz_projeto, "icone.ico")
    icone_arg = f"--icon={icone_path}" if os.path.exists(icone_path) else "--icon=logo.png"

    # Localização de executáveis auxiliares (ex: mk_prepare_receptor)
    extra_binaries = []
    scripts_dir = os.path.join(sys.prefix, "Scripts")
    mk_exe = os.path.join(scripts_dir, "mk_prepare_receptor.exe")
    if os.path.exists(mk_exe):
        extra_binaries.append(f"--add-binary={mk_exe};.")
        extra_binaries.append(f"--add-binary={mk_exe};bin")
        print(f"-> Binário mk_prepare_receptor detectado: {mk_exe}")

    comando = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onedir",
        "--windowed",
        "--clean",
        "--noupx",
        "--name", "MolPAS",
        icone_arg,
        "--add-data", "logo.png;.",
        "--add-data", "icone.ico;.",
        "--add-data", "view.html;.",
        "--add-data", "viewer;viewer",
        "--add-data", "bin;bin",
        "--add-data", "menubar;menubar",
        "--add-data", "LICENSE;.",
        "--add-data", "THIRD_PARTY_LICENSES.md;.",
        "--add-data", "licenses;licenses",
    ]

    comando.extend(extra_binaries)

    # Coleta de pacotes (PyQt6 completo garante WebEngine e aceleração GPU)
    pacotes_coletar = [
        "PyQt6", "rdkit", "meeko", "openmm", "pdbfixer", "Bio", "prody",
        "scipy", "numpy", "MDAnalysis", "prolif"
    ]
    for p in pacotes_coletar:
        comando.extend(["--collect-all", p])

    # Metadados necessários para inspeção dinâmica de versão, plugins e licenças
    for m in ["prody", "meeko", "rdkit", "MDAnalysis", "prolif", "pandas", "pillow"]:
        comando.extend(["--copy-metadata", m])

    # Imports ocultos essenciais para Cython e rotinas dinâmicas
    hidden_imports = [
        "PyQt6.QtWebEngineWidgets", "PyQt6.QtWebEngineCore", "PyQt6.QtPrintSupport",
        "scipy.spatial", "scipy.spatial.transform",
        "rdkit.Chem", "rdkit.Chem.AllChem", "rdkit.Chem.Descriptors", "rdkit.Chem.rdFMCS",
        "meeko.cli.mk_prepare_receptor",
        "MDAnalysis", "MDAnalysis.lib.formats.cython_util", "MDAnalysis.analysis.distances",
        "prolif"
    ]
    for h in hidden_imports:
        comando.extend(["--hidden-import", h])

    # Exclusão segura apenas de suítes de teste de desenvolvimento
    exclusoes_seguras = [
        "pytest", "scipy.tests", "numpy.tests", "pandas.tests", "MDAnalysis.tests"
    ]
    for ex in exclusoes_seguras:
        comando.extend(["--exclude-module", ex])

    comando.append("main.py")

    print("\nIniciando o empacotamento com PyInstaller...")
    resultado = subprocess.run(comando)

    if resultado.returncode == 0:
        exe_path = os.path.join(raiz_projeto, "dist", "MolPAS", "MolPAS.exe")
        print("\n" + "=" * 60)
        if os.path.exists(exe_path):
            print("SUCESSO: Compilação concluída com sucesso!")
            print(f"Executável gerado em:\n  -> {exe_path}")
        else:
            print("Processo finalizado. Verifique a pasta 'dist/MolPAS'.")
        print("=" * 60)

        print("\nO que deseja fazer agora?")
        print(" [1] Gerar MolPAS_Payload.zip")
        print(" [2] Sair")

        escolha = input("\nEscolha uma opção (1 ou 2): ").strip()
        if escolha == "1":
            gerar_zip_payload()
        else:
            print("Finalizado com sucesso.")
    else:
        print(f"\n[ERRO] A compilação falhou com código de saída {resultado.returncode}.")

def gerar_zip_payload():
    import zipfile
    raiz_projeto = os.path.dirname(os.path.abspath(__file__))
    dist_molpas = os.path.join(raiz_projeto, "dist", "MolPAS")
    zip_saida = os.path.join(raiz_projeto, "MolPAS_Payload.zip")
    if not os.path.exists(dist_molpas):
        print(f"[ERRO] Diretório '{dist_molpas}' não encontrado. Compile primeiro com 'python compilar.py'.")
        return
    print("\n" + "=" * 60)
    print("Gerando 'MolPAS_Payload.zip' para o Instalador Web...")
    print("=" * 60)
    total_arquivos = sum(len(arquivos) for _, _, arquivos in os.walk(dist_molpas))
    processados = 0
    with zipfile.ZipFile(zip_saida, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zipf:
        for raiz, dirs, arquivos in os.walk(dist_molpas):
            for arq in arquivos:
                caminho_completo = os.path.join(raiz, arq)
                caminho_rel = os.path.relpath(caminho_completo, dist_molpas)
                zipf.write(caminho_completo, caminho_rel)
                processados += 1
                if processados % 500 == 0 or processados == total_arquivos:
                    print(f"Compactando: {processados}/{total_arquivos} arquivos...")
    tam_mb = os.path.getsize(zip_saida) / (1024 * 1024)
    print(f"\n-> Sucesso! MolPAS_Payload.zip gerado com tamanho: {tam_mb:.1f} MB.")
    print("Agora suba esse arquivo na nuvem e configure o link no 'instalador_web.iss'.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].lower() in ["zip", "--zip"]:
        gerar_zip_payload()
    else:
        compilar()
