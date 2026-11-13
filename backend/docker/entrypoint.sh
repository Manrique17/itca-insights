#!/bin/sh
set -e

[ -f vendor/autoload.php ] || composer install --no-interaction --prefer-dist

# Runtime config comes from compose; .env only holds the generated application key.
[ -f .env ] || echo "APP_KEY=" > .env
grep -q '^APP_KEY=.\+' .env || php artisan key:generate --force

php artisan migrate --force
php artisan db:seed --force

exec "$@"
