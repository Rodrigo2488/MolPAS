def obter_script_captura_viewer(tipo):
    """Gera o script JS para capturar a cena WebGL ou grafo com suas legendas embutidas."""
    return f"""
    (function() {{
        let tipo = '{tipo}';
        if (tipo === '2D') {{
            let cvs = document.querySelector('#mynetwork canvas');
            return cvs ? cvs.toDataURL('image/png') : null;
        }}
        if (typeof viewer === 'undefined') return null;
        let legend = document.getElementById('molpas-legend');
        if (!legend) return viewer.pngURI();

        viewer.render();
        let glCanvas = document.querySelector('canvas');
        if (!glCanvas) return viewer.pngURI();

        let canvas = document.createElement('canvas');
        canvas.width = glCanvas.width;
        canvas.height = glCanvas.height;
        let ctx = canvas.getContext('2d');
        ctx.drawImage(glCanvas, 0, 0);

        let scale = canvas.height / 800;
        let boxW = 135 * scale, boxH = 175 * scale, margin = 20 * scale;
        let boxX = margin, boxY = canvas.height - boxH - margin;

        ctx.fillStyle = "rgba(255, 255, 255, 0.85)";
        ctx.shadowColor = "rgba(0,0,0,0.2)";
        ctx.shadowBlur = 5 * scale;
        ctx.shadowOffsetY = 2 * scale;

        let r = 6 * scale;
        ctx.beginPath();
        ctx.moveTo(boxX + r, boxY);
        ctx.lineTo(boxX + boxW - r, boxY);
        ctx.quadraticCurveTo(boxX + boxW, boxY, boxX + boxW, boxY + r);
        ctx.lineTo(boxX + boxW, boxY + boxH - r);
        ctx.quadraticCurveTo(boxX + boxW, boxY + boxH, boxX + boxW - r, boxY + boxH);
        ctx.lineTo(boxX + r, boxY + boxH);
        ctx.quadraticCurveTo(boxX, boxY + boxH, boxX, boxY + boxH - r);
        ctx.lineTo(boxX, boxY + r);
        ctx.quadraticCurveTo(boxX, boxY, boxX + r, boxY);
        ctx.closePath();
        ctx.fill();

        ctx.shadowColor = "transparent";
        ctx.fillStyle = "#000000";
        let titleFont = "bold " + Math.round(14 * scale) + "px Arial";
        let valFont = Math.round(13 * scale) + "px Arial";
        ctx.lineWidth = Math.max(1, 1 * scale);

        let isHydro = legend.innerHTML.includes('Hydrophobicity');
        if (isHydro) {{
            ctx.font = titleFont;
            ctx.fillText("Hydrophobicity", boxX + (12 * scale), boxY + (28 * scale));
            ctx.font = valFont;
            ctx.fillText(" 4.5", boxX + (15 * scale), boxY + (60 * scale));
            ctx.fillText(" 0.0", boxX + (15 * scale), boxY + (115 * scale));
            ctx.fillText("-4.5", boxX + (15 * scale), boxY + (160 * scale));
            let grad = ctx.createLinearGradient(0, boxY + (50 * scale), 0, boxY + (160 * scale));
            grad.addColorStop(0, "#ff8000"); grad.addColorStop(0.5, "#ffffff"); grad.addColorStop(1, "#32cd32");
            ctx.fillStyle = grad;
            ctx.fillRect(boxX + (55 * scale), boxY + (48 * scale), 20 * scale, 114 * scale);
            ctx.strokeStyle = "#999999";
            ctx.strokeRect(boxX + (55 * scale), boxY + (48 * scale), 20 * scale, 114 * scale);
        }} else {{
            ctx.font = titleFont;
            ctx.fillText("Electrostatics", boxX + (18 * scale), boxY + (28 * scale));
            ctx.font = valFont;
            ctx.fillText("+1.0", boxX + (15 * scale), boxY + (60 * scale));
            ctx.fillText(" 0.0", boxX + (15 * scale), boxY + (115 * scale));
            ctx.fillText("-1.0", boxX + (15 * scale), boxY + (160 * scale));
            let grad = ctx.createLinearGradient(0, boxY + (50 * scale), 0, boxY + (160 * scale));
            grad.addColorStop(0, "#0000ff"); grad.addColorStop(0.5, "#ffffff"); grad.addColorStop(1, "#ff0000");
            ctx.fillStyle = grad;
            ctx.fillRect(boxX + (55 * scale), boxY + (48 * scale), 20 * scale, 114 * scale);
            ctx.strokeStyle = "#999999";
            ctx.strokeRect(boxX + (55 * scale), boxY + (48 * scale), 20 * scale, 114 * scale);
        }}
        return canvas.toDataURL('image/png');
    }})();
    """
