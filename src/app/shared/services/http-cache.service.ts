import { HttpResponse } from '@angular/common/http';
import { Injectable } from '@angular/core';

import { HttpCacheType } from 'src/app/shared/types';

@Injectable({
  providedIn: 'root',
})
export class HttpCacheService {
  private requests: HttpCacheType;
  private currentGeneration: number = 0;

  public constructor() {
    this.requests = {};
  }

  /**
   * Number that changes every time when whole cache is invalidated, so that it's
   * possible to detect if that has happened while a request was running.
   */
  public get generation(): number {
    return this.currentGeneration;
  }

  public get(key: string): HttpResponse<any>|undefined {
    if (this.requests[key] && this.requests[key].timestamp + 600 * 1000 < Date.now()) {
      this.invalidateKey(key);
    }

    return this.requests[key]?.response;
  }

  public store(key: string, response: HttpResponse<any>): void {
    this.requests[key] = {
      response,
      timestamp: Date.now(),
    };
  }

  public invalidate(): void {
    this.requests = {};
    this.currentGeneration++;
  }

  public invalidateKey(key: string): void {
    delete this.requests[key];
  }
}
