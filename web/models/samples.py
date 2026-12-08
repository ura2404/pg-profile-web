import sys
import psycopg
import re
import json
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

def print_error(e):
  # Детали — только в stderr (лог сервера); клиенту — общее сообщение
  print(f"Ошибка: {e}", file=sys.stderr)
  print(json.dumps({'status': -1, 'message': 'Ошибка при загрузке данных'}, ensure_ascii=False, indent=2, default=str))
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

def get_template(name):
  # 2. Находим абсолютный путь к папке ../templates относительно текущего файла скрипта
  base_dir = Path(__file__).resolve().parent
  templates_dir = base_dir / '../templates'

  try:
    # 3. Инициализируем загрузчик Jinja2
    file_loader = FileSystemLoader(str(templates_dir))
    env = Environment(loader=file_loader)
    # env = Environment(
    #     loader=file_loader,
    #     trim_blocks=True,      # Удаляет первую пустую строку после тега {% %}
    #     lstrip_blocks=True     # Удаляет пробелы и табы перед тегом {% %} с начала строки
    # )

    # Загружаем шаблон из этой папки
    template = env.get_template(name)
    return template
  
  except Exception as e:
    print_error(e)

# Безопасное целое из query-параметра: пустая строка/мусор → значение по умолчанию
def to_int(value, default):
  try:
    return int(value)
  except (TypeError, ValueError):
    return default

# Разбор и валидация query-параметров /samples: server_id, page (>=1), size
def parse_query(query_params):
  server_id = to_int(query_params.get("server_id"), -1)
  page = max(to_int(query_params.get("page"), 1), 1)
  size = to_int(query_params.get("size"), -1)
  return server_id, page, size

def get_data():
  query_params = get_query_params()
  server_id, page, size = parse_query(query_params)

  try:
    with psycopg.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT profile.urx_get_samples(pServerId=>%s,pPage=>%s,pSize=>%s);", (server_id, page, size))
        data = cur.fetchone()[0]
      # print(data)
        return data

  except Exception as e:
    print_error(e)

def main():
  config = get_config()
  home = f"{config.get('HOME') or 'http://localhost'}:{config.get('PORT') or '8080'}"

  template = get_template('samples.twig')

  data = get_data()
  data['links'] = {
    'Home'    : home,
    'Серверы' : home + '/servers',
    'Снимки'  : home + '/samples',
    'Журнал'  : home + '/journal'
  }  

  output = template.render(data)
  output = re.sub(r'\s+', ' ', output).strip()
  print(output)

if __name__ == "__main__":
  main()
