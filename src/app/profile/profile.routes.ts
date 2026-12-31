import { inject } from '@angular/core';
import { ActivatedRoute, Routes, UrlTree } from '@angular/router';
import { Observable } from 'rxjs';

import { AuthenticationGuard } from 'src/app/auth/guards';
import { ProfileComponent } from 'src/app/profile/profile.component';

export const profileRoutes: Routes = [
  {
    path: '',
    pathMatch: 'full',
    canActivate: [
      (): Observable<boolean|UrlTree> => inject(AuthenticationGuard).canActivate(inject(ActivatedRoute).snapshot),
    ],
    component: ProfileComponent,
  },
];
