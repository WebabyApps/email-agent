export interface Organization {
  id: string;
  name: string;
  slug: string;
}

export interface User {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface AuthSession {
  token: {
    access_token: string;
    token_type: string;
  };
  user: User;
  organization: Organization;
}

export interface EmailMessage {
  id: string;
  mail_account_id: string | null;
  subject: string;
  sender: string;
  recipients: string[];
  received_at: string | null;
  category: string;
  classification_confidence: number;
  classification_explanation: string;
  requires_reply: boolean;
  is_read: boolean;
  labels: string[];
  created_at: string;
}

export interface DashboardStats {
  emails: number;
  invoices: number;
  meetings: number;
  tasks: number;
  contacts: number;
  unread_emails: number;
  requires_reply: number;
  top_senders: Array<{ sender: string; count: number }>;
  category_counts: Array<{ category: string; count: number }>;
}

export interface ProposedAction {
  id: string;
  email_id: string | null;
  action_type: string;
  status: string;
  payload: Record<string, unknown>;
  reason: string;
  created_at: string;
}
