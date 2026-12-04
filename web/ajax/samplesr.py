import json
import sys
from pathlib import Path
import psycopg2
from jinja2 import Environment, FileSystemLoader
import re

def print_error(e):
  print(json.dumps({'status': -1, 'message': f"Ошибка: {e}"}, ensure_ascii=False, indent=2, default=str))
  exit()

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

def main():
  query_params = get_query_params()
  server_id = query_params.get("server_id", "null")
  fr = query_params.get("from", -1)
  to = query_params.get("to", -1)

  try:
    with psycopg2.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT profile.urx_remove_samples(%s,%s,%s);", (int(server_id),fr,to))
        raw_result = cur.fetchone()[0]
        data = json.dumps(raw_result, ensure_ascii=False, indent=2, default=str)

    print(data)

  except Exception as e:
    print_error(e)

if __name__ == "__main__":
  main()
