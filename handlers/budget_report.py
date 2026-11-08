"""
Weekly budget report from budget-site PostgreSQL.
"""

import logging
import os
from datetime import datetime, timedelta, timezone

import psycopg2
import psycopg2.extras
from telegram import Update
from telegram.ext import ContextTypes

import db
import i18n

logger = logging.getLogger(__name__)

BUDGET_DATABASE_URL = os.environ.get("BUDGET_DATABASE_URL", "")

_SQL = """
    SELECT c.name, c.icon, SUM(o.amount) AS total
    FROM operations o
    JOIN categories c ON o.category_id = c.id
    WHERE o.type = 'expense'
      AND o.deleted_at IS NULL
      AND o.operation_date >= %s
      AND o.operation_date < %s
    GROUP BY c.id, c.name, c.icon
    ORDER BY total DESC
"""


def _fetch_expenses(date_from: datetime, date_to: datetime) -> list | None:
    if not BUDGET_DATABASE_URL:
        logger.error("BUDGET_DATABASE_URL is not set")
        return None
    try:
        with psycopg2.connect(BUDGET_DATABASE_URL) as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(_SQL, (date_from, date_to))
                return [dict(r) for r in cur.fetchall()]
    except Exception as e:
        logger.error("Budget DB query failed: %s", e)
        return None


def _format_report(rows: list, date_from: datetime, date_to: datetime, lang: str) -> str:
    d1 = date_from.strftime("%-d %b")
    d2 = (date_to - timedelta(seconds=1)).strftime("%-d %b")
    lines = [i18n.t(lang, "budget_header", d1=d1, d2=d2)]
    if not rows:
        lines.append(i18n.t(lang, "budget_no_data"))
        return "\n".join(lines)
    total = sum(r["total"] for r in rows)
    for row in rows:
        icon = f"{row['icon']} " if row["icon"] else ""
        lines.append(f"{icon}{row['name']}: {row['total']:.2f} €")
    lines.append("")
    lines.append(i18n.t(lang, "budget_total", total=f"{total:.2f}"))
    return "\n".join(lines)


def _current_week_range() -> tuple[datetime, datetime]:
    now = datetime.now(timezone.utc)
    date_from = now.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=now.weekday())
    return date_from, date_from + timedelta(days=7)


async def budget_report_job(context: ContextTypes.DEFAULT_TYPE):
    date_from, date_to = _current_week_range()
    rows = _fetch_expenses(date_from, date_to)
    if rows is None:
        return

    users = db.get_all_users()
    for user in users:
        lang = user.get("language", "en")
        msg = _format_report(rows, date_from, date_to, lang)
        try:
            await context.bot.send_message(chat_id=user["chat_id"], text=msg)
        except Exception as e:
            logger.error("Failed to send budget report to %s: %s", user["chat_id"], e)


async def cmd_budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user = db.get_or_create_user(chat_id)
    lang = user.get("language", "en")

    now = datetime.now(timezone.utc)
    date_from = now - timedelta(hours=168)
    rows = _fetch_expenses(date_from, now)
    if rows is None:
        return

    msg = _format_report(rows, date_from, now, lang)
    await update.message.reply_text(msg)
