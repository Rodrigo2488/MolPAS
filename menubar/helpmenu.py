from menubar.help_menu import (about, tutorials, report, update)

def configurar_menu_help(window, menu_bar):
    help_menu = menu_bar.addMenu("Help")

    # 1. Tutorials
    acao_tutorials = help_menu.addAction("Tutorials")
    acao_tutorials.triggered.connect(lambda: tutorials.abrir_tutoriais(window))

    # 2. Reports
    acao_reports = help_menu.addAction("Reports")
    acao_reports.triggered.connect(lambda: report.abrir_report(window))

    help_menu.addSeparator()

    # 3. Updates
    acao_updates = help_menu.addAction("Updates")
    acao_updates.triggered.connect(lambda: update.verificar_atualizacoes(window))

    help_menu.addSeparator()

    # 4. About
    acao_about = help_menu.addAction("About")
    acao_about.triggered.connect(lambda: about.exibir_sobre(window))

    return help_menu
