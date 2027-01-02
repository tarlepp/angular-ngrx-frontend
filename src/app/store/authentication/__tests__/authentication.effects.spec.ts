import { TestBed } from '@angular/core/testing';
import { provideMockActions } from '@ngrx/effects/testing';
import { Action } from '@ngrx/store';
import { MockStore, provideMockStore } from '@ngrx/store/testing';
import { Observable, of } from 'rxjs';

import { Role } from 'src/app/auth/enums';
import { UserDataInterface } from 'src/app/auth/interfaces';
import { AuthenticationService } from 'src/app/auth/services';
import { Language, Locale } from 'src/app/shared/enums';
import { SnackbarService } from 'src/app/shared/services';
import { authenticationActions, layoutActions, layoutSelectors } from 'src/app/store';
import { AuthenticationEffects } from 'src/app/store/authentication/authentication.effects';

describe('AuthenticationEffects', (): void => {
  const userData: UserDataInterface = {
    roles: [Role.ROLE_USER],
    localization: {
      language: Language.FINNISH,
      locale: Locale.FINNISH,
      timezone: 'Europe/Helsinki',
    },
  };

  const getActions = (isUserLocalizationUsed: boolean): Array<Action> => {
    TestBed.configureTestingModule({
      providers: [
        AuthenticationEffects,
        provideMockActions((): Observable<Action> => of(authenticationActions.loginSuccess({ userData }))),
        provideMockStore(),
        { provide: AuthenticationService, useValue: {} },
        { provide: SnackbarService, useValue: {} },
      ],
    });

    TestBed.inject(MockStore).overrideSelector(layoutSelectors.selectIsUserLocalizationUsed, isUserLocalizationUsed);

    const actions: Array<Action> = [];

    TestBed.inject(AuthenticationEffects)['loginSuccessEffect$'].subscribe((action: Action): number => actions.push(action));

    return actions;
  };

  it('should use localization of the user after login', (): void => {
    expect(getActions(false)).toEqual([
      layoutActions.updateUserLocalization({ localization: userData.localization }),
      authenticationActions.profile(),
    ]);
  });

  it('should only fetch the profile when localization of the user is already in use', (): void => {
    expect(getActions(true)).toEqual([authenticationActions.profile()]);
  });
});
