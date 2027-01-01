import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, inject, signal } from '@angular/core';
import { finalize } from 'rxjs';
import { WafAlert, WafApiService, WafRequest, WafStatus } from './store-api.service';

@Component({
  selector: 'app-root',
  styleUrl: './app.css',
  templateUrl: './app.html',
})
export class App {
  private readonly destroyRef = inject(DestroyRef);
  readonly status = signal<WafStatus | null>(null);
  readonly pendingRequests = signal<WafRequest[]>([]);
  readonly recentAlerts = signal<WafAlert[]>([]);
  readonly busyRequests = signal(new Set<string>());
  readonly expandedRequestId = signal<string | null>(null);
  readonly loading = signal(true);
  readonly errorMessage = signal('');
  constructor(private readonly api: WafApiService) {
    this.refresh();
    const timer = window.setInterval(() => this.refresh(), 2000);
    this.destroyRef.onDestroy(() => window.clearInterval(timer));
  }

  refresh(): void {
    this.api.getStatus().subscribe({
      next: (status) => {
        this.status.set(status);
        this.loading.set(false);
      },
      error: (error: unknown) => {
        this.loading.set(false);
        this.showError(error);
      },
    });
    this.api.getPendingRequests().subscribe({
      next: (requests) => this.pendingRequests.set(requests),
      error: (error: unknown) => this.showError(error),
    });
    this.api.getRecentAlerts().subscribe({
      next: (alerts) => this.recentAlerts.set(alerts),
      error: (error: unknown) => this.showError(error),
    });
  }

  toggleFirewall(): void {
    const enabled = !(this.status()?.enabled ?? false);
    this.api.setFirewall(enabled).subscribe({
      next: (status) => {
        const current = this.status();
        if (current) this.status.set({ ...current, ...status });
        this.errorMessage.set('');
      },
      error: (error: unknown) => this.showError(error),
    });
  }

  toggleRequestDetails(requestId: string): void {
    this.expandedRequestId.update((current) => current === requestId ? null : requestId);
  }

  decide(requestId: string, decision: 'ALLOW' | 'BLOCK'): void {
    this.busyRequests.update((current) => new Set(current).add(requestId));
    this.api
      .decide(requestId, decision)
      .pipe(
        finalize(() =>
        this.busyRequests.update((current) => {
          const next = new Set(current);
          next.delete(requestId);
          return next;
        }),
        ),
      )
      .subscribe({
        next: () => {
          this.errorMessage.set('');
          this.refresh();
        },
        error: (error: unknown) => this.showError(error),
      });
  }

  formatProbability(value: number): string {
    return `${(value * 100).toFixed(1)}%`;
  }

  formatTimestamp(value: string): string {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value;
    return new Intl.DateTimeFormat("vi-VN", {
      timeZone: "Asia/Ho_Chi_Minh",
      year: "numeric", month: "2-digit", day: "2-digit",
      hour: "2-digit", minute: "2-digit", second: "2-digit",
      fractionalSecondDigits: 3, hour12: false,
    }).format(date) + " (UTC+7)";
  }

  formatAttackCategory(category: string): string {
    const labels: Record<string, string> = {
      SQLI: 'SQL Injection',
      XSS: 'Cross-Site Scripting (XSS)',
      PATH_TRAVERSAL: 'Path Traversal',
      BRUTE_FORCE: 'Brute Force',
      AUTOMATED_SCANNER: 'Công cụ dò quét tự động',
      SUSPICIOUS: 'Đáng ngờ',
      UNCLASSIFIED: 'Chưa phân loại',
    };
    return labels[category] ?? category;
  }

  private showError(error: unknown): void {
    const response = error instanceof HttpErrorResponse ? error.error : null;
    this.errorMessage.set(
      response?.error ??
        response?.detail ??
        (error instanceof Error ? error.message : 'Không thể kết nối tới AI-WAF.'),
    );
  }
}
