import {
  Event,
  NavigationCancel,
  NavigationCancellationCode,
  NavigationEnd,
  NavigationError,
  NavigationStart,
  Router,
} from '@angular/router';
import { Subject } from 'rxjs';

import { LoadingScreenService } from 'src/app/shared/services';

describe('LoadingScreenService', (): void => {
  const { animationTime, endingTime } = LoadingScreenService;

  let events: Subject<Event>;
  let screen: HTMLElement;
  let animations: Array<Partial<Animation>>;

  const hideWhenReady = (navigated: boolean): void =>
    LoadingScreenService.hideWhenReady({ navigated, events } as unknown as Router);

  const isHidden = (): boolean => screen.classList.contains('app-loading-hidden');

  beforeEach((): void => {
    vi.useFakeTimers();

    events = new Subject<Event>();
    animations = [{ currentTime: animationTime }];
    screen = document.createElement('div');
    screen.className = 'app-loading';
    screen.getAnimations = (): Array<Animation> => animations as Array<Animation>;
    document.body.append(screen);
  });

  afterEach((): void => {
    vi.useRealTimers();
    screen.remove();
  });

  describe('first navigation', (): void => {
    it('keeps the screen until the first page is ready', (): void => {
      hideWhenReady(false);
      events.next(new NavigationStart(1, '/'));
      vi.advanceTimersByTime(10000);

      expect(isHidden()).toBe(false);

      events.next(new NavigationEnd(1, '/', '/'));
      vi.advanceTimersByTime(0);

      expect(isHidden()).toBe(true);
    });

    it('hides the screen when the first page is already ready', (): void => {
      hideWhenReady(true);
      vi.advanceTimersByTime(0);

      expect(isHidden()).toBe(true);
    });

    it('hides the screen when the navigation fails', (): void => {
      hideWhenReady(false);
      events.next(new NavigationError(1, '/', new Error('Failed')));
      vi.advanceTimersByTime(0);

      expect(isHidden()).toBe(true);
    });

    it('keeps the screen during a redirect', (): void => {
      hideWhenReady(false);
      events.next(new NavigationCancel(1, '/profile', '', NavigationCancellationCode.Redirect));
      vi.advanceTimersByTime(0);

      expect(isHidden()).toBe(false);
    });

    it('hides the screen when a guard rejects the navigation', (): void => {
      hideWhenReady(false);
      events.next(new NavigationCancel(1, '/', '', NavigationCancellationCode.GuardRejected));
      vi.advanceTimersByTime(0);

      expect(isHidden()).toBe(true);
    });
  });

  describe('timing', (): void => {
    it('removes the screen after the ending animation', (): void => {
      hideWhenReady(true);
      vi.advanceTimersByTime(endingTime - 1);

      expect(screen.isConnected).toBe(true);

      vi.advanceTimersByTime(1);

      expect(screen.isConnected).toBe(false);
    });

    it('waits only for the rest of the animation', (): void => {
      animations = [{ currentTime: 500 }];
      hideWhenReady(true);
      vi.advanceTimersByTime(animationTime - 501);

      expect(isHidden()).toBe(false);

      vi.advanceTimersByTime(1);

      expect(isHidden()).toBe(true);
    });

    it('does not wait when the animation has already been shown', (): void => {
      animations = [{ currentTime: 5000 }];
      hideWhenReady(true);
      vi.advanceTimersByTime(0);

      expect(isHidden()).toBe(true);
    });
  });
});
