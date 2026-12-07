# Проверка строки подключения к БД (AJAX-скрипт).
#
# Безопасность: подключение разрешено только к хосту/порту из env.sh —
# произвольные host/port от клиента отклоняются (защита от исходящих
# соединений в произвольную сеть). dbname/user/password берутся из строки
# клиента, host/port — только из конфигурации сервера.
import json
import re
import sys
from pathlib import Path

import psycopg

CONNECT_TIMEOUT = 10
MAX_MESSAGE_LEN = 300

# key=value, значение в двойных/одинарных кавычках или до пробела
_CONN_KEY_RE = re.compile(r"""
    (?P<name>[A-Za-z_][A-Za-z0-9_]*)\s*=\s*
    (
        "(?P<quoted>[^"]*)"
      | '(?P<single>[^']*)'
      | (?P<plain>\S*)
    )
""", re.VERBOSE)


def print_error(message: str) -> None:
  print(json.dumps(
    {'status': -1, 'message': str(message)[:MAX_MESSAGE_LEN]},
    ensure_ascii=False, indent=2, default=str,
  ))


def get_config() -> dict:
  """Читает env.sh (строки `export NAME=value`); при дубликатах побеждает последнее."""
  base_dir = Path(__file__).resolve().parent
  env_file = base_dir / '../../env.sh'
  config: dict[str, str] = {}
  with open(env_file, "r", encoding="utf-8") as f:
    for raw_line in f:
      line = raw_line.strip()
      if not line.startswith("export "):
        continue
      match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)=(.*)$", line[len("export "):].strip())
      if not match:
        continue
      value = match.group(2).strip()
      if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
      config[match.group(1)] = value

  missing = [key for key in ("DBNAME", "DBUSER", "DBPASS", "DBHOST", "DBPORT") if not config.get(key)]
  if missing:
    raise ValueError(f"Не заданы переменные в env.sh: {', '.join(missing)}")
  return config


def parse_connstr(connstr: str) -> dict:
  """Разбирает строку подключения вида 'dbname=.. user=.. password=.. '."""
  params: dict[str, str] = {}
  for match in _CONN_KEY_RE.finditer(connstr or ""):
    value = match["quoted"]
    if value is None:
      value = match["single"]
    if value is None:
      value = match["plain"]
    params[match["name"].lower()] = value
  return params


def resolve_connstr(raw: str, config: dict) -> tuple[str | None, str | None]:
  """Формирует строку подключения для проверки.

  Возвращает (connstr, None) при успехе или (None, reason), если клиент
  указал host/port, отличающиеся от настроенных в env.sh.
  """
  client = parse_connstr(raw)
  if client.get("host") and client["host"] != config["DBHOST"]:
    return None, "Допустим только хост из конфигурации"
  if client.get("port") and client["port"] != config["DBPORT"]:
    return None, "Допустим только порт из конфигурации"

  dbname = client.get("dbname", config["DBNAME"])
  user = client.get("user", config["DBUSER"])
  password = client.get("password", "")
  connstr = (
    f"dbname={dbname} user={user} password={password} "
    f"host={config['DBHOST']} port={config['DBPORT']} connect_timeout={CONNECT_TIMEOUT}"
  )
  return connstr, None


def main() -> None:
  # 1. Получаем GET-параметры из веб-сервера
  query_params: dict[str, str] = {}
  for arg in sys.argv[1:]:
    if "=" in arg:
      key, value = arg.split("=", 1)
      query_params[key] = value

  try:
    config = get_config()
  except Exception as e:
    print(f"Ошибка конфигурации: {e}", file=sys.stderr)
    print_error("Не удалось прочитать конфигурацию")
    return

  connstr, error = resolve_connstr(query_params.get("connstr", ""), config)
  if error is not None:
    print_error(error)
    return

  try:
    # 2. Пробуем подключиться и выполнить тестовый запрос
    with psycopg.connect(connstr) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT version();")
    print(json.dumps({'status': 1, 'message': 'OK'}, ensure_ascii=False, indent=2))

  except Exception as e:
    print(f"Ошибка подключения: {e}", file=sys.stderr)
    print_error(f"Не удалось подключиться: {e}")


if __name__ == "__main__":
  main()
