import subprocess
import os
import webbrowser
import shutil
import requests

def encontrar_programa(nomes: list) -> str:
    for nome in nomes:
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    return None

def encontrar_em_possiveis(possiveis: list) -> str:
    for p in possiveis:
        if os.path.exists(p):
            return p
    return None

PROGRAMAS = {
    "chrome": (
        ["chrome", "google-chrome", "chromium"],
        [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expanduser(r"~\AppData\Local\Google\Chrome\Application\chrome.exe")
        ]
    ),
    "brave": (
        ["brave", "brave-browser"],
        [
            r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
            r"C:\Program Files (x86)\BraveSoftware\Brave-Browser\Application\brave.exe",
            os.path.expanduser(r"~\AppData\Local\BraveSoftware\Brave-Browser\Application\brave.exe")
        ]
    ),
    "firefox": (
        ["firefox"],
        [
            r"C:\Program Files\Mozilla Firefox\firefox.exe",
            r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
        ]
    ),
    "spotify": (
        ["spotify"],
        [
            os.path.expanduser(r"~\AppData\Roaming\Spotify\Spotify.exe"),
            r"C:\Program Files\Spotify\Spotify.exe",
        ]
    ),
    "word": (["winword"], []),
    "excel": (["excel"], []),
    "vs code": (["code"], []),
    "vscode": (["code"], []),
}

PROGRAMAS_SIMPLES = {
    "bloco de notas": "notepad.exe",
    "calculadora": "calc.exe",
    "arquivos": "explorer.exe",
    "paint": "mspaint.exe",
}

SITES = {
    "youtube": "https://youtube.com",
    "google": "https://google.com",
    "gmail": "https://mail.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "sigaa": "https://sigaa.ifsc.edu.br/sigaa/verTelaLogin.do",
    "github": "https://github.com",
    "netflix": "https://netflix.com",
    "instagram": "https://instagram.com",
}

BRILHO_SERVER_URL = "http://127.0.0.1:47921"


def ajustar_brilho_valor(valor: int) -> str:
    """
    Ajusta o brilho para um valor numérico (0-100).
    Usado pelo BrilhoIntent quando o slot 'numero' (AMAZON.NUMBER) vem preenchido.
    """
    valor = max(0, min(100, valor))
    try:
        requests.get(f"{BRILHO_SERVER_URL}/brilho/{valor}", timeout=2)
        return f"Brilho ajustado para {valor} por cento"
    except requests.RequestException:
        return "Não consegui falar com o controle de brilho. O app está aberto?"


def ajustar_brilho_preset(nome: str) -> str:
    """
    Aplica um preset de brilho pelo nome (ex: 'noite', 'trabalho').
    Usado pelo BrilhoIntent quando o slot 'preset' vem preenchido.
    """
    nome = nome.strip()
    if not nome:
        return "Diga um nome de perfil de brilho"

    try:
        requests.get(f"{BRILHO_SERVER_URL}/preset/{nome}", timeout=2)
        return f"Aplicando o brilho {nome}"
    except requests.RequestException:
        return "Não consegui falar com o controle de brilho. O app está aberto?"


def desligar_pc() -> str:
    """Executa o desligamento de fato. Só deve ser chamada depois que a
    senha de confirmação (ver `confirma_senha`) já foi validada."""
    os.system("shutdown /s /t 10")
    return "Desligando o computador em 10 segundos"


def reiniciar_pc() -> str:
    """Executa o reinício de fato. Só deve ser chamada depois que a
    senha de confirmação (ver `confirma_senha`) já foi validada."""
    os.system("shutdown /r /t 10")
    return "Reiniciando o computador em 10 segundos"


def cancelar_desligamento() -> str:
    os.system("shutdown /a")
    return "Desligamento cancelado"


def executar(comando: str) -> str:
    """
    Trata comandos genéricos que vêm do ComandoIntent (abrir programas,
    sites). Comandos de brilho passam pelo BrilhoIntent/BrilhoHandler.
    Desligar/reiniciar/cancelar são tratados direto no ComandoHandler
    (app.py), por causa do fluxo de confirmação por senha - não chegam
    mais até essa função.
    """
    print(f"COMANDO RECEBIDO: '{comando}'")
    comando = comando.lower().strip()

    for chave, (nomes, possiveis) in PROGRAMAS.items():
        if chave in comando:
            caminho = encontrar_programa(nomes) or encontrar_em_possiveis(possiveis)
            if caminho:
                subprocess.Popen(caminho)
                return f"Abrindo o {chave.capitalize()}"
            return f"{chave.capitalize()} não encontrado no seu PC"

    for chave, exe in PROGRAMAS_SIMPLES.items():
        if chave in comando:
            subprocess.Popen(exe)
            return f"Abrindo o {chave.capitalize()}"

    for chave, url in SITES.items():
        if chave in comando:
            webbrowser.open(url)
            return f"Abrindo o {chave.capitalize()}"

    return "Não sei executar esse comando ainda"