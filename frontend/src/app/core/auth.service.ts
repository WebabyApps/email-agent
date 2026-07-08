import { Injectable, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, map, of, tap } from 'rxjs';

import { ApiService } from './api.service';
import { User } from './models';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  readonly user = signal<User | null>(null);
  readonly initialized = signal(false);

  loadSession() {
    return this.api.me().pipe(
      tap((user) => this.user.set(user)),
      map(() => true),
      catchError(() => {
        this.user.set(null);
        return of(false);
      }),
      tap(() => this.initialized.set(true))
    );
  }

  signOut(): void {
    this.api.logout().subscribe({
      next: () => {
        this.user.set(null);
        void this.router.navigateByUrl('/login');
      },
      error: () => {
        this.user.set(null);
        void this.router.navigateByUrl('/login');
      }
    });
  }
}
