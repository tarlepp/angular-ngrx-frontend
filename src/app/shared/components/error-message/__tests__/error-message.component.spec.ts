import { ComponentFixture, TestBed } from '@angular/core/testing';
import { MAT_SNACK_BAR_DATA, MatSnackBarRef } from '@angular/material/snack-bar';
import { TranslocoTestingModule } from '@jsverse/transloco';

import { ErrorMessageComponent } from 'src/app/shared/components';
import { ErrorMessageServerInterface } from 'src/app/shared/interfaces';
import en from 'src/assets/i18n/en.json';

describe('ErrorMessageComponent', (): void => {
  const messageKey = 'server-error.not-blank.app.entity.user.username';
  const propertyKey = 'server-error.property.app.entity.user.username';

  const translatedError: ErrorMessageServerInterface = {
    code: 'not-blank',
    message: 'This value should not be blank.',
    target: 'App.Entity.User',
    propertyPath: 'username',
  };

  const untranslatedError: ErrorMessageServerInterface = {
    code: 'invalid-email',
    message: 'This value is not a valid email address.',
    target: 'App.Entity.User',
    propertyPath: 'email',
  };

  const snackBarRef = { dismiss: vi.fn() };

  const createComponent = (errors: Array<ErrorMessageServerInterface>): ComponentFixture<ErrorMessageComponent> => {
    TestBed.configureTestingModule({
      imports: [
        ErrorMessageComponent,
        TranslocoTestingModule.forRoot({
          langs: {
            en: {
              ...en,
              [messageKey]: 'Enter your username',
              [propertyKey]: 'Username',
            },
          },
          translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
          preloadLangs: true,
        }),
      ],
      providers: [
        { provide: MAT_SNACK_BAR_DATA, useValue: errors },
        { provide: MatSnackBarRef, useValue: snackBarRef },
      ],
    });

    const fixture = TestBed.createComponent(ErrorMessageComponent);

    fixture.detectChanges();

    return fixture;
  };

  beforeEach((): void => {
    snackBarRef.dismiss.mockClear();

    // Component warns about missing translations
    vi.spyOn(console, 'warn').mockImplementation((): void => undefined);
  });

  it('shows own translations instead of the backend texts', (): void => {
    const { errors } = createComponent([translatedError]).componentInstance;

    expect(errors).toEqual([
      { message: 'Enter your username', property: 'Username', debug: 'App\\Entity\\User::$username' },
    ]);
  });

  it('shows the backend texts when there are no translations', (): void => {
    const { errors } = createComponent([untranslatedError]).componentInstance;

    expect(errors).toEqual([
      { message: untranslatedError.message, property: 'email', debug: 'App\\Entity\\User::$email' },
    ]);
  });

  it('matches each translation to the right error', (): void => {
    const { errors } = createComponent([untranslatedError, translatedError]).componentInstance;

    expect(errors.map(({ property, message }): string => `${property}: ${message}`)).toEqual([
      'email: This value is not a valid email address.',
      'Username: Enter your username',
    ]);
  });

  it('closes the snackbar with the close button', (): void => {
    const button = (createComponent([translatedError]).nativeElement as HTMLElement).querySelector('button');

    expect(button?.textContent?.trim()).toBe('Close');

    button?.click();

    expect(snackBarRef.dismiss).toHaveBeenCalledOnce();
  });
});
