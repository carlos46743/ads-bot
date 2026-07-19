# Ads Bot - Telegram Mini App com MonetaG

Bot do Telegram que paga usuários em USDT por assistir anúncios via Mini App.

## Funcionalidades

- 📺 **Monetag SDK** - Rewarded Interstitial, Pop-up Premiado e In-App Interstitial
- 💰 **Ganhe cripto** assistindo anúncios
- 💸 **Saque via Cwallet**
- 👥 **Sistema de indicação** (10% do que seus amigos ganham)

## Formatos de Anúncio

| Formato | Tipo | Ativação |
|---------|------|----------|
| Intersticial Recompensado | Tela cheia com recompensa | Botão manual |
| Pop-up Premiado | Abre oferta em nova janela | Botão manual |
| Intersticial no App | Automático a cada 6 min | Ao carregar o Mini App |

## Configuração

1. Copie `.env.example` para `.env` e preencha:
   ```
   BOT_TOKEN=seu_token_do_botfather
   ADMIN_ID=seu_id_telegram
   MINI_APP_URL=https://ClubeDoTermux.github.io/ads-bot/monetag_app.html
   ```

2. Configure o bot no @BotFather:
   - `/mybots` → seu bot → Bot Settings → Domain → `ClubeDoTermux.github.io`
   - Menu Button → URL do Mini App

3. Instale dependências:
   ```
   pip install -r requirements.txt
   ```

4. Rode:
   ```
   python bot.py
   ```

## Estrutura

```
├── bot.py              # Bot principal
├── config.py           # Configurações
├── database.py         # SQLite
├── adsterra.py         # Anúncios (fallback)
├── faucetpay.py        # API FaucetPay
├── monetag_app.html    # Mini App com MonetaG
├── server.py           # Servidor HTTP opcional
├── requirements.txt
└── .env.example
```

## Host do Mini App

O `monetag_app.html` é servido via GitHub Pages neste mesmo repositório.
