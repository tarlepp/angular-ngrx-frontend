import { HttpResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { LocalStorageService } from 'ngx-webstorage';

import { Role } from 'src/app/auth/enums';
import { UserGroupInterface, UserProfileInterface } from 'src/app/auth/interfaces';
import { AuthenticationService } from 'src/app/auth/services';
import { Language, Locale } from 'src/app/shared/enums';
import { ApplicationConfigurationInterface } from 'src/app/shared/interfaces';
import { ConfigurationService, HttpCacheService } from 'src/app/shared/services';

describe('AuthenticationService', (): void => {
  const apiUrl = 'https://api.example.com';

  let originalConfiguration: ApplicationConfigurationInterface;
  let httpTesting: HttpTestingController;
  let localStorage: { clear: ReturnType<typeof vi.fn> };
  let service: AuthenticationService;

  beforeEach((): void => {
    originalConfiguration = ConfigurationService.configuration;
    ConfigurationService.configuration = { apiUrl, tokenUrl: `${apiUrl}/v1/auth/get_token` };

    localStorage = { clear: vi.fn() };

    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        { provide: LocalStorageService, useValue: localStorage },
      ],
    });

    httpTesting = TestBed.inject(HttpTestingController);
    service = TestBed.inject(AuthenticationService);
  });

  afterEach((): void => {
    httpTesting.verify();
    ConfigurationService.configuration = originalConfiguration;
  });

  describe('getProfile', (): void => {
    // Backend doesn't include user groups to profile, those have own endpoint
    const profile: Omit<UserProfileInterface, 'userGroups'> = {
      id: '1',
      username: 'arnold',
      firstName: 'Arnold',
      lastName: 'Administrator',
      email: 'arnold@example.com',
      language: Language.ENGLISH,
      locale: Locale.ENGLISH,
      timezone: 'Europe/Helsinki',
      roles: [Role.ROLE_ROOT],
    };
    const userGroups: Array<UserGroupInterface> = [
      { id: '1', name: 'Root users', role: { id: Role.ROLE_ROOT } },
    ];

    it('combines profile and user groups', (): void => {
      let received: UserProfileInterface|undefined;

      service.getProfile().subscribe((value: UserProfileInterface): void => {
        received = value;
      });

      httpTesting.expectOne(`${apiUrl}/v1/profile`).flush(profile);
      httpTesting.expectOne(`${apiUrl}/v1/profile/groups`).flush(userGroups);

      expect(received).toEqual({ ...profile, userGroups });
    });

    it('returns profile without user groups when only those cannot be fetched', (): void => {
      let received: UserProfileInterface|undefined;

      service.getProfile().subscribe((value: UserProfileInterface): void => {
        received = value;
      });

      httpTesting.expectOne(`${apiUrl}/v1/profile`).flush(profile);
      httpTesting.expectOne(`${apiUrl}/v1/profile/groups`).flush(null, { status: 500, statusText: 'Server error' });

      expect(received).toEqual({ ...profile, userGroups: null });
    });

    it('fails when profile cannot be fetched', (): void => {
      const error = vi.fn();

      service.getProfile().subscribe({ error });

      httpTesting.expectOne(`${apiUrl}/v1/profile/groups`).flush(userGroups);
      httpTesting.expectOne(`${apiUrl}/v1/profile`).flush(null, { status: 500, statusText: 'Server error' });

      expect(error).toHaveBeenCalledExactlyOnceWith(expect.objectContaining({ status: 500 }));
    });
  });

  describe('logout', (): void => {
    it('clears the token and cached responses of the user', (): void => {
      const httpCacheService = TestBed.inject(HttpCacheService);

      httpCacheService.store('/v1/items', new HttpResponse({ body: 'items of the user' }));
      service.logout();

      expect(localStorage.clear).toHaveBeenCalledExactlyOnceWith('token');
      expect(httpCacheService.get('/v1/items')).toBeUndefined();
    });
  });
});
