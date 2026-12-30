# Deployment Guide — Pump Stream

## Requirements

- Python 3.11+
- PostgreSQL 14+
- A Telegram bot token from @BotFather
- At least one admin Telegram user ID

## Environment Variables

| Variable           | Required | Description                                      |
|--------------------|----------|--------------------------------------------------|
| `BOT_TOKEN`        | Yes      | Telegram Bot API token                           |
| `ADMIN_IDS`        | Yes      | Comma-separated admin Telegram IDs               |
| `DATABASE_URL`     | Yes      | `postgresql+asyncpg://user:pass@host:5432/db`    |
| `SUPPORT_USERNAME` | No       | Default support handle (overridable in admin)    |
| `PAYMENT_WALLET`   | No       | Default SOL wallet (overridable in admin)        |
| `WEBHOOK_HOST`     | No       | If set, bot runs in webhook mode                 |
| `WEBHOOK_PATH`     | No       | Default `/webhook`                               |
| `WEBHOOK_SECRET`   | No       | Optional secret token for webhook                |
| `LOG_LEVEL`        | No       | Default `INFO`                                   |

## Systemd Example

```ini
[Unit]
Description=Pump Stream Telegram Bot
After=network.target postgresql.service

[Service]
Type=simple
User=pumpsstream
WorkingDirectory=/opt/pump-stream-plus
EnvironmentFile=/opt/pump-stream-plus/.env
ExecStart=/opt/pump-stream-plus/.venv/bin/python -m bot.main
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

## Docker (simple)

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "-m", "bot.main"]
```

```yaml
# docker-compose.yml snippet
services:
  bot:
    build: .
    env_file: .env
    depends_on:
      - db
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: pump_stream
      POSTGRES_USER: pump
      POSTGRES_PASSWORD: secret
    volumes:
      - pgdata:/var/lib/postgresql/data
volumes:
  pgdata:
```

## First-run checklist

1. Set `BOT_TOKEN` and `ADMIN_IDS`
2. Start bot once so tables + seed data are created
3. Open bot → `/admin` → Bot Settings → set **Payment Wallet** and **Support Username**
4. Place a test order with a non-admin account
5. Confirm invoice appears and admin receives notification
6. Manually update payment status and verify customer notification

## Security

- Never commit `.env` or real wallet addresses
- Restrict database access to the bot host
- Keep admin IDs limited to trusted operators
- Review broadcast messages before confirming
