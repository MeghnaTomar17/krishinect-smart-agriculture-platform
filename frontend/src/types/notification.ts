export interface Notification {
  id: string;
  type: string;
  payload: Record<string, string | boolean | null>;
  is_read: boolean;
  created_at: string;
}
