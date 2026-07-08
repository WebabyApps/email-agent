import { Component, computed, inject, signal } from '@angular/core';
import { DatePipe, DecimalPipe } from '@angular/common';

import { ApiService } from '../../core/api.service';
import { AuthService } from '../../core/auth.service';
import { DashboardStats, EmailMessage, ProposedAction } from '../../core/models';

@Component({
  selector: 'app-workspace',
  standalone: true,
  imports: [DatePipe, DecimalPipe],
  templateUrl: './workspace.component.html'
})
export class WorkspaceComponent {
  private readonly api = inject(ApiService);
  readonly auth = inject(AuthService);

  readonly stats = signal<DashboardStats | null>(null);
  readonly emails = signal<EmailMessage[]>([]);
  readonly actions = signal<ProposedAction[]>([]);
  readonly loading = signal(true);
  readonly error = signal('');

  readonly categories = computed(() => this.stats()?.category_counts ?? []);

  constructor() {
    this.refresh();
  }

  refresh(): void {
    this.loading.set(true);
    this.error.set('');
    this.api.dashboard().subscribe({
      next: (stats) => this.stats.set(stats),
      error: () => this.error.set('Nie udalo sie pobrac statystyk.')
    });
    this.api.emails().subscribe({
      next: (emails) => this.emails.set(emails),
      error: () => this.error.set('Nie udalo sie pobrac maili.')
    });
    this.api.actions().subscribe({
      next: (actions) => {
        this.actions.set(actions);
        this.loading.set(false);
      },
      error: () => {
        this.error.set('Nie udalo sie pobrac akcji.');
        this.loading.set(false);
      }
    });
  }

  addDemoEmail(): void {
    this.api.createDemoEmail().subscribe({
      next: () => this.refresh(),
      error: () => this.error.set('Nie udalo sie dodac maila demo.')
    });
  }

  signOut(): void {
    this.auth.signOut();
  }
}
