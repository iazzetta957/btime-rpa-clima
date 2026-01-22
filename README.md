# Teste Btime - Dev RPA (Clima via Scraping + API)

Este projeto implementa dois scripts em Python para coletar dados de clima do mesmo tema:
- **Script 1 (Scraping):** coleta via HTML (wttr.in)
- **Script 2 (API):** coleta via API pública (Open-Meteo)

O objetivo foi garantir que ambos gerem um **CSV com as mesmas colunas**, facilitando comparação.

---

## Como executar

### 1) Criar ambiente e instalar dependências
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
copy .env.exemplo .env
