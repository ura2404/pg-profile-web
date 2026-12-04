import json
import sys
from pathlib import Path
import psycopg2
from jinja2 import Environment, FileSystemLoader

def print_error(e):
  print(json.dumps({'status': -1, 'message': f"Ошибка: {e}"}, ensure_ascii=False, indent=2, default=str))
  exit()


def get_query_params():
  # """Собирает аргументы командной строки вида 'ключ=значение' в словарь."""
  params = {}
  for arg in sys.argv[1:]:
    if '=' in arg:
      key, value = arg.split('=', 1)
      params[key] = value
  return params

def main():
  # 1. Получаем GET-параметры из веб-сервера
  query_params = get_query_params()

  # Извлекаем параметр 'page', если его нет или это не число — берем дефолтный 1
  connstr = query_params.get("connstr", "null")

  try:
    with psycopg2.connect(connstr) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT version();")
        raw_result = cur.fetchone()[0]
        # print(raw_result)
        res = {
          'status': 1,
          'message' : "OK"
        }
        res = json.dumps(res, ensure_ascii=False, indent=2, default=str)
        print(res)
        
  except Exception as e:
    print_error(e)

if __name__ == "__main__":
  main()
