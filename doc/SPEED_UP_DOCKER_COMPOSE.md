# What is this?

This document contains information about how you can speed up docker-compose
usage in development stage.

## Table of Contents [ᐞ](#table-of-contents)

<a id="table-of-contents"></a>

* [What is this?](#what-is-this)
  * [Table of Contents](#table-of-contents)
  * [Reasons?](#reasons)
  * [Environments with problems](#environments-with-problems)
    * [Windows](#windows)
    * [Mac](#mac)
    * [Linux](#linux)
  * [Installation of docker-sync](#installation-of-docker-sync)
    * [Configuration](#configuration)
    * [Startup](#startup)

## Reasons? [ᐞ](#table-of-contents)

<a id="reasons"></a>

IO traffic is the main reason why using Docker on certain environments
will be quite slow.

## Environments with problems [ᐞ](#table-of-contents)

<a id="environments-with-problems"></a>

Basically Windows and Mac; with Linux you should not have these problems at all.

### Windows [ᐞ](#table-of-contents)

<a id="windows"></a>

The "most" clean solution to solve this atm is to run eg. Ubuntu desktop within
[VMware](https://www.vmware.com/) / [VirtualBox](https://www.virtualbox.org/)
machines. And this means that you actually run your favorite IDE inside that
virtual machine.

Another way is to use [docker-sync](#installation-of-docker-sync). Application
itself already contains necessary [docker-sync.yml](../docker-sync.yml)
configuration file to help with this.

### Mac [ᐞ](#table-of-contents)

<a id="mac"></a>

With Mac there is a bit speed difference versus a pure Linux installation, but
you could try to speed that up by using [Docker for Mac Edge](https://docs.docker.com/docker-for-mac/edge-release-notes/)

Some benchmark about `Docker for Mac` versus `Docker for Mac Edge` can be found
in this
[Docker for Mac performance benchmark article](https://medium.com/@somwhatparanoid/tweaking-docker-for-mac-performance-for-php-and-symfony-b63f3395a1da)

And if that [Docker for Mac Edge](https://docs.docker.com/docker-for-mac/edge-release-notes/)
isn't fast enough for you, you could also setup that [docker-sync](#installation-of-docker-sync)
for your environment.

### Linux [ᐞ](#table-of-contents)

<a id="linux"></a>

No need to do anything `¯\_(ツ)_/¯`

## Installation of docker-sync [ᐞ](#table-of-contents)

<a id="installation-of-docker-sync"></a>

Follow install instructions from [docker-sync](http://docker-sync.io/)
website.

### Configuration [ᐞ](#table-of-contents)

<a id="configuration"></a>

Create a `compose.override.yaml` file with following content:

```yaml
#
# This file should NOT be added to your VCS, only purpose of this is to
# override those volumes with docker-sync.yml config
#
services:
  node:
    volumes:
      - frontend-code:/app:cached
volumes:
  frontend-code:
    external: true
```

### Startup [ᐞ](#table-of-contents)

<a id="startup"></a>

To start application you just need to use command;

```bash
docker-sync-stack start
```

---

[Back to resources index](README.md) - [Back to main README.md](../README.md)
