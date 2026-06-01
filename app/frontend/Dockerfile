# syntax=docker/dockerfile:1.6
FROM nginx:1.27-alpine

RUN rm /etc/nginx/conf.d/default.conf

COPY nginx/default.conf /etc/nginx/conf.d/default.conf

WORKDIR /usr/share/nginx/html
COPY *.html ./
COPY css/ ./css/
COPY js/ ./js/

EXPOSE 80

# Alpine ships busybox wget — no apk install needed.
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://localhost/ || exit 1
