import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

import { environment } from '../../environments/environment';
import { AuthSession, DashboardStats, EmailMessage, ProposedAction, User } from './models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly baseUrl = environment.apiUrl;

  login(email: string, password: string): Observable<AuthSession> {
    return this.http.post<AuthSession>(`${this.baseUrl}/auth/login`, { email, password });
  }

  register(payload: {
    email: string;
    password: string;
    full_name: string;
    organization_name?: string;
  }): Observable<AuthSession> {
    return this.http.post<AuthSession>(`${this.baseUrl}/auth/register`, payload);
  }

  me(): Observable<User> {
    return this.http.get<User>(`${this.baseUrl}/auth/me`);
  }

  logout(): Observable<{ status: string }> {
    return this.http.post<{ status: string }>(`${this.baseUrl}/auth/logout`, {});
  }

  dashboard(): Observable<DashboardStats> {
    return this.http.get<DashboardStats>(`${this.baseUrl}/dashboard`);
  }

  emails(): Observable<EmailMessage[]> {
    return this.http.get<EmailMessage[]>(`${this.baseUrl}/emails`);
  }

  actions(): Observable<ProposedAction[]> {
    return this.http.get<ProposedAction[]>(`${this.baseUrl}/actions`);
  }

  createDemoEmail(): Observable<EmailMessage> {
    return this.http.post<EmailMessage>(`${this.baseUrl}/emails`, {
      subject: 'Faktura FV/2026/07/001 - termin platnosci 2026-07-20',
      sender: 'Anna Kowalska <anna@example.com>',
      recipients: ['owner@example.com'],
      body_text:
        'Faktura nr FV/2026/07/001. Kontrahent: Example Sp. z o.o. NIP 123-456-78-90. Netto 1000,00 VAT 230,00 brutto 1230,00 PLN. Termin platnosci 2026-07-20.'
    });
  }
}
