import sys
import psycopg2
import re
import json
from jinja2 import Environment, FileSystemLoader
from pathlib import Path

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

def get_data():
  query_params = get_query_params()
  server = query_params.get("server", "null")
  fr = query_params.get("from", "null")
  to = query_params.get("to", "null")
  
  try:
    with psycopg2.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT profile.get_report(%s,%s,%s);", (server,int(fr),int(to),))
        result = cur.fetchone()[0]
        return result

  except Exception as e:
    print_error(e)




# def get_query_params():
#   # """Собирает аргументы командной строки вида 'ключ=значение' в словарь."""
#   params = {}
#   for arg in sys.argv[1:]:
#     if '=' in arg:
#       key, value = arg.split('=', 1)
#       params[key] = value
#   return params

# def main():
  # query_params = get_query_params()
  # server = query_params.get("server", "null")
  # fr = query_params.get("from", "null")
  # to = query_params.get("to", "null")

  # base_dir = Path(__file__).resolve().parent

  # # Подключение к PostgreSQL и вызов функции
  # # conn_info = "dbname=pg_profile user=postgres password=postgres host=10.116.41.208 port=54321"
  # with open(base_dir / '../../env.sh', "r", encoding="utf-8") as f:
  #   bash_content = f.read()
  # pattern = r"export\s+(\w+)=[\"\']?([^\s\"\']+)[\"\']?"
  # config = dict(re.findall(pattern, bash_content))
  # conn_info = f"dbname={config.get('DBNAME')} user={config.get('DBUSER')} password={config.get('DBPASS')} host={config.get('DBHOST')} port={config.get('DBPORT')}"

  # try:
  #   with psycopg.connect(conn_info) as conn:
  #     with conn.cursor() as cur:
  #       # Вызываем встроенную функцию Postgres. 
  #       # Передаем аргумент (например, ID пользователя = 42)

  #       # print(server)
  #       # print(fr)
  #       # print(to)
  #       cur.execute("SELECT profile.get_report(%s,%s::int,%s::int);", (server,fr,to,))

  #       # Получаем результат (строку JSON или сырой словарь)
  #       raw_result = cur.fetchone()[0]

  #       # Если функция возвращает тип JSON/JSONB, psycopg3 автоматически 
  #       # превратит его в Python-словарь. Если вернулась строка, раскомментируйте:
  #       # data = json.loads(raw_result)
  #       data = raw_result
  #       # print(data);
    
  #       # if isinstance(raw_result, tuple):
  #       #     data = raw_result[0]
  #       # else:
  #       #     data = raw_result

  #   # 3. Рендеринг шаблона полученными данными
  #   output = data
  #   # output = re.sub(r'\s+', ' ', output).strip()


if __name__ == "__main__":
  # main()
  data = get_data()
  output = data
  # output = re.sub(r'\s+', ' ', output).strip()
  print(output)
