import { HttpClient, HttpContext, provideHttpClient, withInterceptorsFromDi } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { MockStore, provideMockStore } from '@ngrx/store/testing';

import { Language } from 'src/app/shared/enums';
import { httpInterceptors } from 'src/app/shared/interceptors';
import { cacheable } from 'src/app/shared/interceptors/http-cache.interceptor';
import { ApplicationConfigurationInterface } from 'src/app/shared/interfaces';
import { ConfigurationService } from 'src/app/shared/services';
import { HttpCacheService } from 'src/app/shared/services/http-cache.service';
import { layoutSelectors, versionSelectors } from 'src/app/store';

describe('HttpCacheInterceptor', (): void => {
  const apiUrl = 'https://api.example.com';
  const url = `${apiUrl}/v1/items`;

  let originalConfiguration: ApplicationConfigurationInterface;
  let http: HttpClient;
  let httpTesting: HttpTestingController;
  let store: MockStore;

  // Makes a cacheable request and returns function to get the response body that caller receives
  const request = (params: Record<string, string> = {}): (() => unknown) => {
    let received: unknown;

    http
      .get(url, { params, context: new HttpContext().set(cacheable, true) })
      .subscribe((body: unknown): void => {
        received = body;
      });

    return (): unknown => received;
  };

  const changeLanguage = (language: Language): void => {
    store.overrideSelector(layoutSelectors.selectLanguage, language);
    store.refreshState();
  };

  beforeEach((): void => {
    originalConfiguration = ConfigurationService.configuration;
    ConfigurationService.configuration = { apiUrl, tokenUrl: `${apiUrl}/v1/auth/get_token` };

    // Use all interceptors of the application, because their order matters for the cache
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptorsFromDi()),
        provideHttpClientTesting(),
        httpInterceptors,
        provideMockStore({
          selectors: [
            { selector: layoutSelectors.selectLanguage, value: Language.ENGLISH },
            { selector: versionSelectors.selectBackendVersion, value: '0.0.0' },
          ],
        }),
      ],
    });

    http = TestBed.inject(HttpClient);
    httpTesting = TestBed.inject(HttpTestingController);
    store = TestBed.inject(MockStore);
  });

  afterEach((): void => {
    vi.restoreAllMocks();
    httpTesting.verify();
    ConfigurationService.configuration = originalConfiguration;
  });

  describe('when request is cacheable', (): void => {
    it('returns the cached response for the same request', (): void => {
      request({ page: '1' });
      httpTesting.expectOne(`${url}?page=1`).flush('first page');

      expect(request({ page: '1' })()).toBe('first page');
    });

    it('makes a new request when query parameters are different', (): void => {
      request({ page: '1' });
      httpTesting.expectOne(`${url}?page=1`).flush('first page');

      const secondPage = request({ page: '2' });

      httpTesting.expectOne(`${url}?page=2`).flush('second page');

      expect(secondPage()).toBe('second page');
      expect(request({ page: '1' })()).toBe('first page');
    });

    it('makes a new request when user has changed the language', (): void => {
      request();

      const english = httpTesting.expectOne(url);

      expect(english.request.headers.get('Accept-Language')).toBe(Language.ENGLISH);

      english.flush('in English');
      changeLanguage(Language.FINNISH);

      const received = request();
      const finnish = httpTesting.expectOne(url);

      expect(finnish.request.headers.get('Accept-Language')).toBe(Language.FINNISH);

      finnish.flush('in Finnish');

      expect(received()).toBe('in Finnish');

      changeLanguage(Language.ENGLISH);

      expect(request()()).toBe('in English');
    });

    it('makes a new request when the cached response is too old', (): void => {
      const now = Date.now();
      const clock = vi.spyOn(Date, 'now').mockReturnValue(now);

      request();
      httpTesting.expectOne(url).flush('old');
      clock.mockReturnValue(now + 600 * 1000 + 1);

      const received = request();

      httpTesting.expectOne(url).flush('new');

      expect(received()).toBe('new');
    });
  });

  describe('when cache is invalidated', (): void => {
    it('makes a new request', (): void => {
      request();
      httpTesting.expectOne(url).flush('old');
      TestBed.inject(HttpCacheService).invalidate();

      const received = request();

      httpTesting.expectOne(url).flush('new');

      expect(received()).toBe('new');
    });

    it('does not store the response of a request that was already running', (): void => {
      const running = request();

      TestBed.inject(HttpCacheService).invalidate();
      httpTesting.expectOne(url).flush('old');

      expect(running()).toBe('old');

      const received = request();

      httpTesting.expectOne(url).flush('new');

      expect(received()).toBe('new');
    });
  });

  describe('when request is not cacheable', (): void => {
    it('always makes a new request', (): void => {
      http.get(url).subscribe();
      httpTesting.expectOne(url).flush('first');

      http.get(url).subscribe();
      httpTesting.expectOne(url).flush('second');
    });
  });
});
