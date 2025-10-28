# BTC-monitor

Descrição
---------
Script simples em Python para monitorar o preço do par BTC/USDT na Bybit e emitir um alerta sonoro quando o preço atingir ou ultrapassar um limite configurável.

Arquivo principal
-----------------
- `monitor.py`: faz requisições à API pública da Bybit, registra o preço a cada `INTERVALO_LOG` segundos e toca um alerta quando o preço >= `ALERTA_PRECO` (com cooldown entre alertas).

Principais comportamentos
------------------------
- Consulta o endpoint: `https://api.bybit.com/v5/market/tickers?category=spot&symbol=BTCUSDT`
- Quando o preço atinge `ALERTA_PRECO`, o script:
  - Toca um efeito sonoro (arquivo WAV) via `aplay` (linha preparada para uso em WSL/Linux).
  - Gera uma voz com `gTTS` (Português - `pt-br`) e salva como MP3.
  - Converte o MP3 para WAV com `pydub` (usa `ffmpeg` por baixo).
  - Usa PowerShell/`Media.SoundPlayer` no Windows para reproduzir o WAV (linha de `powershell.exe` presente para compatibilidade Windows/WSL).

Dependências
------------
- Python 3.8+
- Bibliotecas Python (instaláveis via pip):
  - `gtts`
  - `pydub`
  - `requests`

Dependências de sistema
-----------------------
- `ffmpeg` (necessário para que `pydub` converta MP3 → WAV)
- `aplay` (se pretende tocar o efeito via ALSA/WSL)
- Em Windows, o script chama `powershell.exe` para reproduzir áudio com `Media.SoundPlayer`.

Arquivo `requirements.txt`
-------------------------
Um `requirements.txt` básico foi criado ao lado do projeto com as bibliotecas Python necessárias.

Instalação rápida
-----------------
1. (Recomendado) criar um virtualenv:

```bash
python -m venv .venv
source .venv/bin/activate   # WSL / macOS / Linux
# On Windows (PowerShell): .\.venv\Scripts\Activate.ps1
```

2. Instalar dependências Python:

```bash
pip install -r requirements.txt
```

3. Instalar `ffmpeg`:
- No WSL/Ubuntu: `sudo apt update && sudo apt install ffmpeg -y`
- No Windows: instalar via Chocolatey `choco install ffmpeg` ou baixar do site oficial e adicionar ao PATH.

Execução
--------
Execute o script a partir da pasta do projeto:

```bash
python monitor.py
```

Observações sobre WSL vs Windows
--------------------------------
- O script mistura caminhos WSL (`/mnt/d/...`) e chamadas a `powershell.exe` com caminhos `D:\...`. Isso funciona em setups com WSL2 e interop habilitado, mas pode ser frágil. Recomenda-se padronizar para Windows puro ou WSL puro conforme seu ambiente:
  - Para rodar completamente no Windows, atualize os caminhos para `D:\LN-monitor\...` e remova chamadas a `aplay`.
  - Para rodar no WSL, garanta que `aplay` e `ffmpeg` estejam instalados e que a reprodução via ALSA funcione (pode requerer configuração).

Melhorias sugeridas
-------------------
- Usar `subprocess.run` em vez de `os.system` para maior segurança e controle de erros.
- Tratar exceções mais específicas (HTTP status, KeyError) e implementar backoff exponencial em falhas contínuas.
- Unificar a estratégia de reprodução de áudio usando uma biblioteca cross-platform (ex.: `playsound`, `simpleaudio`, ou `pygame`) para reduzir chamadas ao sistema.
- Adicionar logging (módulo `logging`) ao invés de prints.
- Transformar o script em serviço/daemon se for rodar continuamente.

Arquivos criados/alterados
--------------------------
- `README.md` — este arquivo: descrição, instruções e notas.
- `requirements.txt` — lista das dependências Python (básica).

Se quiser, eu posso:
- Ajustar `monitor.py` para usar `subprocess` e melhorar a reprodução cross-platform.
- Gerar um arquivo `service` (systemd) ou instruções para rodar como serviço no Windows.
- Incluir exemplos de `systemd` unit ou um pequeno wrapper Docker.

