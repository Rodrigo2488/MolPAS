import ctypes
import json
import os
import re
import tempfile
import urllib.error
import urllib.request
from PyQt6.QtCore import QThread, pyqtSignal

URL_RELEASES_API = "https://api.github.com/repos/Rodrigo2488/MolPAS/releases/latest"
URL_RELEASES_WEB = "https://github.com/Rodrigo2488/MolPAS/releases"
URL_PAYLOAD_TMPL = "https://github.com/Rodrigo2488/MolPAS-Dependencies/releases/download/{tag}-dependencies/MolPAS_Payload.zip"
USER_AGENT = "MolPAS-Desktop/1.0"

# Converte tag de versao (ex: v0.1.0) em tupla numerica comparavel
def parse_versao(tag):
    nums = [int(n) for n in re.findall(r"\d+", str(tag or ""))]
    return tuple(nums) if nums else (0,)

# Monta a URL esperada do pacote de dependencias para a tag
def url_payload_tag(tag):
    return URL_PAYLOAD_TMPL.format(tag=str(tag or "").strip())

# Localiza o instalador .exe nos assets da release do GitHub
def achar_asset_exe(dados):
    assets = dados.get("assets") or []
    exes = [a for a in assets if str(a.get("name", "")).lower().endswith(".exe")]
    for a in exes:
        if "molpas_setup" in str(a.get("name", "")).lower():
            return a
    return exes[0] if exes else None

# Executa o instalador no Windows respeitando UAC e payload pre-baixado
def executar_instalador(caminho_exe, caminho_payload=None):
    if os.name == "nt":
        args = "/SILENT /NORESTART"
        if caminho_payload and os.path.isfile(caminho_payload):
            args += f' /PAYLOAD="{caminho_payload}"'
        ret = ctypes.windll.shell32.ShellExecuteW(None, "open", caminho_exe, args, None, 1)
        return ret > 32
    return False

class WorkerChecarAtualizacao(QThread):
    sinal_concluido = pyqtSignal(dict)
    sinal_erro = pyqtSignal(str)

    def __init__(self, versao_atual):
        super().__init__()
        self.versao_atual = versao_atual

    def run(self):
        try:
            req = urllib.request.Request(
                URL_RELEASES_API,
                headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github.v3+json"},
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                self.sinal_concluido.emit(json.loads(resp.read().decode("utf-8")))
        except urllib.error.HTTPError as e:
            if e.code == 404:
                self.sinal_concluido.emit({
                    "tag_name": self.versao_atual,
                    "body": "No newer releases available on GitHub.",
                    "html_url": URL_RELEASES_WEB,
                    "assets": [],
                })
            else:
                self.sinal_erro.emit(f"Server returned status {e.code}.")
        except Exception as e:
            self.sinal_erro.emit(f"Could not connect to update service: {str(e)}")

class WorkerBaixarAtualizacao(QThread):
    sinal_etapa = pyqtSignal(str)
    sinal_progresso = pyqtSignal(int, int)
    sinal_concluido = pyqtSignal(str, str)
    sinal_cancelado = pyqtSignal()
    sinal_erro = pyqtSignal(str)

    def __init__(self, url_exe, nome_exe, tag_nova, tamanho_exe=0):
        super().__init__()
        self.url_exe = url_exe
        self.nome_exe = nome_exe
        self.tag_nova = tag_nova
        self.tamanho_exe = int(tamanho_exe or 0)
        self._cancelar = False

    def cancelar(self):
        self._cancelar = True

    def _baixar_arquivo(self, url, destino, tamanho_fallback=0):
        parcial = destino + ".part"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as resp:
                total = int(resp.headers.get("Content-Length") or tamanho_fallback or 0)
                baixado = 0
                with open(parcial, "wb") as f:
                    while True:
                        if self._cancelar:
                            break
                        bloco = resp.read(262144)
                        if not bloco:
                            break
                        f.write(bloco)
                        baixado += len(bloco)
                        self.sinal_progresso.emit(baixado, total)
            if self._cancelar:
                self._limpar(parcial)
                return False
            os.replace(parcial, destino)
            return True
        except Exception:
            self._limpar(parcial)
            raise

    @staticmethod
    def _limpar(caminho):
        if caminho and os.path.exists(caminho):
            try:
                os.remove(caminho)
            except OSError:
                pass

    def run(self):
        tmp = tempfile.gettempdir()
        caminho_exe = os.path.join(tmp, self.nome_exe)
        caminho_payload = os.path.join(tmp, f"MolPAS_Payload_{self.tag_nova}.zip")
        try:
            self.sinal_etapa.emit("Step 1/2 — Downloading installer")
            if not self._baixar_arquivo(self.url_exe, caminho_exe, self.tamanho_exe):
                self.sinal_cancelado.emit()
                return

            self.sinal_etapa.emit("Step 2/2 — Downloading application files")
            self.sinal_progresso.emit(0, 0)
            payload_ok = ""
            try:
                if self._baixar_arquivo(url_payload_tag(self.tag_nova), caminho_payload):
                    payload_ok = caminho_payload
                else:
                    self._limpar(caminho_exe)
                    self.sinal_cancelado.emit()
                    return
            except urllib.error.HTTPError as e:
                # Se a tag -dependencies nao existir, o instalador baixa pela URL interna
                if e.code != 404:
                    raise

            self.sinal_concluido.emit(caminho_exe, payload_ok)
        except Exception as e:
            self._limpar(caminho_payload)
            self.sinal_erro.emit(f"Failed to download update: {str(e)}")
