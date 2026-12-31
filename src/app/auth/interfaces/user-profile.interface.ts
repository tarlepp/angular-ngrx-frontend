import { Language, Locale } from 'src/app//shared/enums';
import { Role } from 'src/app/auth/enums';
import { UserGroupInterface } from 'src/app/auth/interfaces/user-group.interface';

/**
 * Interface to present user profile.
 *
 * User groups are fetched from a different endpoint than rest of the profile, so
 * those are `null` if that request has failed.
 */
export interface UserProfileInterface {
  id: string;
  username: string;
  firstName: string;
  lastName: string;
  email: string;
  language: Language;
  locale: Locale;
  timezone: string;
  userGroups: Array<UserGroupInterface>|null;
  roles: Array<Role>;
}
