import re
import sys
import json
import psycopg
import subprocess
from pathlib import Path

def print_error(e):
  # Детали — только в stderr (лог сервера); клиенту — общее сообщение
  print(f"Ошибка: {e}", file=sys.stderr)
  print(json.dumps({'status': -1, 'message': 'Ошибка при обработке запроса'}, ensure_ascii=False, indent=2, default=str))
  sys.exit(0)

# получение аргументов командной строки вида 'ключ=значение' в словарь.
def get_query_params():
  params = {}
  try:
    for arg in sys.argv[1:]:
      if '=' in arg:
        key, value = arg.split('=', 1)
        params[key] = value
    return params
  except Exception as e:
    print_error(e)

# получение параметров из config файла
def get_config():
  try:
    base_dir = Path(__file__).resolve().parent
    with open(base_dir / '../../env.sh', "r", encoding="utf-8") as f:
      bash_content = f.read()
    pattern = r"export\s+(\w+)=[\"\']?([^\s\"\']+)[\"\']?"
    config = dict(re.findall(pattern, bash_content))
    return config
  except Exception as e:
    print_error(e)

# конструктор строки подключения к БД
def get_connstr():
  config = get_config()
  try:
    return f"dbname={config.get('DBNAME')} user={config.get('DBUSER')} password={config.get('DBPASS')} host={config.get('DBHOST')} port={config.get('DBPORT')}"
  except Exception as e:
    print_error(e)

def get_data():
  query_params = get_query_params()
  rules = query_params.get("rules", "null")
  # print(rules) 

  try:
    with psycopg.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT profile.urx_put_tasks(%s);", (rules,))
        raw_result = cur.fetchone()[0]
        # print(raw_result)

        # Если функция возвращает тип JSON/JSONB, psycopg3 автоматически 
        # превратит его в Python-словарь. Если вернулась строка, раскомментируйте:
        # data = json.loads(raw_result)
        # data = raw_result
        data = json.dumps(raw_result, ensure_ascii=False, indent=2, default=str)
        # print(data)
        return data
        # if isinstance(raw_result, tuple):
        #     data = raw_result[0]
        # else:
        #     data = raw_result

  except Exception as e:
    print_error(e)


def sync_cron():
  base_dir = Path(__file__).resolve().parent
  script = base_dir / "../cron.py"
  result = subprocess.run(
    [sys.executable, str(script)],
    capture_output=True,
    text=True,
    encoding="utf-8",
  )

  if result.returncode != 0:
    print(f"web/cron.py завершился с кодом {result.returncode}: {result.stderr.strip()}", file=sys.stderr)
    print_error("Не удалось синхронизировать расписание")

  if result.stdout.strip():
    print(result.stdout.strip())


if __name__ == "__main__":
  get_data()
  sync_cron()
