import { TestBed } from '@angular/core/testing';
import { TranslocoService, TranslocoTestingModule } from '@jsverse/transloco';
import { Store } from '@ngrx/store';

import { SnackbarService } from 'src/app/shared/services';
import { errorActions } from 'src/app/store';
import en from 'src/assets/i18n/en.json';
import fi from 'src/assets/i18n/fi.json';

describe('SnackbarService', (): void => {
  let service: SnackbarService;
  let store: { dispatch: ReturnType<typeof vi.fn> };

  const getText = (selector: string): string | undefined =>
    document.querySelector(`mat-snack-bar-container ${selector}`)?.textContent?.trim();

  beforeEach((): void => {
    store = { dispatch: vi.fn() };

    TestBed.configureTestingModule({
      imports: [
        TranslocoTestingModule.forRoot({
          langs: {
            en: { ...en, greeting: 'Hello {{ name }}!' },
            fi,
          },
          translocoConfig: { availableLangs: ['en', 'fi'], defaultLang: 'en' },
          preloadLangs: true,
        }),
      ],
      providers: [{ provide: Store, useValue: store }],
    });

    service = TestBed.inject(SnackbarService);
  });

  describe('message', (): void => {
    it('shows the translated message with a close button', async (): Promise<void> => {
      await service.message('messages.authentication.login');
      TestBed.tick();

      expect(getText('[matSnackBarLabel]')).toBe('You signed in.');
      expect(getText('button')).toBe('Close');
    });

    it('uses the active language', async (): Promise<void> => {
      TestBed.inject(TranslocoService).setActiveLang('fi');

      await service.message('messages.authentication.login');
      TestBed.tick();

      expect(getText('[matSnackBarLabel]')).toBe('Kirjauduit sisään.');
      expect(getText('button')).toBe('Sulje');
    });

    it('adds the parameters to the message', async (): Promise<void> => {
      await service.message('greeting', 6000, { name: 'John' });
      TestBed.tick();

      expect(getText('[matSnackBarLabel]')).toBe('Hello John!');
    });

    it('shows the message as it is when it has no translation', async (): Promise<void> => {
      await service.message('Unauthorized');
      TestBed.tick();

      expect(getText('[matSnackBarLabel]')).toBe('Unauthorized');
      expect(getText('button')).toBe('Close');
    });
  });

  describe('error', (): void => {
    it('shows the backend message and clears the error when it is dismissed', async (): Promise<void> => {
      // Plain text message isn't JSON, service logs that parse error
      vi.spyOn(console, 'error').mockImplementation((): void => undefined);

      const snackBarRef = await service.error({
        code: 0,
        message: 'Invalid credentials.',
        status: 401,
        statusText: 'Unauthorized',
      });

      TestBed.tick();

      expect(getText('[matSnackBarLabel]')).toBe('Invalid credentials.');
      expect(getText('button')).toBe('Close');

      const dismissed = new Promise<void>((resolve: () => void): void => {
        snackBarRef.afterDismissed().subscribe((): void => resolve());
      });

      snackBarRef.dismiss();
      await dismissed;

      expect(store.dispatch).toHaveBeenCalledExactlyOnceWith(errorActions.clearSnackbar());
    });
  });
});
