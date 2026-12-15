# Stage 0, "build-stage", based on Node.js, to build and compile the frontend
FROM node:20 AS build-stage

WORKDIR /app

COPY package*.json /app/

RUN npm install

COPY ./ /app/

ARG VITE_API_URL

ENV NODE_OPTIONS="--max-old-space-size=3072"

RUN npm run build

# Allow the app to call the backend in the Content-Security-Policy: the origin of
# the same VITE_API_URL the build used (build arg or .env.production)
RUN API_ORIGIN=$(node scripts/csp-api-origin.mjs) \
    && echo "CSP connect-src API origin: ${API_ORIGIN:-<same origin only>}" \
    && sed "s#__API_ORIGIN__#${API_ORIGIN}#" nginx.conf > /app/nginx.default.conf


# Stage 1, based on Nginx, to have only the compiled app, ready for production with Nginx
FROM nginx:1

# Install Debian security updates the base image doesn't have yet
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

# Run nginx as the image's non-root "nginx" user: drop the "user" directive, move
# the pid file to /tmp, and let that user write nginx's cache. The site config
# listens on 8080, as a non-root user can't bind port 80 everywhere.
RUN sed -i -e '/^user /d' -e 's#^pid .*#pid /tmp/nginx.pid;#' /etc/nginx/nginx.conf \
    && chown -R nginx:nginx /var/cache/nginx

COPY --from=build-stage /app/dist/ /usr/share/nginx/html

COPY --from=build-stage /app/nginx.default.conf /etc/nginx/conf.d/default.conf
COPY ./nginx-backend-not-found.conf /etc/nginx/extra-conf.d/backend-not-found.conf

USER nginx
