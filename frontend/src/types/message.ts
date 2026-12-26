export type MessageStatus = 'sent' | 'read' | 'archived';

export interface Message {
  id: string;
  sender_id: string;
  recipient_id: string;
  listing_id: string | null;
  body: string;
  status: MessageStatus;
  created_at: string;
  sender_name: string | null;
  recipient_name: string | null;
}

export interface MessageCursor {
  beforeCreatedAt: string;
  beforeId: string;
}

export interface ConversationPage {
  messages: Message[];
  hasMore: boolean;
  nextCursor: MessageCursor | null;
}

export interface ConversationSummary {
  other_user_id: string;
  other_user_name: string;
  last_message: string;
  last_message_at: string;
  unread_count: number;
  listing_id: string | null;
  listing_title: string | null;
}

export interface SendMessagePayload {
  body: string;
  recipient_id?: string;
  listing_id?: string;
}
