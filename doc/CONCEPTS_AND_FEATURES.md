# What is this?

This document contains information about main concepts and features how this
application is built and how you can use it.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Main external components/libraries](#main-external-componentslibraries)
    * [@angular/material](#angularmaterial)
    * [@angular/flex-layout](#angularflex-layout)
    * [@auth0/angular-jwt](#auth0angular-jwt)
    * [@jsverse/transloco](#jsversetransloco)
    * [@ngrx/store](#ngrxstore)
    * [ngx-webstorage](#ngx-webstorage)
  * [Application stores](#application-stores)
    * [Authentication](#authentication)
    * [Error](#error)
    * [Layout](#layout)
  * [Loading screen](#loading-screen)
  * [Production headers](#production-headers)
  * [Interceptors](#interceptors)
    * [Error interceptor](#error-interceptor)
  * [Links](#links)

## Main external components/libraries [ᐞ](#table-of-contents)

<a id="main-external-componentslibraries"></a>

This project uses specified components and libraries that have been tested with
multiple similar Angular applications and these have proven to be rock solid
starting point for Angular application.

Note that if you want to use some another component/library and/or replace any
of these to another one - no worries it's _your_ application, this template
project just makes some assumptions.

### @angular/material [ᐞ](#table-of-contents)

<a id="angularmaterial"></a>

UI component infrastructure and Material Design components for mobile and
desktop Angular web applications.

Note that this just _my_ personal preference, you might like more eg.
[Bootstrap](https://getbootstrap.com/)
or some another UI library.

* [Website](https://material.angular.io/)

### @angular/flex-layout [ᐞ](#table-of-contents)

<a id="angularflex-layout"></a>

Provides HTML UI layout for Angular applications; using Flexbox and a
Responsive API.

* [Website](https://github.com/angular/flex-layout)

### @auth0/angular-jwt [ᐞ](#table-of-contents)

<a id="auth0angular-jwt"></a>

Helper library for handling JWTs in Angular 2+ apps.

* [Website](https://github.com/auth0/angular2-jwt)

### @jsverse/transloco [ᐞ](#table-of-contents)

<a id="jsversetransloco"></a>

The internationalization (i18n) library for Angular.

* [Website](https://github.com/jsverse/transloco)

### @ngrx/store [ᐞ](#table-of-contents)

<a id="ngrxstore"></a>

Store is RxJS powered state management for Angular applications, inspired by
Redux. Store is a controlled state container designed to help write performant,
consistent applications on top of Angular.

* [Website](https://ngrx.io/guide/store)

### ngx-webstorage [ᐞ](#table-of-contents)

<a id="ngx-webstorage"></a>

This library provides an easy-to-use service to manage the web storages (local
and session) from your Angular application. It provides also two decorators to
synchronize the component attributes and the web storages.

* [Website](https://github.com/PillowPillow/ng2-webstorage)

## Application stores [ᐞ](#table-of-contents)

<a id="application-stores"></a>

By default, this application gives you couple `NgRx stores` that you can easily
use within application to help you.

If you want to get deeper look of each of those stores you just need to go
through each of those code - no worries there isn't so much code really.

### Authentication [ᐞ](#table-of-contents)

<a id="authentication"></a>

This store contains `authentication` information about current logged in user.
This store contains following information;

* `loading<boolean>`, loading either user login or profile
* `loggedIn<boolean>`, is user logged in
* `profile<UserProfileInterface|null>`, logged in user profile
* `roles<Array<Role>>`, current user roles as an array
* `error<ServerErrorInterface|null>`, latest error from login or profile fetch

Store state is updated automatically by user login / logout events. Also note
that store is initialized by possible `token` value in `local storage` if/when
user refresh page.

### Error [ᐞ](#table-of-contents)

<a id="error"></a>

This store contains following `error` information;

* `errorSnackbar<ServerErrorInterface|null>`, Error that is show on snackbar

Application `ErrorInterceptor` is using this store to show possible HTTP errors
to user. With this store you can easily dispatch events to show some error
message in your application.

### Layout [ᐞ](#table-of-contents)

<a id="layout"></a>

This store contains following generic `layout` information;

* `language<Language>`, current language that application uses - this language
is always one of the languages that your application supports - see `Language`
enum for this.
* `viewport<Viewport>`, current application viewport; xs, sm, md, lg or xl -
these will help you to build your components for each viewport size more
easily than just using `fxFlex*` attributes on your templates - although those
are still useful and you should use those.
* `device<Device>`, what kind of "device" user is using. This is determined
by `Viewports` constant.

When `language` property is changed it triggers `@jsverse/transloco` to change
used language to specified one + stores that language to `session storage`.
Login changes the language to the one in the user's account. If the user changes
it after that, the choice is kept when the page is reloaded, until the next login
or logout. It is not saved to the account, so a new tab uses the language of the
account.

`viewport` and `device` properties are updated automatically when user changes
browser viewport.

## Loading screen [ᐞ](#table-of-contents)

<a id="loading-screen"></a>

`src/index.html` contains a loading animation that is shown until the first
page is ready. Application loads behind it, and `LoadingScreenService` hides it
after the first navigation.

* The whole animation is always shown; tiles land and stay still for a moment
  before the ending starts. This takes 1.7 seconds, and loading time is included
  in it. Change `LoadingScreenService.animationTime` to adjust it.
* If loading takes longer than that, the tiles wave until the page is ready.
* When the page is ready, the tiles explode over the edges of the screen and
  reveal it. This takes 1.2 seconds, and the page can be used right from the
  start of it.
* The background follows the selected theme. If user has asked for reduced
  motion, the tiles do not move and the screen just fades out.

## Production headers [ᐞ](#table-of-contents)

<a id="production-headers"></a>

The production image sends security and cache headers, which are defined in
`docker/nginx.conf` file. Check these when you change the application:

* **Content security policy:** styles, fonts, images and API requests are limited
  in `docker/nginx.conf`. If you load those from a new domain, add it there. API
  requests are allowed to all `https:` addresses; replace that with the address
  of your own API to make it stricter. See [Fonts](FONTS.md) for adding fonts.
* **Scripts:** the production build adds a policy for scripts to `index.html`,
  with `autoCsp` option in `angular.json`. This is a preview feature of Angular.
  Scripts that are not part of the build are blocked.
* **Frames:** other sites cannot show the application inside a frame.
* **HTTPS:** browsers use only HTTPS for one year after a visit, if proxy in
  front of the image sends `X-Forwarded-Proto: https`.
* **Cache:** browsers keep files that have a content hash in their name for one
  year. All the other files are checked from the server each time.

These are not used with `make start` or `make start-production`. CI checks them
with `make check-production-image`; see the
[script guide](../scripts/README.md#production-image-header-check).

## Interceptors [ᐞ](#table-of-contents)

<a id="interceptors"></a>

Application contains some generic interceptors that will help you to
development your application. Note that these interceptors relies that you're
using
[Symfony Flex Backend](https://github.com/tarlepp/symfony-flex-backend)
or similar backend.

### Error interceptor [ᐞ](#table-of-contents)

<a id="error-interceptor"></a>

Generic HTTP error interceptor that will dispatch event to
[Error store](#error),
so that error is shown within Angular Material snackbar.

## Links [ᐞ](#table-of-contents)

<a id="links"></a>

* [@angular/material](https://material.angular.io/)
* [@angular/flex-layout](https://github.com/angular/flex-layout)
* [@auth0/angular-jwt](https://github.com/auth0/angular2-jwt)
* [@jsverse/transloco](https://github.com/jsverse/transloco)
* [@ngrx/store](https://ngrx.io/guide/store)
* [ngx-webstorage](https://github.com/PillowPillow/ng2-webstorage)

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
