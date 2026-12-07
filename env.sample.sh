## Конфигурационный файл.
##
## @version 1.0 2026-10-12
## @author Подковалихин Юрий podkovalihin-y@datagile.ru

# -----------------------------------------------------------------------------
# web ссылка на проект
export HOME="http://localhost"
export PORT=8080

# имя пользователя, от имени которого будет запущен сервер
export USER=ura

# -----------------------------------------------------------------------------
# имя и пароль пользователя (роли) БД с правами, достаточными для создания и изменения БД
export DBUSER=postgres
export DBPASS=postgres

# ip или hostname и порт сервера БД
export DBHOST=<10.116.41.208>
export DBPORT=5432

# имя БД
export DBNAME=pg_profile

# LOCALE_PROVIDER = провайдер локали, определяет механизм локалей:
#   - libc - классические локали ОС (ru_RU.UTF-8, en_US.UTF-8)
#   - icu  - современный механизм ICU (ru-RU, und-x-icu)
export LOCALE_PROVIDER="icu"

# SEARCH_PATH для БД
# export SEARCH_PATH="\"\$user\", publiс"
export SEARCH_PATH="publiс"
