import {
  HttpContextToken,
  HttpEvent,
  HttpHandler,
  HttpInterceptor,
  HttpRequest,
  HttpResponse,
} from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, of, tap } from 'rxjs';

import { HttpCacheService } from 'src/app/shared/services/http-cache.service';

/**
 * If you want to enable cache for specified GET request, you need to add
 * following context to your request:
 *
 *  this.http.get(url, { context: new HttpContext().set(cacheable, true) });
 */
export const cacheable = new HttpContextToken(() => false);

@Injectable()
export class HttpCacheInterceptor implements HttpInterceptor {
  private readonly httpCacheService: HttpCacheService = inject(HttpCacheService);

  public intercept(req: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    // Only cache requests that are configured to be cached
    if (!req.context.get(cacheable)) {
      return next.handle(req);
    }

    // Invalidate cache if the request method is not GET and process to next interceptor
    if (req.method !== 'GET') {
      this.httpCacheService.invalidate();

      return next.handle(req);
    }

    // Query parameters and language are part of the key, because those can change the response
    const key = `${req.headers.get('Accept-Language') ?? ''} ${req.urlWithParams}`;
    const cachedResponse = this.httpCacheService.get(key);

    // Cached response found, so return it directly and skip rest of the interceptors
    if (cachedResponse) {
      return of(cachedResponse);
    }

    const { generation } = this.httpCacheService;

    // Otherwise, continue to the next interceptor and store response to cache - unless the cache has been invalidated
    // while the request was running, eg. because user has logged out
    return next.handle(req)
      .pipe(
        tap((event: HttpEvent<any>): void => {
          if (event instanceof HttpResponse && generation === this.httpCacheService.generation) {
            this.httpCacheService.store(key, event);
          }
        }),
      );
  }
}
