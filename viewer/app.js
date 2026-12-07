window.addEventListener('error', function(e) {
    console.error('[Viewer JS Error]', e.message, 'em', e.filename, 'L' + e.lineno);
});
window.addEventListener('unhandledrejection', function(e) {
    console.error('[Viewer JS Unhandled Rejection]', e.reason);
});

let config = { backgroundColor: 'white' };
let visualizador = $3Dmol.createViewer("viewer_3D", config);

const telaCarregamento = document.getElementById('tela-carregamento');
const textoStatus = document.getElementById('texto-status');
const telaVazio = document.getElementById('tela-vazio');
const textoVazio = document.getElementById('texto-vazio');

// Memória do JavaScript
let moleculas_em_memoria = [];
let estilos_em_memoria = null;
let selecao_atual = null;

function atualizarStatus(mensagem) {
    if (telaVazio) {
        telaVazio.style.display = 'none';
    }
    telaCarregamento.style.display = 'flex';
    telaCarregamento.style.opacity = '1';
    textoStatus.innerText = mensagem;
}

function exibirMensagemVazio(mensagem) {
    if (visualizador) {
        visualizador.clear();
    }
    moleculas_em_memoria = [];
    selecao_atual = null;
    
    // Esconde a tela de carregamento (spinner)
    if (telaCarregamento) {
        telaCarregamento.style.opacity = '0';
        telaCarregamento.style.display = 'none';
    }
    
    // Exibe a mensagem de vazio
    if (telaVazio) {
        if (mensagem && textoVazio) {
            textoVazio.innerText = mensagem;
        }
        telaVazio.style.display = 'flex';
    }
}

// ---------------------------------------------------------
// FUNÇÃO DE ESTILO E SELEÇÃO (A MÁGICA DA AURA VERDE)
// ---------------------------------------------------------
function atualizarEstilos() {
    // 1. Limpa a pintura velha de forma segura
    visualizador.setStyle({}, {});
    
    let index = 0;
    let aura = {color: 'lime', width: 0.1, pushback: 0.05}; 
    const METAIS_BASE = ["ZN", "MG", "CA", "FE", "FE2", "MN", "CU", "CU1", "NA", "K", "NI", "CO", "CD", "HG", "PT", "AU", "AG", "PB", "AL", "CL", "BR", "F", "IOD"];
    
    moleculas_em_memoria.forEach(mol => {
        if (mol.formato === 'pdb' || mol.formato === 'pdbqt' || mol.formato === 'cif') {
            if (index === 0) {
                visualizador.setStyle({model: index, hetflag: false}, {cartoon: {color: 'spectrum'}});
                visualizador.setStyle({model: index, hetflag: true}, {stick: {colorscheme: 'Jmol', radius: 0.22}});
                visualizador.setStyle({model: index, resn: METAIS_BASE}, {sphere: {colorscheme: 'Jmol', radius: 0.65}});
                visualizador.setStyle({model: index, resn: ["OH", "OHE", "HO"]}, {stick: {colorscheme: 'Jmol', radius: 0.22}, sphere: {colorscheme: 'Jmol', radius: 0.35}});
                visualizador.setStyle({model: index, resn: ["HOH", "WAT"]}, {sphere: {color: 'deepskyblue', radius: 0.2}});
            } else {
                visualizador.setStyle({model: index}, {stick: {colorscheme: 'Jmol', radius: 0.22}});
                visualizador.setStyle({model: index, resn: METAIS_BASE}, {sphere: {colorscheme: 'Jmol', radius: 0.65}});
                visualizador.setStyle({model: index, resn: ["OH", "OHE", "HO"]}, {stick: {colorscheme: 'Jmol', radius: 0.22}, sphere: {colorscheme: 'Jmol', radius: 0.35}});
            }
            
            // ADICIONA A AURA APENAS NA SELEÇÃO
            if (selecao_atual !== null) {
                if (index === 0) {
                    visualizador.addStyle(Object.assign({model: index, hetflag: false}, selecao_atual), {cartoon: {color: 'spectrum', outline: aura}});
                }
                visualizador.addStyle(Object.assign({model: index, hetflag: true}, selecao_atual), {stick: {colorscheme: 'Jmol', radius: 0.22, outline: aura}});
                visualizador.addStyle(Object.assign({model: index, resn: METAIS_BASE}, selecao_atual), {sphere: {colorscheme: 'Jmol', radius: 0.65, outline: aura}});
                visualizador.addStyle(Object.assign({model: index, resn: ["OH", "OHE", "HO"]}, selecao_atual), {stick: {colorscheme: 'Jmol', radius: 0.22, outline: aura}, sphere: {colorscheme: 'Jmol', radius: 0.35, outline: aura}});
                visualizador.addStyle(Object.assign({model: index, resn: ["HOH", "WAT"]}, selecao_atual), {sphere: {color: 'deepskyblue', radius: 0.2, outline: aura}});
            }
        } else {
            visualizador.setStyle({model: index}, {stick: {colorscheme: 'Jmol', radius: 0.22}});
            if (selecao_atual !== null) {
                visualizador.addStyle(Object.assign({model: index}, selecao_atual), {stick: {colorscheme: 'Jmol', radius: 0.22, outline: aura}});
            }
        }
        index++;
    });

    visualizador.render();
}

// Função chamada pelo Python via Menu "Edit -> Select"
function selecionarAtomos(filtro) {
    selecao_atual = filtro;
    atualizarEstilos(); 
}

// ---------------------------------------------------------
// A FUNÇÃO PONTE PRINCIPAL
// ---------------------------------------------------------
function carregarProteina(lista_moleculas, estilos_customizados) {
    if (!lista_moleculas || lista_moleculas.length === 0) {
        exibirMensagemVazio("No molecular structure loaded. Open a file or PDB to view.");
        return;
    }
    if (telaVazio) {
        telaVazio.style.display = 'none';
    }
    atualizarStatus("Rendering 3D model...");
    setTimeout(() => {
        visualizador.clear();
        moleculas_em_memoria = lista_moleculas; 
        estilos_em_memoria = estilos_customizados || null;
        selecao_atual = null; 
        
        lista_moleculas.forEach(mol => {
            if (!mol.conteudo || !mol.conteudo.trim()) return;
            let fmt = (mol.formato === 'pdbqt') ? 'pdb' : mol.formato;
            let modelo = visualizador.addModel(mol.conteudo, fmt);
            
            if (modelo) {
                modelo.molpas_id = (typeof mol.molpas_id !== 'undefined') ? mol.molpas_id : visualizador.models.indexOf(modelo); 
            }
        });
        
        if (estilos_customizados && Array.isArray(estilos_customizados)) {
            estilos_customizados.forEach(item => {
                visualizador.setStyle(item.sel || {}, item.style || {});
            });
            visualizador.zoomTo();
        } else {
            atualizarEstilos(); 
            visualizador.zoomTo();
        }
        visualizador.resize();
        visualizador.render();
        
        telaCarregamento.style.opacity = '0';
        setTimeout(() => { telaCarregamento.style.display = 'none'; }, 200);
        
    }, 20);
}

function restaurarCena3D() {
    if (!moleculas_em_memoria || moleculas_em_memoria.length === 0) return;
    const mols = [...moleculas_em_memoria];
    const estilos = estilos_em_memoria;
    const sel = selecao_atual;
    carregarProteina(mols, estilos);
    if (sel && (!estilos || !Array.isArray(estilos))) {
        selecionarAtomos(sel);
    }
}

function redimensionarSeguro() {
    if (!visualizador || !visualizador.container) return;
    if (document.hidden) return;
    const w = visualizador.container.offsetWidth;
    const h = visualizador.container.offsetHeight;
    if (w < 50 || h < 50) return;
    visualizador.resize();
    visualizador.render();
}

let timerRedimensionamento = null;
window.addEventListener('resize', () => {
    if (timerRedimensionamento) clearTimeout(timerRedimensionamento);
    timerRedimensionamento = setTimeout(() => {
        redimensionarSeguro();
    }, 80);
});

window.viewer = visualizador;
window.redimensionarSeguro = redimensionarSeguro;
window.restaurarCena3D = restaurarCena3D;
