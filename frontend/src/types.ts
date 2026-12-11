export interface LeakRecord {
  id: number;
  leak_id: string;
  pipe_id: string;
  pipe_name: string;
  status: 'ACTIVE' | 'RESOLVED';
  created_at: string;
  resolved_at: string | null;
  mechanic_name: string | null;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  role: string;
}

export interface LeakHistoryResponse {
  count: number;
  records: LeakRecord[];
}
