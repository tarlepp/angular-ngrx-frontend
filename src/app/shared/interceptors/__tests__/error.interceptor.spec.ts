import {
  HTTP_INTERCEPTORS,
  HttpClient,
  HttpErrorResponse,
  provideHttpClient,
  withInterceptorsFromDi,
} from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { Router } from '@angular/router';
import { Store } from '@ngrx/store';

import { ErrorInterceptor } from 'src/app/shared/interceptors/error.interceptor';
import { ApplicationConfigurationInterface, ServerErrorInterface } from 'src/app/shared/interfaces';
import { ConfigurationService } from 'src/app/shared/services';
import { authenticationActions, errorActions } from 'src/app/store';

describe('ErrorInterceptor', (): void => {
  const apiUrl = 'https://api.example.com';
  const tokenUrl = `${apiUrl}/v1/auth/get_token`;
  const serverError: ServerErrorInterface = {
    code: 123,
    message: 'Error message from backend',
    status: 400,
    statusText: 'Bad Request',
  };

  let originalConfiguration: ApplicationConfigurationInterface;
  let http: HttpClient;
  let httpTesting: HttpTestingController;
  let router: { navigate: ReturnType<typeof vi.fn> };
  let store: { dispatch: ReturnType<typeof vi.fn> };

  // Makes a request that is expected to fail and returns function to get the error that caller receives
  const request = (url: string): (() => HttpErrorResponse) => {
    let received: HttpErrorResponse;

    http.get(url).subscribe({
      next: (): void => expect.unreachable('Expected request to fail'),
      error: (error: HttpErrorResponse): void => {
        received = error;
      },
    });

    return (): HttpErrorResponse => received;
  };

  beforeEach((): void => {
    originalConfiguration = ConfigurationService.configuration;
    ConfigurationService.configuration = { apiUrl, tokenUrl };

    router = { navigate: vi.fn().mockResolvedValue(true) };
    store = { dispatch: vi.fn() };

    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptorsFromDi()),
        provideHttpClientTesting(),
        { provide: HTTP_INTERCEPTORS, useClass: ErrorInterceptor, multi: true },
        { provide: Router, useValue: router },
        { provide: Store, useValue: store },
      ],
    });

    http = TestBed.inject(HttpClient);
    httpTesting = TestBed.inject(HttpTestingController);
  });

  afterEach((): void => {
    httpTesting.verify();
    ConfigurationService.configuration = originalConfiguration;
  });

  it('shows and passes on the original error when a relative URL fails', (): void => {
    const url = '/assets/i18n/en.json';
    const received = request(url);

    httpTesting.expectOne(url).flush('Not found', { status: 404, statusText: 'Not Found' });

    expect(received()).toBeInstanceOf(HttpErrorResponse);
    expect(received().status).toBe(404);
    expect(store.dispatch).toHaveBeenCalledExactlyOnceWith(errorActions.showSnackbar({
      error: { code: 0, message: received().message, status: 404, statusText: 'Not Found' },
    }));
  });

  it('does not handle a relative URL as a backend request', (): void => {
    const url = '/assets/i18n/en.json';

    request(url);
    httpTesting.expectOne(url).flush(null, { status: 401, statusText: 'Unauthorized' });

    expect(store.dispatch).toHaveBeenCalledTimes(1);
    expect(store.dispatch).toHaveBeenCalledWith(expect.objectContaining({ type: errorActions.showSnackbar.type }));
  });

  it('shows and passes on the original error when response body is empty', (): void => {
    const url = `${apiUrl}/v1/profile`;
    const received = request(url);

    httpTesting.expectOne(url).flush(null, { status: 500, statusText: 'Server Error' });

    expect(received()).toBeInstanceOf(HttpErrorResponse);
    expect(received().status).toBe(500);
    expect(store.dispatch).toHaveBeenCalledExactlyOnceWith(errorActions.showSnackbar({
      error: { code: 0, message: received().message, status: 500, statusText: 'Server Error' },
    }));
  });

  it('shows the error from the backend when response contains it', (): void => {
    const url = `${apiUrl}/v1/profile`;

    request(url);
    httpTesting.expectOne(url).flush(serverError, { status: 400, statusText: 'Bad Request' });

    expect(store.dispatch).toHaveBeenCalledExactlyOnceWith(errorActions.showSnackbar({ error: serverError }));
  });

  it('logs out the user when the backend responds with 401', (): void => {
    const url = `${apiUrl}/v1/profile`;

    request(url);
    httpTesting.expectOne(url).flush(null, { status: 401, statusText: 'Unauthorized' });

    expect(store.dispatch).toHaveBeenCalledExactlyOnceWith(authenticationActions.logout({ message: 'Unauthorized' }));
  });

  it('shows an error instead of logging out when login fails with 401', (): void => {
    request(tokenUrl);
    httpTesting.expectOne(tokenUrl).flush(serverError, { status: 401, statusText: 'Unauthorized' });

    expect(store.dispatch).toHaveBeenCalledExactlyOnceWith(errorActions.showSnackbar({ error: serverError }));
  });

  it('redirects to the error page when the backend cannot be reached', (): void => {
    const url = `${apiUrl}/v1/profile`;
    const received = request(url);

    httpTesting.expectOne(url).error(new ProgressEvent('error'));

    expect(router.navigate).toHaveBeenCalledExactlyOnceWith(['/oops']);
    expect(store.dispatch).not.toHaveBeenCalled();
    expect(received().error).toEqual(expect.objectContaining({ code: 0, status: 0 }));
  });
});
