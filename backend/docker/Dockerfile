FROM php:8.4-cli

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev libzip-dev unzip git \
    && docker-php-ext-install pdo_pgsql zip opcache \
    && rm -rf /var/lib/apt/lists/*

# Bind mounts from Windows are slow to stat; OPcache keeps compiled scripts in memory.
RUN printf "opcache.enable_cli=1\nopcache.revalidate_freq=2\nopcache.memory_consumption=128\n" \
    > /usr/local/etc/php/conf.d/opcache-dev.ini

COPY --from=composer:2.8 /usr/bin/composer /usr/bin/composer
COPY docker/entrypoint.sh /usr/local/bin/entrypoint
RUN chmod +x /usr/local/bin/entrypoint

WORKDIR /var/www/html
ENV PHP_CLI_SERVER_WORKERS=4

ENTRYPOINT ["entrypoint"]
# --no-reload passes the full container environment to the PHP server process.
CMD ["php", "artisan", "serve", "--host=0.0.0.0", "--port=8000", "--no-reload"]
