import { Role } from 'src/app/auth/enums';
import { UserDataInterface, UserProfileInterface } from 'src/app/auth/interfaces';
import { Language, Locale } from 'src/app/shared/enums';
import { ServerErrorInterface } from 'src/app/shared/interfaces';
import { authenticationActions } from 'src/app/store/authentication/authentication.actions';
import { authenticationReducer } from 'src/app/store/authentication/authentication.reducer';
import { AuthenticationState } from 'src/app/store/authentication/authentication.state';

describe('authenticationReducer', (): void => {
  const credentials = { username: 'example', password: 'example' };
  const error: ServerErrorInterface = {
    code: 401,
    message: 'Unauthorized',
    status: 401,
    statusText: 'Unauthorized',
  };
  const userData: UserDataInterface = {
    roles: [Role.ROLE_USER],
    localization: {
      language: Language.ENGLISH,
      locale: Locale.ENGLISH,
      timezone: 'UTC',
    },
  };
  const profile: UserProfileInterface = {
    id: '1',
    username: 'example',
    firstName: 'Example',
    lastName: 'User',
    email: 'example@example.com',
    language: Language.ENGLISH,
    locale: Locale.ENGLISH,
    timezone: 'UTC',
    userGroups: [],
    roles: [Role.ROLE_USER],
  };

  it('clears a previous error while logging in and stores successful user data', (): void => {
    const previous: AuthenticationState = {
      isLoading: false,
      isLoggedIn: false,
      userData: null,
      profile: null,
      error,
    };

    const loading = authenticationReducer(previous, authenticationActions.login({ credentials }));
    const success = authenticationReducer(loading, authenticationActions.loginSuccess({ userData }));

    expect(loading.isLoading).toBe(true);
    expect(loading.error).toBeNull();
    expect(success.isLoading).toBe(false);
    expect(success.isLoggedIn).toBe(true);
    expect(success.userData).toEqual(userData);
    expect(previous.error).toEqual(error);
  });

  it('ends a failed login and records the error', (): void => {
    const loading = authenticationReducer(undefined, authenticationActions.login({ credentials }));
    const failed = authenticationReducer(loading, authenticationActions.loginFailure({ error }));

    expect(failed.isLoading).toBe(false);
    expect(failed.isLoggedIn).toBe(false);
    expect(failed.error).toEqual(error);
  });

  it('stores the fetched profile and clears all user state on logout', (): void => {
    const loggedIn = authenticationReducer(undefined, authenticationActions.loginSuccess({ userData }));
    const loading = authenticationReducer(loggedIn, authenticationActions.profile());
    const loaded = authenticationReducer(loading, authenticationActions.profileSuccess({ profile }));
    const failed = authenticationReducer(loaded, authenticationActions.profileFailure({ error }));
    const loggedOut = authenticationReducer(failed, authenticationActions.logout({ message: null }));

    expect(loading.isLoading).toBe(true);
    expect(loaded.isLoading).toBe(false);
    expect(loaded.profile).toEqual(profile);
    expect(failed.error).toEqual(error);
    expect(loggedOut).toEqual({
      isLoading: false,
      isLoggedIn: false,
      userData: null,
      profile: null,
      error: null,
    });
  });

  it('keeps the profile and logged in state while the profile is refreshed, also when that fails', (): void => {
    const loggedIn = authenticationReducer(undefined, authenticationActions.loginSuccess({ userData }));
    const loaded = authenticationReducer(loggedIn, authenticationActions.profileSuccess({ profile }));
    const refreshing = authenticationReducer(loaded, authenticationActions.profile());
    const failed = authenticationReducer(refreshing, authenticationActions.profileFailure({ error }));

    expect(refreshing.isLoading).toBe(true);
    expect(refreshing.profile).toEqual(profile);
    expect(failed.isLoading).toBe(false);
    expect(failed.isLoggedIn).toBe(true);
    expect(failed.profile).toEqual(profile);
    expect(failed.error).toEqual(error);
  });
});
