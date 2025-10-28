from gtts import gTTS
from pydub import AudioSegment
import os
import requests
import time
from datetime import datetime

API_URL = "https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT"
ALERTA_PRECO = 108000
INTERVALO_LOG = 5
COOLDOWN_ALERTA = 60

# Caminhos para PowerShell (Windows)
BEEP_PATH_WIN = r"D:\LN-monitor\mixkit-game.wav"
VOICE_WAV_PATH_WIN = r"D:\LN-monitor\voice.wav"

# Caminhos para WSL (Linux)
VOICE_MP3_PATH_WSL = "/mnt/d/LN-monitor/voice.mp3"
VOICE_WAV_PATH_WSL = "/mnt/d/LN-monitor/voice.wav"

def get_preco_btc():
    try:
        r = requests.get(API_URL, timeout=5)
        data = r.json()
        return float(data["result"]["list"][0]["lastPrice"])
    except Exception as e:
        print("Erro ao consultar preço:", e)
        return None

def beep_alert(preco):
    frase = f"O Bitcoin atingiu {preco:,.0f} dólares"
    print(f"🔊 Falando: {frase}")

    # 1️⃣ Toca beep fixo
    os.system(f'powershell.exe -c "(New-Object Media.SoundPlayer \'{BEEP_PATH_WIN}\').PlaySync()"')

    # 2️⃣ Gera MP3 com gTTS (WSL precisa de caminho Linux)
    tts = gTTS(text=frase, lang="pt-br")
    tts.save(VOICE_MP3_PATH_WSL)

    # 3️⃣ Converte MP3 → WAV (pydub/ffmpeg no WSL)
    sound = AudioSegment.from_mp3(VOICE_MP3_PATH_WSL)
    sound.export(VOICE_WAV_PATH_WSL, format="wav")

    # 4️⃣ Toca WAV com PowerShell (Windows)
    os.system(f'powershell.exe -c "(New-Object Media.SoundPlayer \'{VOICE_WAV_PATH_WIN}\').PlaySync()"')

ultimo_alerta = 0

while True:
    preco = get_preco_btc()
    agora = datetime.now()

    if preco:
        preco_formatado = "${:,.2f}".format(preco)
        data_formatada = agora.strftime("%d/%m %H:%M")
        print(f"{data_formatada} | Preço BTC: {preco_formatado}")

        if preco >= ALERTA_PRECO and (time.time() - ultimo_alerta) >= COOLDOWN_ALERTA:
            print(f"🚨 BITCOIN atingiu {preco_formatado}! 🚨")
            beep_alert(preco)
            ultimo_alerta = time.time()
    else:
        print(f"{agora.strftime('%d/%m %H:%M')} | Preço não disponível no momento.")

    time.sleep(INTERVALO_LOG)
