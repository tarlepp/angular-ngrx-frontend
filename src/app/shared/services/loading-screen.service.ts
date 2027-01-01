import {
  Event,
  NavigationCancel,
  NavigationCancellationCode,
  NavigationEnd,
  NavigationError,
  Router,
} from '@angular/router';
import { filter, take } from 'rxjs/operators';

/**
 * Service to control the loading screen that is defined in `index.html` file.
 * Application loads behind that screen, so it does not delay the startup.
 */
export class LoadingScreenService {
  /**
   * Time that is needed to show the whole animation before the ending; all the
   * tiles land in 1.2 seconds and after that there is a short pause. Loading
   * time is included in this.
   */
  public static readonly animationTime: number = 1700;

  // This needs to match with the `.app-loading-hidden` styles in `index.html` file
  public static readonly endingTime: number = 1200;

  /**
   * Method to hide loading screen when the first page is ready. This method is
   * called only from `main.ts` file, right after application is started.
   */
  public static hideWhenReady(router: Router): void {
    if (router.navigated) {
      LoadingScreenService.hide();

      return;
    }

    router.events
      .pipe(
        filter((event: Event): boolean => LoadingScreenService.isNavigationReady(event)),
        take(1),
      )
      .subscribe((): void => LoadingScreenService.hide());
  }

  /**
   * Redirects cancel the current navigation and start a new one, so within
   * those we need to wait for the next navigation.
   */
  private static isNavigationReady(event: Event): boolean {
    return event instanceof NavigationEnd
      || event instanceof NavigationError
      || (event instanceof NavigationCancel && event.code !== NavigationCancellationCode.Redirect);
  }

  private static hide(): void {
    const element = document.querySelector('.app-loading');

    if (element === null) {
      return;
    }

    setTimeout((): void => {
      element.classList.add('app-loading-hidden');

      setTimeout((): void => element.remove(), LoadingScreenService.endingTime);
    }, LoadingScreenService.getRemainingTime(element));
  }

  private static getRemainingTime(element: Element): number {
    const [animation] = element.getAnimations({ subtree: true });
    const elapsed = Number(animation?.currentTime ?? 0);

    return Math.max(0, LoadingScreenService.animationTime - elapsed);
  }
}
