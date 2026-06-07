"""
KrishiNect - models/message.py

Purpose:
    Internal messaging between buyers and farmers.

Responsibilities:
    - thread/conversation grouping, read status
    - Optional link to crop_listing for context

Future Dependencies:
    - message_service, messages router, Chat.tsx

TODOs:
    - Consider conversation_id for threading
"""

from typing import Optional

from app.core.constants import MessageStatus


class MessageModelPlaceholder:
    id: Optional[str] = None
    sender_id: Optional[str] = None
    recipient_id: Optional[str] = None
    listing_id: Optional[str] = None
    body: str = ""
    status: MessageStatus = MessageStatus.SENT
