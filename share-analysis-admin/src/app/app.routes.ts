import { Routes } from '@angular/router';
import { DashboardPage } from './pages/dashboard-page';
import { OptionsPage } from './pages/options-page';
import { SectionPage } from './pages/section-page';

export const routes: Routes = [
  { path: '', component: DashboardPage, title: 'Overview | Share Analysis' },
  { path: 'options', component: OptionsPage, title: 'Option chain | Share Analysis' },
  { path: 'notebooks', component: SectionPage, title: 'Notebooks | Share Analysis', data: { eyebrow: 'Analysis workspace', title: 'Notebooks', description: 'Manage and run trusted analysis notebooks through the API.', icon: 'file' } },
  { path: 'imports', component: SectionPage, title: 'Data imports | Share Analysis', data: { eyebrow: 'Data operations', title: 'Data imports', description: 'Review historical bhavcopy imports and the latest ingestion activity.', icon: 'database' } },
  { path: '**', redirectTo: '' },
];
