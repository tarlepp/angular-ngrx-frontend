import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@jsverse/transloco';
import { provideMockStore } from '@ngrx/store/testing';

import { FooterComponent } from 'src/app/shared/components';
import { versionSelectors } from 'src/app/store';
import en from 'src/assets/i18n/en.json';
import fi from 'src/assets/i18n/fi.json';

describe('FooterComponent', (): void => {
  const repository = 'https://github.com/tarlepp/angular-ngrx-frontend';

  const getLinks = (language: string): Array<[string|undefined, string|null]> => {
    TestBed.configureTestingModule({
      imports: [
        FooterComponent,
        TranslocoTestingModule.forRoot({
          langs: { en, fi },
          translocoConfig: { availableLangs: ['en', 'fi'], defaultLang: language },
          preloadLangs: true,
        }),
      ],
      providers: [
        provideMockStore({
          selectors: [
            { selector: versionSelectors.selectFrontendVersion, value: '1.0.0' },
            { selector: versionSelectors.selectBackendVersion, value: '2.0.0' },
          ],
        }),
      ],
    });

    const fixture = TestBed.createComponent(FooterComponent);

    fixture.detectChanges();

    return Array.from((fixture.nativeElement as HTMLElement).querySelectorAll('a'))
      .map((link: Element): [string|undefined, string|null] => [link.textContent?.trim(), link.getAttribute('href')]);
  };

  it('shows links to the repository in English', (): void => {
    expect(getLinks('en')).toEqual([['Issues', `${repository}/issues`], ['GitHub', repository]]);
  });

  it('shows links to the repository in Finnish', (): void => {
    expect(getLinks('fi')).toEqual([['Tiketit', `${repository}/issues`], ['GitHub', repository]]);
  });
});
