import { Component, computed, ElementRef, inject, signal, ViewChild } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { Calendar } from '@primeicons/angular/calendar';
import { Refresh } from '@primeicons/angular/refresh';
import { ButtonDirective } from 'primeng/button';
import { ExpiryList, OptionChainSnapshot, OptionContract, OptionStrike, OptionsApi } from '../services/options-api';

@Component({
  selector: 'app-options-page',
  imports: [ButtonDirective, Calendar, Refresh],
  templateUrl: './options-page.html',
  styleUrl: './options-page.scss',
})
export class OptionsPage {
  private readonly api = inject(OptionsApi);
  private scrollToAtmOnRender = false;
  private readonly numberFormatter = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 });
  private readonly compactFormatter = new Intl.NumberFormat('en-IN', {
    notation: 'compact',
    maximumFractionDigits: 1,
  });
  protected readonly expiries = signal<string[]>([]);
  protected readonly selectedExpiry = signal('');
  protected readonly snapshot = signal<OptionChainSnapshot | null>(null);
  protected readonly loadingExpiries = signal(true);
  protected readonly loadingChain = signal(false);
  protected readonly error = signal('');
  protected readonly spotPrice = computed(() => {
    const rows = this.snapshot()?.strikes ?? [];
    const value = rows.find((row) => row.call?.underlying_price || row.put?.underlying_price);
    return Number(value?.call?.underlying_price ?? value?.put?.underlying_price ?? 0);
  });
  protected readonly maxOpenInterest = computed(() =>
    Math.max(
      ...((this.snapshot()?.strikes ?? []).flatMap((row) => [row.call?.open_interest ?? 0, row.put?.open_interest ?? 0])),
      1,
    ),
  );
  protected readonly atmStrike = computed(() => {
    const price = this.spotPrice();
    const rows = this.snapshot()?.strikes ?? [];
    if (!rows.length || !price) return null;
    return rows.reduce((nearest, row) =>
      Math.abs(Number(row.strike_price) - price) < Math.abs(Number(nearest.strike_price) - price) ? row : nearest,
    ).strike_price;
  });

  constructor() {
    this.loadExpiries();
  }

  @ViewChild('tableScroll')
  set tableScroll(element: ElementRef<HTMLDivElement> | undefined) {
    if (!element || !this.scrollToAtmOnRender) return;
    this.scrollToAtmOnRender = false;
    requestAnimationFrame(() => {
      element.nativeElement
        .querySelector<HTMLTableRowElement>('tr.atm-row')
        ?.scrollIntoView({ behavior: 'smooth', block: 'center', inline: 'nearest' });
    });
  }

  protected loadExpiries(): void {
    this.loadingExpiries.set(true);
    this.error.set('');
    this.api.getExpiries().subscribe({
      next: (response: ExpiryList) => {
        this.expiries.set(response.expiries);
        this.loadingExpiries.set(false);
        if (response.expiries.length) {
          const firstExpiry = response.expiries[0];
          this.selectedExpiry.set(firstExpiry);
          this.loadChain(firstExpiry);
        }
      },
      error: (error: HttpErrorResponse) => {
        this.loadingExpiries.set(false);
        this.error.set(this.errorMessage(error, 'Could not load expiries. Check that the API and database are running.'));
      },
    });
  }

  protected onExpiryChange(expiry: string): void {
    if (!expiry || expiry === this.selectedExpiry()) return;
    this.selectedExpiry.set(expiry);
    this.loadChain(expiry);
  }

  protected refreshChain(): void {
    const expiry = this.selectedExpiry();
    if (expiry) this.loadChain(expiry);
  }

  private loadChain(expiry: string): void {
    this.loadingChain.set(true);
    this.snapshot.set(null);
    this.error.set('');
    this.api.getChain(expiry).subscribe({
      next: (snapshot) => {
        this.scrollToAtmOnRender = true;
        this.snapshot.set(snapshot);
        this.loadingChain.set(false);
      },
      error: (error: HttpErrorResponse) => {
        this.loadingChain.set(false);
        this.error.set(this.errorMessage(error, 'Could not load this option chain.'));
      },
    });
  }

  protected formatExpiry(value: string): string {
    return new Intl.DateTimeFormat('en-IN', { day: '2-digit', month: 'short', year: 'numeric' })
      .format(new Date(`${value}T12:00:00`));
  }

  protected formatNumber(value: number | string | null | undefined): string {
    if (value === null || value === undefined || value === '') return '—';
    return this.numberFormatter.format(Number(value));
  }

  protected formatCompact(value: number | null | undefined): string {
    if (value === null || value === undefined) return '—';
    return this.compactFormatter.format(value);
  }

  protected signedNumber(value: number | null | undefined): string {
    if (value === null || value === undefined) return '—';
    return `${value > 0 ? '+' : ''}${this.formatCompact(value)}`;
  }

  protected titleNumber(value: number | null | undefined): string {
    return value === null || value === undefined ? 'No value' : this.numberFormatter.format(value);
  }

  protected oiWidth(value: number | null | undefined): number {
    if (value === null || value === undefined) return 0;
    return Math.max(2, (value / this.maxOpenInterest()) * 100);
  }

  protected isAtm(row: OptionStrike): boolean {
    return row.strike_price === this.atmStrike();
  }

  protected isBelowAtm(row: OptionStrike): boolean {
    const atm = Number(this.atmStrike());
    return atm > 0 && Number(row.strike_price) < atm;
  }

  protected isAboveAtm(row: OptionStrike): boolean {
    const atm = Number(this.atmStrike());
    return atm > 0 && Number(row.strike_price) > atm;
  }

  protected price(contract: OptionContract | null): string {
    return this.formatNumber(contract?.last_price ?? contract?.close_price);
  }

  private errorMessage(error: HttpErrorResponse | Error, fallback: string): string {
    if (error.name === 'TimeoutError') {
      return 'The options API did not respond within 30 seconds. Check the API and database, then retry.';
    }
    if (!(error instanceof HttpErrorResponse)) return fallback;
    const detail = error.error?.detail;
    if (typeof detail === 'string') return detail;
    if (error.status === 0) return 'Cannot reach the API. Start the FastAPI server on port 8000 and reload.';
    return fallback;
  }
}
