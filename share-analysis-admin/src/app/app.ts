import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { Bell } from '@primeicons/angular/bell';
import { ChartBar } from '@primeicons/angular/chart-bar';
import { ChevronDown } from '@primeicons/angular/chevron-down';
import { Database } from '@primeicons/angular/database';
import { File } from '@primeicons/angular/file';
import { Home } from '@primeicons/angular/home';
import { ButtonDirective } from 'primeng/button';

@Component({
  imports: [RouterLink, RouterLinkActive, RouterOutlet, ButtonDirective, Bell, ChartBar, ChevronDown, Database, File, Home],
  selector: 'app-root',
  styleUrl: './app.scss',
  templateUrl: './app.html',
})
export class App {
  protected readonly navigation = [
    { label: 'Overview', path: '/', icon: 'home' },
    { label: 'Option chain', path: '/options', icon: 'chart-bar' },
    { label: 'Notebooks', path: '/notebooks', icon: 'file' },
    { label: 'Data imports', path: '/imports', icon: 'database' },
  ];
}
