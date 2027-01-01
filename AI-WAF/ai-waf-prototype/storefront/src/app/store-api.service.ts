import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable, map } from 'rxjs';

export interface WafStatus {
  enabled: boolean;
  tau_low: number;
  tau_high: number;
  review_timeout_seconds: number;
  pending_count: number;
  brute_force_attempt_limit: number;
  brute_force_window_seconds: number;
}

export interface WafRequest {
  request_id: string;
  timestamp: string;
  method: string;
  path: string;
  attack_probability: number;
  attack_category: string;
  detection_evidence: string;
  remediation_advice: string;
  expires_at: number;
  request_details: {
    client_ip: string;
    query_string: string;
    content_type: string;
    headers: Array<{ name: string; value: string }>;
    body: string;
    body_truncated: boolean;
  };
}

export interface WafAlert {
  request_id: string;
  timestamp: string;
  method: string;
  path: string;
  attack_probability: number;
  attack_category: string;
  detection_evidence: string;
  remediation_advice: string;
  decision: string;
  review_decision?: string;
  request_details?: {
    client_ip: string;
    query_string: string;
    content_type: string;
    headers: Array<{ name: string; value: string }>;
    body: string;
    body_truncated: boolean;
  };
}

@Injectable({ providedIn: 'root' })
export class WafApiService {
  constructor(private readonly http: HttpClient) {}

  getStatus(): Observable<WafStatus> {
    return this.http.get<WafStatus>('/api/waf/status');
  }

  setFirewall(enabled: boolean): Observable<Pick<WafStatus, 'enabled'>> {
    return this.http.put<Pick<WafStatus, 'enabled'>>('/api/waf/status', { enabled });
  }

  getPendingRequests(): Observable<WafRequest[]> {
    return this.http
      .get<{ requests: WafRequest[] }>('/api/waf/requests')
      .pipe(map((response) => response.requests));
  }

  getRecentAlerts(): Observable<WafAlert[]> {
    return this.http
      .get<{ alerts: WafAlert[] }>('/api/waf/alerts')
      .pipe(map((response) => response.alerts));
  }

  decide(requestId: string, decision: 'ALLOW' | 'BLOCK'): Observable<{ decision: string }> {
    return this.http.post<{ decision: string }>(
      `/api/waf/requests/${encodeURIComponent(requestId)}/decision`,
      { decision },
    );
  }
}
