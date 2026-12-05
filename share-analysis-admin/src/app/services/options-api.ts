import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, timeout } from 'rxjs';

export interface OptionContract {
  instrument_id: number;
  trading_symbol: string | null;
  open_price: string | null;
  high_price: string | null;
  low_price: string | null;
  close_price: string | null;
  last_price: string | null;
  previous_close_price: string | null;
  underlying_price: string | null;
  settlement_price: string | null;
  traded_volume: number | null;
  traded_value: string | null;
  trade_count: number | null;
  open_interest: number | null;
  change_in_open_interest: number | null;
  lot_size: number | null;
}

export interface OptionStrike {
  strike_price: string;
  call: OptionContract | null;
  put: OptionContract | null;
}

export interface OptionChainSnapshot {
  underlying: string;
  expiry_date: string;
  snapshot_date: string;
  snapshot_time: string;
  data_source: string;
  strikes: OptionStrike[];
}

export interface ExpiryList {
  underlying: string;
  as_of_date: string;
  through_date: string;
  expiries: string[];
}

@Injectable({ providedIn: 'root' })
export class OptionsApi {
  private readonly http = inject(HttpClient);
  // Keep API requests on /api so they do not collide with the Angular /options route.
  private readonly baseUrl = '/api/options';

  getExpiries(): Observable<ExpiryList> {
    return this.http.get<ExpiryList>(`${this.baseUrl}/expiries`).pipe(timeout({ first: 30000 }));
  }

  getChain(expiry: string): Observable<OptionChainSnapshot> {
    return this.http.get<OptionChainSnapshot>(`${this.baseUrl}/chain/${expiry}`).pipe(timeout({ first: 30000 }));
  }
}
