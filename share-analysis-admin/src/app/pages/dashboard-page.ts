import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ArrowUpRight } from '@primeicons/angular/arrow-up-right';
import { Calendar } from '@primeicons/angular/calendar';
import { ChartBar } from '@primeicons/angular/chart-bar';
import { Clock } from '@primeicons/angular/clock';
import { Database } from '@primeicons/angular/database';
import { Download } from '@primeicons/angular/download';
import { File } from '@primeicons/angular/file';
import { Refresh } from '@primeicons/angular/refresh';
import { Sparkles } from '@primeicons/angular/sparkles';
import { ButtonDirective } from 'primeng/button';

@Component({
  selector: 'app-dashboard-page',
  imports: [RouterLink, ButtonDirective, ArrowUpRight, Calendar, ChartBar, Clock, Database, Download, File, Refresh, Sparkles],
  templateUrl: './dashboard-page.html',
  styleUrl: './dashboard-page.scss',
})
export class DashboardPage {
  protected readonly today = new Intl.DateTimeFormat('en-IN', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(new Date());
}
