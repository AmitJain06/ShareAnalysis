import { Component, inject, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { ChartBar } from '@primeicons/angular/chart-bar';
import { Database } from '@primeicons/angular/database';
import { File } from '@primeicons/angular/file';
import { Plus } from '@primeicons/angular/plus';
import { ButtonDirective } from 'primeng/button';

interface SectionDetails {
  eyebrow: string;
  title: string;
  description: string;
  icon: string;
}

@Component({
  selector: 'app-section-page',
  imports: [ButtonDirective, ChartBar, Database, File, Plus, RouterLink],
  template: `
    <section class="section-page" aria-labelledby="section-title">
      <div class="section-heading">
        <div>
          <div class="eyebrow"><span class="eyebrow-line"></span>{{ page().eyebrow }}</div>
          <h1 id="section-title">{{ page().title }}</h1>
          <p>{{ page().description }}</p>
        </div>
        <button pButton class="primary-button" type="button">
          <svg data-p-icon="plus" size="15" aria-hidden="true"></svg><span>{{ actionLabel() }}</span>
        </button>
      </div>
      <div class="section-card">
        <span class="section-icon">
          @switch (page().icon) {
            @case ('chart-bar') { <svg data-p-icon="chart-bar" size="22" aria-hidden="true"></svg> }
            @case ('file') { <svg data-p-icon="file" size="22" aria-hidden="true"></svg> }
            @case ('database') { <svg data-p-icon="database" size="22" aria-hidden="true"></svg> }
          }
        </span>
        <h2>{{ page().title }} workspace</h2>
        <p>This section is ready for API integration. The admin navigation and page routing are in place.</p>
        <a routerLink="/" class="back-link">Back to overview <span>→</span></a>
      </div>
    </section>
  `,
  styles: [`
    :host { display: block; }
    .section-page { display: grid; gap: 24px; }
    .section-heading { display: flex; align-items: center; justify-content: space-between; gap: 20px; }
    .eyebrow { display: flex; align-items: center; gap: 8px; margin-bottom: 11px; color: #7c899c; font-size: 9px; font-weight: 750; letter-spacing: 1.35px; text-transform: uppercase; }
    .eyebrow-line { width: 16px; height: 2px; border-radius: 2px; background: var(--blue); }
    h1 { margin: 0; color: var(--ink); font-size: 30px; font-weight: 690; letter-spacing: -1.2px; }
    .section-heading p { margin: 8px 0 0; color: var(--muted); font-size: 13px; }
    .primary-button { display: inline-flex; min-height: 36px; align-items: center; gap: 8px; padding: 0 13px; border: 1px solid var(--navy); border-radius: 9px; background: var(--navy); color: white; font-size: 11px; font-weight: 650; cursor: pointer; }
    .section-card { display: grid; min-height: 350px; place-content: center; justify-items: center; padding: 30px; border: 1px solid #e7ebf0; border-radius: 12px; background: white; text-align: center; }
    .section-icon { display: grid; width: 52px; height: 52px; place-items: center; border-radius: 15px; background: #edf3ff; color: #5279c5; }
    h2 { margin: 17px 0 0; color: #2b394d; font-size: 17px; font-weight: 700; }
    .section-card p { max-width: 440px; margin: 8px 0 0; color: #8994a4; font-size: 12px; line-height: 1.6; }
    .back-link { margin-top: 20px; color: #5274b3; font-size: 11px; font-weight: 650; text-decoration: none; }
    .back-link span { margin-left: 4px; }
    @media (max-width: 560px) { .section-heading { align-items: flex-start; flex-direction: column; } }
  `],
})
export class SectionPage {
  private readonly route = inject(ActivatedRoute);
  protected readonly page = signal<SectionDetails>(this.route.snapshot.data as SectionDetails);

  constructor() {
    this.route.data.subscribe((data) => this.page.set(data as SectionDetails));
  }

  protected actionLabel(): string {
    switch (this.page().icon) {
      case 'chart-bar': return 'Select expiry';
      case 'file': return 'New notebook';
      default: return 'Start import';
    }
  }
}
