export type InquiryStatus = 'pending' | 'responded' | 'declined' | 'withdrawn' | 'closed';

export interface Inquiry {
  id: string;
  listing_id: string;
  listing_title: string;
  quantity: string;
  unit: string;
  proposed_price: string | null;
  asking_price: string;
  note: string | null;
  pickup_timeframe: string | null;
  status: InquiryStatus;
  farmer_response: string | null;
  created_at: string;
  counterpart_user_id: string;
  counterpart_name: string;
}

export interface KnowledgePassage {
  document_title: string;
  publisher: string;
  licence: string;
  url: string | null;
  published_on: string | null;
  section: string | null;
  excerpt: string;
}

export interface KnowledgeSearchResult {
  corpus_documents: number;
  sufficient_evidence: boolean;
  passages: KnowledgePassage[];
}

export interface AdminOverview {
  users_by_role: Record<string, number>;
  suspended_users: number;
  listings_by_status: Record<string, number>;
  hidden_listings: number;
  open_reports: number;
  market_data_rows: number;
  market_sources: { source: string; latest_observation: string | null; is_stale: boolean; rejected_count: number }[];
  weather_provider: string;
}

export interface AdminUser {
  id: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface AdminListing {
  id: string;
  title: string;
  status: string;
  farmer_name: string;
  hidden_at: string | null;
  hidden_reason: string | null;
}

export interface Report {
  id: string;
  listing_id: string;
  listing_title: string;
  reason: string;
  status: string;
  created_at: string;
}

export interface AuditEvent {
  id: string;
  action: string;
  target_type: string;
  reason: string;
  created_at: string;
}
