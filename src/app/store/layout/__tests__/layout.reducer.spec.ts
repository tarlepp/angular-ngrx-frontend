import { Language, Locale } from 'src/app/shared/enums';
import { LocalizationInterface } from 'src/app/shared/interfaces';
import { authenticationActions, layoutActions, LayoutState } from 'src/app/store';
import { layoutReducer } from 'src/app/store/layout/layout.reducer';

describe('layoutReducer', (): void => {
  const localization: LocalizationInterface = {
    language: Language.FINNISH,
    locale: Locale.FINNISH,
    timezone: 'Europe/Helsinki',
  };

  let used: LayoutState;

  beforeEach((): void => {
    used = layoutReducer(undefined, layoutActions.updateUserLocalization({ localization }));
  });

  it('should remember that localization of the user is in use', (): void => {
    expect(used.isUserLocalizationUsed).toBe(true);
  });

  it('should not mark it as used when application restores its own localization', (): void => {
    const state = layoutReducer(undefined, layoutActions.updateLocalization({ localization }));

    expect(state.isUserLocalizationUsed).toBe(false);
  });

  it('should use localization of the user again on the next login', (): void => {
    const credentials = { username: 'arnold', password: 'password' };

    expect(layoutReducer(used, authenticationActions.login({ credentials })).isUserLocalizationUsed).toBe(false);
    expect(layoutReducer(used, authenticationActions.logout({ message: null })).isUserLocalizationUsed).toBe(false);
  });
});
