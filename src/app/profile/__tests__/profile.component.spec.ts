import { ComponentFixture, TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@jsverse/transloco';
import { MockStore, provideMockStore } from '@ngrx/store/testing';

import { Role } from 'src/app/auth/enums';
import { UserProfileInterface } from 'src/app/auth/interfaces';
import { ProfileComponent } from 'src/app/profile/profile.component';
import { Language, Locale } from 'src/app/shared/enums';
import { authenticationActions, authenticationSelectors } from 'src/app/store';

import en from 'src/assets/i18n/en.json';

describe('ProfileComponent', (): void => {
  const profile: UserProfileInterface = {
    id: '1',
    username: 'arnold',
    firstName: 'Arnold',
    lastName: 'Administrator',
    email: 'arnold@example.com',
    language: Language.ENGLISH,
    locale: Locale.FINNISH,
    timezone: 'Europe/Helsinki',
    userGroups: [
      { id: '1', name: 'Admins', role: { id: Role.ROLE_ADMIN } },
      { id: '2', name: 'Normal users', role: { id: Role.ROLE_USER } },
    ],
    roles: [Role.ROLE_ADMIN, Role.ROLE_USER],
  };

  let dispatch: ReturnType<typeof vi.spyOn>;

  const render = (value: UserProfileInterface|null, loading: boolean = false): HTMLElement => {
    TestBed.configureTestingModule({
      imports: [
        ProfileComponent,
        TranslocoTestingModule.forRoot({
          langs: { en },
          translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
          preloadLangs: true,
        }),
      ],
      providers: [
        provideMockStore({
          selectors: [
            { selector: authenticationSelectors.selectProfile, value },
            { selector: authenticationSelectors.selectIsLoading, value: loading },
          ],
        }),
      ],
    });

    dispatch = vi.spyOn(TestBed.inject(MockStore), 'dispatch');

    const fixture: ComponentFixture<ProfileComponent> = TestBed.createComponent(ProfileComponent);

    fixture.detectChanges();

    return fixture.nativeElement as HTMLElement;
  };

  // Returns rows of the definition list in `label: value, value` format
  const rows = (element: HTMLElement): Array<string> =>
    Array.from(element.querySelectorAll('dt, dd')).reduce((output: Array<string>, item: Element): Array<string> => {
      const text = item.textContent?.trim() ?? '';

      if (item.tagName === 'DT') {
        return [...output, `${text}:`];
      }

      const current = output[output.length - 1];

      return [...output.slice(0, -1), `${current}${current.endsWith(':') ? '' : ','} ${text}`];
    }, []);

  describe('when page is opened', (): void => {
    it('fetches the latest profile', (): void => {
      render(profile);

      expect(dispatch).toHaveBeenCalledExactlyOnceWith(authenticationActions.profile());
    });

    it('does not fetch profile again when that is already loading', (): void => {
      render(null, true);

      expect(dispatch).not.toHaveBeenCalled();
    });
  });

  describe('when profile is loaded', (): void => {
    it('shows information of the user', (): void => {
      expect(rows(render(profile))).toEqual([
        'Name: Arnold Administrator',
        'Username: arnold',
        'Email: arnold@example.com',
        'Language: English',
        'Locale: Suomi',
        'Time zone: Europe/Helsinki',
        'User groups: Admins, Normal users',
        'Roles: ROLE_ADMIN, ROLE_USER',
      ]);
    });

    it('shows a dash when user has no groups or roles', (): void => {
      const output = rows(render({ ...profile, userGroups: [], roles: [] }));

      expect(output).toContain('User groups: -');
      expect(output).toContain('Roles: -');
    });

    it('tells that user groups are not available when those could not be fetched', (): void => {
      expect(rows(render({ ...profile, userGroups: null }))).toContain('User groups: Not available right now.');
    });
  });

  describe('when there is no profile', (): void => {
    it('does not show a message while profile is loading', (): void => {
      expect(render(null, true).querySelector('dl, p')).toBeNull();
    });

    it('tells that profile is not available after loading has ended', (): void => {
      expect(render(null).querySelector('p')?.textContent).toBe(en.component.profile['not-available']);
    });
  });
});
