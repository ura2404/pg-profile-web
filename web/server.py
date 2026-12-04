"""Веб-сервер PG Profile.

Маршруты:
  /, /servers, /samples, /journal, /report -> HTML-страницы (скрипты в web/models/)
  /ajax/<имя>[.py]                 -> AJAX-скрипты (web/ajax/), ответ JSON
  /res/<путь> и URL с расширением  -> статика (web/res/)

Запуск: python web/server.py
Конфиг: env.sh в корне проекта (строки вида export NAME=value).
"""

from __future__ import annotations

import json
import logging
import mimetypes
import os
import re
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import psycopg

# ---------------------------------------------------------------------------
# Пути и константы
# ---------------------------------------------------------------------------
BASE_DIR: Path = Path(__file__).resolve().parent
STATIC_DIR: Path = (BASE_DIR / "res").resolve()
MODELS_DIR: Path = BASE_DIR / "models"
AJAX_DIR: Path = BASE_DIR / "ajax"
ENV_FILE: Path = BASE_DIR.parent / "env.sh"
CRON_SCRIPT: Path = BASE_DIR / "cron.py"

SCRIPT_TIMEOUT: int = 300        # лимит времени выполнения скрипта, сек
CRON_TIMEOUT: int = 120          # лимит времени работы web/cron.py, сек
DB_CONNECT_TIMEOUT: int = 10     # таймаут подключения к БД, сек
STATIC_CHUNK_SIZE: int = 65_536  # размер буфера стриминга статики, байт
MAX_ARGS_TOTAL_LEN: int = 4096   # лимит суммарной длины query-параметров, симв

REQUIRED_CONFIG_KEYS: tuple[str, ...] = (
    "PORT", "DBNAME", "DBUSER", "DBPASS", "DBHOST", "DBPORT",
)

logger = logging.getLogger("pg_profile")


class ConfigError(RuntimeError):
    """Ошибка конфигурационного файла env.sh."""


class PgProfileHandler(BaseHTTPRequestHandler):
    """Обработчик GET/OPTIONS: AJAX-скрипты, статика, HTML-страницы."""

    def _send_text(
        self,
        status_code: int,
        text_content: str,
        content_type: str = "text/html; charset=utf-8",
    ) -> None:
        """Отправка ответа с CORS-заголовками для AJAX."""
        body = text_content.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, file_path: Path) -> None:
        """Отправка статик-файла порциями (без загрузки всего файла в память)."""
        try:
            resolved = file_path.resolve()
        except OSError:
            resolved = None
        if resolved is None or not resolved.is_relative_to(STATIC_DIR) or not resolved.is_file():
            self._send_text(404, "Not Found", "text/plain; charset=utf-8")
            return

        mime_type = mimetypes.guess_type(str(resolved))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", mime_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "max-age=300")
        self.end_headers()
        with resolved.open("rb") as stream:
            for chunk in iter(lambda: stream.read(STATIC_CHUNK_SIZE), b""):
                self.wfile.write(chunk)

    def do_OPTIONS(self) -> None:
        """Обработка предзапросов CORS preflight."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "X-Requested-With, Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        """Маршрутизация GET; непредвиденная ошибка -> общий 500, трейсбэк в лог."""
        try:
            self._route_get()
        except (BrokenPipeError, ConnectionResetError):
            logger.debug("Клиент отключился во время запроса %s", self.path)
        except Exception:  # финальный guard: клиенту — 500, трейсбэк — в лог
            logger.exception("Необработанная ошибка запроса %s", self.path)
            try:
                self._send_text(
                    500, build_json_error(-1, "Internal server error"),
                    "application/json; charset=utf-8",
                )
            except (BrokenPipeError, ConnectionResetError):
                pass

    def _route_get(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query_params = parse_qs(parsed.query)

        # 1. AJAX-скрипты (web/ajax/)
        if path.startswith("/ajax/"):
            script_name = path[len("/ajax/"):].rstrip("/")
            if not script_name.endswith(".py"):
                script_name += ".py"
            status_code, body = execute_script(AJAX_DIR, script_name, query_params)
            self._send_text(status_code, body, "application/json; charset=utf-8")
            return

        # 2. Статика (web/res/)
        if path.startswith("/res/"):
            self._send_static(STATIC_DIR / path[len("/res/"):])
            return
        if Path(path).suffix:
            self._send_static(STATIC_DIR / path.lstrip("/"))
            return

        # 3. HTML-страницы (скрипты в web/models/)
        html_endpoints: dict[str, str] = {
            "/": "servers.py",
            "/servers": "servers.py",
            "/samples": "samples.py",
            "/journal": "journal.py",
            "/report": "report.py",
        }
        script_name = html_endpoints.get(path)
        if script_name is None:
            self._send_text(
                404, build_json_error(-2, "Endpoint not found"),
                "application/json; charset=utf-8",
            )
            return

        status_code, body = execute_script(MODELS_DIR, script_name, query_params)
        self._send_text(status_code, body, "text/html; charset=utf-8")


# ---------------------------------------------------------------------------
# Конфигурация
# ---------------------------------------------------------------------------
_ENV_VALUE_RE = re.compile(r"^(?P<name>[A-Za-z_][A-Za-z0-9_]*)=(?P<value>.*)$")


def parse_env_file(path: Path) -> dict[str, str]:
    """Разбирает строки `export NAME=value` из env.sh.

    Комментарии (включая `#export ...`) игнорируются, кавычки со значения
    снимаются (значения с пробелами сохраняются), при дубликатах
    действует последнее значение.
    """
    if not path.is_file():
        raise ConfigError(f"Файл конфигурации не найден: {path}")

    config: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line.startswith("export "):
            continue
        match = _ENV_VALUE_RE.match(line[len("export "):].strip())
        if match is None:
            logger.warning("Не распознана строка в %s: %r", path.name, line)
            continue
        value = match["value"].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        config[match["name"]] = value
    return config


def load_config(path: Path = ENV_FILE) -> dict[str, str]:
    """Читает конфигурацию и проверяет обязательные переменные."""
    config = parse_env_file(path)
    missing = [key for key in REQUIRED_CONFIG_KEYS if key not in config]
    if missing:
        raise ConfigError(f"Не заданы переменные в {path.name}: {', '.join(missing)}")
    return config


def get_port(config: dict[str, str]) -> int:
    try:
        return int(config["PORT"])
    except ValueError:
        raise ConfigError(
            f"Значение PORT в env.sh не является числом: {config['PORT']!r}"
        ) from None


def build_connstr(config: dict[str, str]) -> str:
    """Строка подключения к PostgreSQL. НЕ логировать: содержит пароль."""
    return (
        f"dbname={config['DBNAME']} user={config['DBUSER']} "
        f"password={config['DBPASS']} host={config['DBHOST']} port={config['DBPORT']}"
    )


# ---------------------------------------------------------------------------
# Инициализация
# ---------------------------------------------------------------------------
def init_db(connstr: str, port: int) -> None:
    """Регистрирует сетап в БД: profile.urx_init_db."""
    payload = json.dumps({"connstr": connstr, "port": port})
    with psycopg.connect(connstr, connect_timeout=DB_CONNECT_TIMEOUT) as conn:
        with conn.cursor() as cur:
            cur.execute("select * from profile.urx_init_db(%s);", (payload,))
    logger.info("БД инициализирована (profile.urx_init_db)")


def init_cron() -> None:
    """Синхронизирует crontab пользователя (web/cron.py).

    Сбой не блокирует старт веб-сервера — ошибка пишется в лог.
    """
    if not CRON_SCRIPT.is_file():
        logger.warning("Скрипт cron не найден: %s — синхронизация пропущена", CRON_SCRIPT)
        return
    try:
        result = subprocess.run(
            [sys.executable, str(CRON_SCRIPT)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            timeout=CRON_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        logger.error("web/cron.py не завершился за %ss", CRON_TIMEOUT)
        return
    if result.returncode != 0:
        logger.error(
            "web/cron.py завершился с кодом %s: %s",
            result.returncode, result.stderr.strip(),
        )
        return
    if result.stdout.strip():
        logger.info("Синхронизация crontab: %s", result.stdout.strip())


# ---------------------------------------------------------------------------
# Выполнение внешних скриптов
# ---------------------------------------------------------------------------
def resolve_script(base_dir: Path, name: str) -> Path | None:
    """Путь к скрипту внутри base_dir или None, если он вне каталога.

    Защита от path traversal: абсолютные пути, сегменты `.`/`..` и любой
    результат resolve() за пределами base_dir отклоняются.
    """
    if not name or name.startswith(("/", "\\")):
        return None
    if any(part in {".", ".."} for part in Path(name).parts):
        return None
    script = (base_dir / name).resolve()
    if not script.is_relative_to(base_dir.resolve()) or not script.is_file():
        return None
    return script


def build_json_error(status: int, message: str) -> str:
    """Корректный JSON-ответ об ошибке (json.dumps сам экранирует кавычки/переносы)."""
    return json.dumps({"status": status, "message": message}, ensure_ascii=False)


def execute_script(
    target_dir: Path,
    script_name: str,
    query_params: dict[str, list[str]],
) -> tuple[int, str]:
    """Выполняет Python-скрипт и возвращает (http_status, body).

    Клиенту отдаётся только общее сообщение об ошибке; детали
    (stderr, трейсбэки) пишутся в лог сервера — это защита от утечки
    секретов и локальных путей в HTTP-ответ.
    """
    script_path = resolve_script(target_dir, script_name)
    if script_path is None:
        logger.warning(
            "Отклонён запрос на выполнение скрипта вне %s: %r",
            target_dir.name, script_name,
        )
        return 404, build_json_error(-2, f"Script not found: {script_name}")

    args: list[str] = [sys.executable, str(script_path)]
    total_len = sum(
        len(key) + len(value) + 1
        for key, values in query_params.items()
        for value in values
    )
    if total_len > MAX_ARGS_TOTAL_LEN:
        return 400, build_json_error(-1, "Query parameters are too long")
    for key, values in query_params.items():
        for value in values:
            args.append(f"{key}={value}")

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    try:
        result = subprocess.run(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            timeout=SCRIPT_TIMEOUT,
            cwd=target_dir,
            env=env,
        )
    except subprocess.TimeoutExpired:
        logger.error("Скрипт %s не завершился за %ss", script_path.name, SCRIPT_TIMEOUT)
        return 504, build_json_error(-1, f"Script execution timed out ({SCRIPT_TIMEOUT}s)")
    except OSError:
        logger.exception("Не удалось запустить скрипт %s", script_path)
        return 500, build_json_error(-1, "Internal server error")

    if result.returncode != 0:
        logger.error(
            "Скрипт %s завершился с кодом %s: %s",
            script_path.name, result.returncode, result.stderr.strip(),
        )
        return 500, build_json_error(-1, "Script execution error")
    return 200, result.stdout.strip()


# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------
def run() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    try:
        config = load_config()
        port = get_port(config)
    except ConfigError as exc:
        logger.error("Ошибка конфигурации: %s", exc)
        sys.exit(1)

    try:
        init_db(build_connstr(config), port)
    except (psycopg.Error, OSError) as exc:
        # Сбой инициализации БД не роняет веб-сервер: страницы отработают,
        # когда БД станет доступна (полезно при плановых работах на БД).
        logger.error("Не удалось инициализировать БД (работаем без инициализации): %s", exc)

    init_cron()

    # "" = все интерфейсы (как было раньше). Для локального доступа можно
    # задать "127.0.0.1" или вынести в env.sh (BIND_HOST).
    server_address = ("", port)
    httpd = ThreadingHTTPServer(server_address, PgProfileHandler)
    logger.info("Сервер запущен на порту %s (Ctrl+C — останов)", port)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Останавливаю сервер...")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    run()
