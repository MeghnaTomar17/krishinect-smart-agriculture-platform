"""
KrishiNect - models/notification.py

Purpose:
    In-app notifications for farmers and buyers.

Responsibilities:
    - type, payload JSON, read flag
    - Future: push/email channel dispatch

Future Dependencies:
    - notification_service, notifications router

TODOs:
    - Enum notification types: message, listing, mandi_alert
"""

from typing import Any, Optional


class NotificationModelPlaceholder:
    id: Optional[str] = None
    user_id: Optional[str] = None
    type: str = ""
    payload: Any = None
    is_read: bool = False
