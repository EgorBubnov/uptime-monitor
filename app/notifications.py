import logging

import httpx
from pydantic import BaseModel, HttpUrl
from sqlalchemy import text

from app.database import get_engine


class ChannelCreate(BaseModel):
    webhook_url: HttpUrl


def register_channel(url: HttpUrl) -> int:
    with get_engine().begin() as connection:
        return connection.execute(text("""
            INSERT INTO notification_channels (user_id, webhook_url)
            SELECT id, :url FROM users WHERE username = 'demo'
            ON CONFLICT (user_id, webhook_url)
            DO UPDATE SET webhook_url = EXCLUDED.webhook_url
            RETURNING id
        """), {"url": str(url)}).scalar_one()


def deliver_webhooks(channels, event):
    for channel_id, url in channels:
        try:
            with httpx.stream("POST", url, json=event, timeout=5) as response:
                response.raise_for_status()
        except (httpx.HTTPError, httpx.InvalidURL):
            logging.warning("Webhook delivery failed for channel %s", channel_id)
