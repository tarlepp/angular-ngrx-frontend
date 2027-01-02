import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@jsverse/transloco';
import { provideMockStore } from '@ngrx/store/testing';

import { LandingComponent } from 'src/app/landing/landing.component';
import { Device, Viewport } from 'src/app/shared/enums';
import { layoutSelectors } from 'src/app/store';
import en from 'src/assets/i18n/en.json';
import fi from 'src/assets/i18n/fi.json';

describe('LandingComponent', (): void => {
  const render = (language: string, device: Device, viewport: Viewport): Array<string|undefined> => {
    TestBed.configureTestingModule({
      imports: [
        LandingComponent,
        TranslocoTestingModule.forRoot({
          langs: { en, fi },
          translocoConfig: { availableLangs: ['en', 'fi'], defaultLang: language },
          preloadLangs: true,
        }),
      ],
      providers: [
        provideMockStore({
          selectors: [
            { selector: layoutSelectors.selectDevice, value: device },
            { selector: layoutSelectors.selectViewport, value: viewport },
          ],
        }),
      ],
    });

    const fixture = TestBed.createComponent(LandingComponent);

    fixture.detectChanges();

    return Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('p'))
      .map((element: Element): string|undefined => element.textContent?.trim());
  };

  it('shows the text in English', (): void => {
    expect(render('en', Device.DESKTOP, Viewport.XL)).toEqual([
      'This is the landing page of your application.',
      'You are currently using this application in desktop mode, and the viewport is xl.',
    ]);
  });

  it('shows the text in Finnish', (): void => {
    expect(render('fi', Device.MOBILE, Viewport.XS)).toEqual([
      'Tämä on sovelluksesi etusivu.',
      'Käytät sovellusta nyt mobiilitilassa, ja näkymän koko on xs.',
    ]);
  });

  it.each(Object.values(Device))('has a translation for device %s', (device: Device): void => {
    expect(Object.keys(en.component.landing.device)).toContain(device);
    expect(Object.keys(fi.component.landing.device)).toContain(device);
  });
});
