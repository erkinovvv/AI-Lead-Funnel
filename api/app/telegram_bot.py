from html import escape

from app.models import LeadRecord, LeadStatus
from app.storage import LeadStorage
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

STATUS_LABELS = {
    LeadStatus.NEW: "🆕 новый",
    LeadStatus.IN_PROGRESS: "🔄 в работе",
    LeadStatus.CLOSED: "✅ закрыт",
}


class ManagerBot:
    """Telegram-бот менеджера для просмотра лидов и смены статусов."""

    def __init__(self, token: str, manager_chat_id: str, storage: LeadStorage) -> None:
        self.manager_chat_id = str(manager_chat_id)
        self.storage = storage
        self.app = Application.builder().token(token).build()
        self.app.add_handler(CommandHandler("start", self.start))
        self.app.add_handler(CommandHandler("leads", self.leads))
        self.app.add_handler(
            CallbackQueryHandler(self.status_callback, pattern=r"^status:")
        )

    async def start_polling(self) -> None:
        await self.app.initialize()
        await self.app.start()
        if self.app.updater is not None:
            await self.app.updater.start_polling(drop_pending_updates=True)

    async def stop(self) -> None:
        if self.app.updater is not None:
            await self.app.updater.stop()
        await self.app.stop()
        await self.app.shutdown()

    def _is_manager(self, update: Update) -> bool:
        chat = update.effective_chat
        return chat is not None and str(chat.id) == self.manager_chat_id

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._is_manager(update):
            await update.effective_message.reply_text(
                "Бот доступен только менеджеру проекта."
            )
            return
        await update.effective_message.reply_text(
            "Привет! Я бот AI Lead Funnel.\n\n"
            "Команды:\n"
            "/leads — последние лиды\n\n"
            "Статусы можно менять кнопками под карточкой лида."
        )

    async def leads(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        if not self._is_manager(update):
            await update.effective_message.reply_text("Нет доступа.")
            return

        records = self.storage.list_recent(limit=10)
        if not records:
            await update.effective_message.reply_text("Пока нет лидов.")
            return

        for record in records:
            await update.effective_message.reply_html(
                self.format_lead(record), reply_markup=self.status_keyboard(record.id)
            )

    async def status_callback(
        self, update: Update, context: ContextTypes.DEFAULT_TYPE
    ) -> None:
        if not self._is_manager(update):
            if update.callback_query:
                await update.callback_query.answer("Нет доступа", show_alert=True)
            return

        query = update.callback_query
        if query is None or query.data is None:
            return

        _, raw_lead_id, raw_status = query.data.split(":", maxsplit=2)
        record = self.storage.update_status(int(raw_lead_id), LeadStatus(raw_status))
        if record is None:
            await query.answer("Лид не найден", show_alert=True)
            return

        await query.answer(f"Статус: {STATUS_LABELS[record.status]}")
        await query.edit_message_text(
            text=self.format_lead(record),
            parse_mode=ParseMode.HTML,
            reply_markup=self.status_keyboard(record.id),
        )

    @staticmethod
    def status_keyboard(lead_id: int) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "🆕 Новый", callback_data=f"status:{lead_id}:new"
                    ),
                    InlineKeyboardButton(
                        "🔄 В работе", callback_data=f"status:{lead_id}:in_progress"
                    ),
                ],
                [
                    InlineKeyboardButton(
                        "✅ Закрыт", callback_data=f"status:{lead_id}:closed"
                    )
                ],
            ]
        )

    @staticmethod
    def format_lead(record: LeadRecord) -> str:
        lead = record.lead
        q = record.qualification
        return (
            f"<b>Лид #{record.id}</b> · {STATUS_LABELS[record.status]}\n"
            f"<b>Score:</b> {q.score}/10 · <b>{escape(q.segment)}</b>\n\n"
            f"<b>Имя:</b> {escape(lead.name)}\n"
            f"<b>Контакт:</b> {escape(lead.contact)}\n"
            f"<b>Бюджет:</b> {escape(lead.budget)}\n\n"
            f"<b>Запрос:</b> {escape(lead.request)}\n\n"
            f"<b>AI summary:</b> {escape(q.summary)}\n"
            f"<b>Next action:</b> {escape(q.next_action)}"
        )
