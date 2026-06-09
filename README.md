# AI Lead Funnel MVP

AI Lead Funnel is a demo automation product that turns a simple landing page form into a full lead-processing pipeline.

A visitor leaves a request, AI qualifies the lead, the result is saved to Google Sheets, and the manager receives a clear lead card in Telegram with a score, summary, and recommended next step.

This project was built as a portfolio case for selling AI automation services to small businesses, agencies, online schools, consultants, and B2B teams.

## What the project does

1. A visitor fills out a landing page form.
2. The form sends the lead to an n8n webhook.
3. n8n validates the input.
4. Groq LLM qualifies the lead and returns structured JSON.
5. FastAPI stores a local copy of the lead in SQLite.
6. Google Sheets receives a CRM-style row.
7. Telegram sends the manager a lead card.
8. The manager can change the lead status from a Telegram bot.

The goal is to show a practical, end-to-end AI automation flow that can be adapted for real client work.

## Architecture

```mermaid
flowchart TD
    A[Landing page HTML + Tailwind] -->|POST /webhook/lead-intake| B[n8n Webhook]
    B --> C[Validate Lead]
    C --> D[Groq LLM]
    D --> E[Parse AI JSON]
    E --> F[FastAPI + SQLite]
    F --> G[Google Sheets CRM]
    F --> H[Telegram Manager Notification]
    F --> I{Contact is Telegram chat ID?}
    I -->|Yes| J[Telegram Auto Reply]
    H --> K[Telegram Bot Status Buttons]
    K --> F
```

## Tech stack

- **Landing page:** HTML + Tailwind CSS
- **Automation:** self-hosted n8n via Docker
- **AI:** Groq API, `llama-3.3-70b-versatile`
- **Backend:** Python + FastAPI
- **Local storage:** SQLite
- **CRM:** Google Sheets
- **Notifications:** Telegram Bot API
- **Infrastructure:** Docker Compose

## Project structure

```text
ai-lead-funnel/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── api/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── config.py
│       ├── main.py
│       ├── models.py
│       ├── storage.py
│       └── telegram_bot.py
├── n8n/
│   └── workflows/
│       └── ai-lead-funnel.workflow.json
├── docs/
└── web/
    └── index.html
```

## Features

- Responsive one-page landing page
- Lead form with basic validation
- n8n webhook intake
- AI lead scoring with Groq
- Structured AI response:

```json
{
  "score": 8,
  "segment": "hot",
  "summary": "Short lead summary",
  "next_action": "Recommended next action for the manager"
}
```

- Google Sheets CRM integration
- Telegram notification for the manager
- Telegram bot commands:
  - `/start`
  - `/leads`
- Inline status buttons:
  - New
  - In progress
  - Closed
- FastAPI internal API for lead storage and status updates

## Quick start

Clone the repository and create a real environment file:

```bash
cp .env.example .env
```

Fill in the required values in `.env`:

```env
GROQ_API_KEY=
GOOGLE_SHEET_ID=
GOOGLE_SHEET_NAME=
TELEGRAM_BOT_TOKEN=
MANAGER_TELEGRAM_CHAT_ID=
N8N_ENCRYPTION_KEY=
INTERNAL_API_KEY=
N8N_BASIC_AUTH_PASSWORD=
POSTGRES_PASSWORD=
```

Then start the stack:

```bash
docker compose up -d --build
```

Local URLs:

```text
Landing page: http://localhost:8082
n8n:          http://localhost:5678
FastAPI:      http://localhost:8002/health
```

> The external ports are set to `8082` and `8002` to avoid conflicts with other local projects. You can change them in `docker-compose.yml`.

## Environment variables

| Variable | Description |
| --- | --- |
| `N8N_HOST` | n8n host, usually `localhost` for local development |
| `N8N_PORT` | n8n port, default `5678` |
| `N8N_PROTOCOL` | `http` locally, `https` in production |
| `N8N_BASIC_AUTH_USER` | Basic auth username for n8n |
| `N8N_BASIC_AUTH_PASSWORD` | Basic auth password for n8n |
| `N8N_ENCRYPTION_KEY` | Secret key used by n8n to encrypt credentials |
| `WEBHOOK_URL` | Public n8n webhook base URL |
| `POSTGRES_USER` | PostgreSQL user for n8n |
| `POSTGRES_PASSWORD` | PostgreSQL password for n8n |
| `POSTGRES_DB` | PostgreSQL database name |
| `GROQ_API_KEY` | Groq API key |
| `GROQ_MODEL` | Groq model, default `llama-3.3-70b-versatile` |
| `GOOGLE_SHEET_ID` | Google Sheet document ID |
| `GOOGLE_SHEET_NAME` | Sheet/tab name or configured target sheet |
| `INTERNAL_API_KEY` | Internal key between n8n and FastAPI |
| `TELEGRAM_BOT_TOKEN` | Telegram bot token from BotFather |
| `MANAGER_TELEGRAM_CHAT_ID` | Telegram chat ID of the manager |
| `LEADS_DB_PATH` | SQLite database path inside the API container |

## Google Sheets setup

Create a Google Sheet with the following columns in the first row:

```text
created_at
lead_id
status
name
contact
budget
request
score
segment
summary
next_action
```

Then:

1. Enable **Google Sheets API** and **Google Drive API** in Google Cloud.
2. Create an OAuth Client ID for a web application.
3. Add the n8n redirect URI:

```text
http://localhost:5678/rest/oauth2-credential/callback
```

4. Add your Google account as a test user if the OAuth app is in testing mode.
5. In n8n, open the `Append To Google Sheets` node and connect the Google Sheets credential.

## Telegram setup

1. Create a bot using `@BotFather`.
2. Copy the bot token to `TELEGRAM_BOT_TOKEN`.
3. Send `/start` to your bot from your Telegram account.
4. Get your chat ID using `@userinfobot` or Telegram `getUpdates`.
5. Put the chat ID into `MANAGER_TELEGRAM_CHAT_ID`.

## n8n workflow

Workflow export:

```text
n8n/workflows/ai-lead-funnel.workflow.json
```

Main nodes:

1. **Webhook Lead Intake**  
   Receives lead data from the landing page.

2. **Validate Lead**  
   Validates and normalizes form fields.

3. **Groq Qualify Lead**  
   Sends the lead to Groq and asks the model to return strict JSON.

4. **Parse Qualification JSON**  
   Parses and validates AI output.

5. **Save Lead To API**  
   Saves the lead to FastAPI/SQLite.

6. **Append To Google Sheets**  
   Adds the lead to the Google Sheets CRM.

7. **Telegram Notify Manager**  
   Sends a lead card to the manager.

8. **Is Telegram Chat ID**  
   Checks whether the provided contact can receive a Telegram auto-reply.

9. **Telegram Auto Reply Client**  
   Sends a short personalized response if the contact is a Telegram chat ID.

10. **Respond To Landing**  
    Returns a response to the landing page.

## FastAPI endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/health` | Healthcheck |
| `POST` | `/api/leads` | Create a lead, protected by `X-API-Key` |
| `GET` | `/api/leads?limit=10` | List recent leads, protected by `X-API-Key` |
| `PATCH` | `/api/leads/{lead_id}/status` | Update lead status, protected by `X-API-Key` |

## Local test request

```bash
curl -X POST http://localhost:5678/webhook/lead-intake \
  -H "Content-Type: application/json" \
  -d '{"name":"Anna","contact":"test@example.com","request":"I want to automate lead qualification from ads for an online school.","budget":"1500-5000$"}'
```

Expected response:

```json
{
  "ok": true,
  "lead_id": 1,
  "segment": "hot",
  "score": 8
}
```

## Deployment notes

For a VPS deployment:

1. Install Docker and Docker Compose.
2. Copy the project to the server.
3. Configure `.env` with production values.
4. Put n8n behind HTTPS using Caddy, Traefik, or Nginx + Let's Encrypt.
5. Set:

```env
WEBHOOK_URL=https://your-domain.com/
N8N_HOST=your-domain.com
N8N_PROTOCOL=https
```

6. Start the stack:

```bash
docker compose up -d --build
```

## Security notes

- Do not commit `.env` to GitHub.
- `.env.example` is safe to commit.
- Use strong values for `N8N_ENCRYPTION_KEY`, `INTERNAL_API_KEY`, and passwords.
- For production, restrict access to the FastAPI service and expose only what is needed through a reverse proxy.

## Demo video idea

A simple demo structure:

1. Show the landing page and submit a test lead.
2. Open n8n and show the workflow execution.
3. Show the AI-generated score and summary.
4. Show the new row in Google Sheets.
5. Show the Telegram notification.
6. Change the lead status from Telegram.
7. End with a short explanation of how this can be adapted for real businesses.

## Why this project is useful

Many small teams still process leads manually: they copy form submissions, ask basic qualification questions, update spreadsheets, and notify managers by hand.

This project shows how that process can be automated with affordable and self-hosted tools. It is simple enough for an MVP, but realistic enough to demonstrate a service that can be sold as a custom AI automation package.
