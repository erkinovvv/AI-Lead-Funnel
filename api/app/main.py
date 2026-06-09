from contextlib import asynccontextmanager

from app.config import settings
from app.models import LeadCreate, LeadRecord, StatusUpdate
from app.storage import LeadStorage
from app.telegram_bot import ManagerBot
from fastapi import Depends, FastAPI, Header, HTTPException, status

storage = LeadStorage(settings.leads_db_path)
bot: ManagerBot | None = None


def verify_internal_key(x_api_key: str = Header(alias="X-API-Key")) -> None:
    """Защищает внутренние endpoints от случайных внешних запросов."""
    if x_api_key != settings.internal_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid internal API key",
        )


def telegram_is_configured() -> bool:
    token = settings.telegram_bot_token or ""
    chat_id = settings.manager_telegram_chat_id or ""
    return bool(token and chat_id and "replace_with" not in token)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global bot
    if telegram_is_configured():
        bot = ManagerBot(
            token=settings.telegram_bot_token or "",
            manager_chat_id=settings.manager_telegram_chat_id or "",
            storage=storage,
        )
        await bot.start_polling()
    yield
    if bot is not None:
        await bot.stop()


app = FastAPI(
    title="AI Lead Funnel API",
    description="Локальное хранилище лидов и Telegram-бот менеджера.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {"status": "ok", "telegram_bot_enabled": telegram_is_configured()}


@app.post(
    "/api/leads", response_model=LeadRecord, dependencies=[Depends(verify_internal_key)]
)
def create_lead(payload: LeadCreate) -> LeadRecord:
    """Создаёт локальную копию лида для Telegram-бота менеджера."""
    return storage.create(payload)


@app.get(
    "/api/leads",
    response_model=list[LeadRecord],
    dependencies=[Depends(verify_internal_key)],
)
def list_leads(limit: int = 10) -> list[LeadRecord]:
    return storage.list_recent(limit=limit)


@app.patch(
    "/api/leads/{lead_id}/status",
    response_model=LeadRecord,
    dependencies=[Depends(verify_internal_key)],
)
def update_status(lead_id: int, payload: StatusUpdate) -> LeadRecord:
    record = storage.update_status(lead_id, payload.status)
    if record is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return record
