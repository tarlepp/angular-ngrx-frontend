ARG TARGET=production

# Stage 1: Dependencies
FROM node:26.15.1-trixie@sha256:92161bd46fb90ae229ff170d73c37f231bb152f52d2264b72b8ac5d00c760f21 AS dependencies

WORKDIR /app

COPY Makefile package.json yarn.lock .yarnrc.yml version.js ./
COPY .yarn ./.yarn

ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0

RUN APP_IMAGE_BUILD=1 make EXECUTION_ENV=image bootstrap-corepack prepare-yarn install-immutable

# Stage 2: Development
FROM node:26.15.1-trixie-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS development

# Let's use bash as a default shell with login each time
SHELL ["/bin/bash", "--login", "-c"]

# Update package list and install necessary libraries
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bash \
        bash-completion \
        curl \
        fish \
        git \
        jq \
        libnss3-tools \
        locales \
        make \
        nano \
        python3-dev \
        python3-pip \
        python3-setuptools \
        sudo \
        unzip \
    && rm -rf /var/lib/apt/lists/*

# Set the locale
RUN sed -i '/en_US.UTF-8/s/^# //g' /etc/locale.gen \
    && locale-gen

ENV LANG=en_US.UTF-8
ENV LANGUAGE=en_US:en
ENV LC_ALL=en_US.UTF-8
ENV COREPACK_ENABLE_DOWNLOAD_PROMPT=0

WORKDIR /app

COPY requirements-python-lint.txt ./
COPY requirements-python-typecheck.txt ./
COPY Makefile package.json ./

# npm is needed only to install Corepack. Remove it afterwards, because the
# packages bundled with it get security fixes later than the project's own.
RUN APP_IMAGE_BUILD=1 make EXECUTION_ENV=image bootstrap-corepack \
    && rm -rf /usr/local/lib/node_modules/npm /usr/local/bin/npm /usr/local/bin/npx

# Copy source code to container
COPY . .

RUN APP_IMAGE_BUILD=1 make EXECUTION_ENV=image prepare-yarn

# Add necessary stuff to bash autocomplete
RUN echo 'source /usr/share/bash-completion/bash_completion' >> /etc/bash.bashrc \
    && curl https://raw.githubusercontent.com/dsifford/yarn-completion/master/yarn-completion.bash >> /etc/bash.bashrc \
    && printf '\nNG_COMMANDS="add build config doc e2e generate help lint new run serve test update version xi18n"\ncomplete -W "$NG_COMMANDS" ng\n' >> /etc/bash.bashrc

# Link `ng` command and set entrypoint with executable permissions
RUN ln -s /app/node_modules/.bin/ng /usr/local/bin/ng \
    && chmod +x docker-entrypoint-dev.sh

# Add node user to sudo group and set password to `node`
RUN usermod -a -G sudo node \
    && usermod -p $(perl -e 'print crypt($ARGV[0], "password")' 'node') node \
    && echo 'node ALL=(ALL) ALL' >> /etc/sudoers

RUN mkdir -p /home/node/.config/fish/completions \
    && mkdir -p /home/node/.config/fish/functions \
    && mkdir -p /home/node/.local/share \
    && chmod 777 -R /home/node

USER node

RUN pip3 install thefuck --user --no-warn-script-location --break-system-packages
RUN pip3 install --user --no-warn-script-location --break-system-packages \
    --requirement requirements-python-lint.txt \
    --requirement requirements-python-typecheck.txt

# thefuck 3.32 still imports deprecated `imp`; patch it for Python 3.13.
RUN python3 - <<'PY'
from pathlib import Path
import site

base = Path(site.getusersitepackages()) / 'thefuck'
compat = """from importlib.util import module_from_spec, spec_from_file_location

def load_source(name, path):
    spec = spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f\"Cannot load module {name!r} from {path!r}\")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

"""

for filename in ('conf.py', 'types.py'):
    path = base / filename
    if not path.exists():
        raise FileNotFoundError(path)
    text = path.read_text()
    if 'from imp import load_source\n' not in text:
        raise RuntimeError(f'Missing expected import in {path}')
    text = text.replace('from imp import load_source\n', compat, 1)
    path.write_text(text)
PY

RUN fish -c 'curl -sL git.io/fisher | source && fisher install jorgebucaran/fisher' \
    && fish -c 'fisher install jorgebucaran/nvm.fish'

COPY ./docker/fish /home/node/.config/fish/

USER root

RUN chmod 777 -R /home/node /tmp \
    && rm -rf /tmp/fish.node

USER node

# User environment
ENV PATH="$PATH:/home/node/.local/bin"
ENV XDG_RUNTIME_PATH=/home/node/.tmp

COPY --chown=node:node ./docker/bash/thefuck.bash /home/node/.config/bash/thefuck.bash

RUN echo 'source /home/node/.config/bash/thefuck.bash' >> /home/node/.bashrc

# Expose port 4200 outside
EXPOSE 4200

# Set custom entrypoint for dev container
ENTRYPOINT ["/app/docker-entrypoint-dev.sh"]

# Stage 3: Builder
FROM dependencies AS builder

WORKDIR /app

# Copy source code
COPY . .

# Build the application
RUN APP_IMAGE_BUILD=1 make EXECUTION_ENV=image build-prod

# Stage 4: Production
FROM nginx:1.31.11-alpine-slim@sha256:16e1ee2677b0d3bd86f318c5d92e53e77fd84ee60a51313f712b805367059865 AS production

RUN apk upgrade --no-cache busybox busybox-binsh ssl_client

# Copy nginx configuration and build application inside the final container
COPY --from=builder /app/docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist/angular-frontend/browser /usr/share/nginx/html

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
