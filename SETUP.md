# Guia Técnico e CLI — Gameplay de Milhões

Pipeline completo em Python para descobrir gameplays brasileiras na Twitch e no YouTube, detectar melhores momentos, gerar **Shorts/Reels verticais (9:16)** com fala limpa via `demucs` + legendas progressivas sincronizadas (`faster-whisper`), validar compliance e publicar no **YouTube Shorts, TikTok, Instagram Reels e Facebook Reels**.

## Estrutura do Projeto

```text
├── config/
│   ├── credentials.example.yaml   # Modelo de chaves (copiar para credentials.yaml)
│   ├── channels.yaml              # Canais monitorados e limiares de corte
│   ├── discovery.yaml             # Busca automática de vídeos e lives BR
│   ├── platform_config.yaml       # IA local, formato 9:16 e config das 4 plataformas
│   └── compliance_rules.yaml      # Políticas por publisher/jogo (ex: bloqueio Nintendo)
├── src/
│   ├── twitch/                    # Helix API, EventSub WS, yt-dlp, TwitchDownloaderCLI
│   ├── discovery/                 # Busca automática BR (YouTube + Twitch)
│   ├── analysis/                  # MomentDetector, PySceneDetect, faster-whisper, Ollama
│   ├── content/                   # SafeContentCreator, Demucs, áudio procedural, ASS, Compliance
│   ├── publishing/                # YouTube, TikTok, Instagram, Facebook + Scheduler
│   ├── storage/                   # Banco SQLite
│   └── monitoring/                # Alertas Discord webhook
├── main.py                        # CLI principal
├── dashboard.py                   # Painel Streamlit
└── tests/                         # Testes automatizados com pytest
```

## Instalação Rápida (Windows)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Testar Tudo Agora

```powershell
python main.py doctor
python main.py demo
streamlit run dashboard.py
```

## Busca Automática & Processamento

```powershell
# Buscar vídeos/lives brasileiros de games
python main.py discover

# Buscar e gerar Short automaticamente para o melhor candidato
python main.py discover --process-top 1

# Processar URL específica da Twitch ou YouTube
python main.py process-url --url "https://www.youtube.com/watch?v=VIDEO_ID" --game "VALORANT" --section "00:02:00-00:07:00"
```

## Automação de Postagens (Fila Escalonada + Worker)

```powershell
python main.py auth init
python main.py auth status
python main.py auth youtube
python main.py schedule --all-approved
python main.py worker --loop --interval 60 --auto-discover --publish-live
```
