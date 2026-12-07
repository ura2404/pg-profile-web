# pg_profile Web UI

A modern web interface for pg_profile — the PostgreSQL historical workload profiling extension.
This tool eliminates the need to manually run SQL queries (get_report, take_sample, etc.) in psql and save raw HTML files to disk. Instead, you can manage servers, take snapshots, and browse interactive performance reports directly in your browser.

## Key Features

  - Multi-Server Management: Connect and monitor multiple PostgreSQL clusters configured in pg_profile.
  - Sample Explorer: Browse available statistics samples with timestamps and descriptions.
  - One-Click Reports: Generate standard and differential reports (get_report / get_diffreport) between any two sample intervals.
  - Baseline Management: Create, view, and delete baselines directly from the UI.
  - Built-in Report Viewer: Render generated HTML reports seamlessly without downloading files locally.

## Tech Stack

  - Frontend: jQuery, Tailwind CSS
  - Backend: Python
  - Database: PostgreSQL 14+ with pg_profile (v4.x+) installed


## Quick Start

### Prerequisites

1. A PostgreSQL instance with the pg_profile extension installed and configured.
2. A database user with execution permissions on the profile schema functions.

### Run with Docker (Recommended)

```bash
docker run -d \
  --name pg-profile-web \
  -p 8080:8080 \
  -e DB_HOST=your-postgres-host \
  -e DB_PORT=5432 \
  -e DB_NAME=postgres \
  -e DB_USER=pg_profile_user \
  -e DB_PASSWORD=secret \
  your-username/pg-profile-web:latest
```

Open http://localhost:8080 in your browser.

### Local Development

```bash
# 1. Clone the repository
git clone https://github.com/your-username/pg-profile-web.git
cd pg-profile-web

# 2. Install dependencies & start
# [Замените на ваши команды сборки и запуска]
npm install
npm run dev
```


### Configuration (env.sh)

```bash
# -----------------------------------------------------------------------------
# web ссылка на прект
export HOME="http://localhost"
export PORT=8080

# имя пользователя, от имени которого будет запущен сервер
export USER=user

# -----------------------------------------------------------------------------
# имя и пароль пользователя (роли) БД с правами, достаточными для создания и изменения БД
export DBUSER=postgres
export DBPASS=postgres

# ip или hostname и порт сервера БД
#export DBHOST=10.10.10.10
export DBPORT=5432

# имя БД
export DBNAME=pg_profile

# LOCALE_PROVIDER = провайдер локали, определяет механизм локалей:
#   - libc - классические локали ОС (ru_RU.UTF-8, en_US.UTF-8)
#   - icu  - современный механизм ICU (ru-RU, und-x-icu)
# export LOCALE_PROVIDER="libc"
export LOCALE_PROVIDER="icu"

# SEARCH_PATH для БД
# export SEARCH_PATH="\"\$user\", publiс"
export SEARCH_PATH="publiс"
```

# Screenshots
... coming soon

# License

Distributed under the Apache License. See LICENSE for more information.

