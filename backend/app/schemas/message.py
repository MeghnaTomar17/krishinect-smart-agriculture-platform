"""
KrishiNect - schemas/message.py

Purpose:
    Messaging DTOs for conversations.

Future Dependencies:
    - messages router, message_service, Chat.tsx

TODOs:
    - MessageCreate, MessageRead, ConversationSummary
"""

class MessageCreatePlaceholder:
    recipient_id: str = ""
    body: str = ""
    listing_id: str | None = None
