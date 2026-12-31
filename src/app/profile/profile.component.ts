import { AsyncPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, OnInit } from '@angular/core';
import { TranslocoPipe } from '@jsverse/transloco';
import { FlexFillDirective, LayoutAlignDirective, LayoutDirective } from '@ngbracket/ngx-layout/flex';
import { Store } from '@ngrx/store';
import { Observable } from 'rxjs';
import { filter, take } from 'rxjs/operators';

import { UserProfileInterface } from 'src/app/auth/interfaces';
import { authenticationActions, authenticationSelectors } from 'src/app/store';

@Component({
  selector: 'app-profile',
  templateUrl: './profile.component.html',
  styleUrls: ['./profile.component.scss'],
  changeDetection: ChangeDetectionStrategy.OnPush,
  imports: [
    AsyncPipe,
    FlexFillDirective,
    LayoutDirective,
    LayoutAlignDirective,
    TranslocoPipe,
  ],
})
export class ProfileComponent implements OnInit {
  public readonly profile$: Observable<UserProfileInterface|null>;
  public readonly loading$: Observable<boolean>;

  private readonly store: Store = inject(Store);

  /**
   * Constructor of the class, where we DI all services that we need to use
   * within this component and initialize needed properties.
   */
  public constructor() {
    this.profile$ = this.store.select(authenticationSelectors.selectProfile);
    this.loading$ = this.store.select(authenticationSelectors.selectIsLoading);
  }

  /**
   * A callback method that is invoked immediately after the default change
   * detector has checked the directive's data-bound properties for the first
   * time, and before any of the view or content children have been checked.
   * It is invoked only once when the directive is instantiated.
   *
   * Fetch the latest profile when user opens this page. Profile is already
   * loading if user has just reloaded the application on this page.
   */
  public ngOnInit(): void {
    this.loading$
      .pipe(
        take(1),
        filter((loading: boolean): boolean => !loading),
      )
      .subscribe((): void => this.store.dispatch(authenticationActions.profile()));
  }
}
