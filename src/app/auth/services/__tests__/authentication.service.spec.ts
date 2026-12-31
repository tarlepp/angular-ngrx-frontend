import { HttpResponse, provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { LocalStorageService } from 'ngx-webstorage';

import { AuthenticationService } from 'src/app/auth/services/authentication.service';
import { HttpCacheService } from 'src/app/shared/services/http-cache.service';

describe('AuthenticationService', (): void => {
  describe('logout', (): void => {
    it('clears the token and cached responses of the user', (): void => {
      const localStorage = { clear: vi.fn() };

      TestBed.configureTestingModule({
        providers: [
          provideHttpClient(),
          provideHttpClientTesting(),
          { provide: LocalStorageService, useValue: localStorage },
        ],
      });

      const httpCacheService = TestBed.inject(HttpCacheService);

      httpCacheService.store('/v1/items', new HttpResponse({ body: 'items of the user' }));
      TestBed.inject(AuthenticationService).logout();

      expect(localStorage.clear).toHaveBeenCalledExactlyOnceWith('token');
      expect(httpCacheService.get('/v1/items')).toBeUndefined();
    });
  });
});
