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

def get_data():
  query_params = get_query_params()
  # Извлекаем параметр 'page', если его нет или это не число — берем дефолтный 1
  raw_page = query_params.get("page", "1")
  try:
    page = int(raw_page)
  except ValueError:
    page = 1 
  size = query_params.get("size", "-1")

  
  try:
    with psycopg.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT profile.urx_get_servers(%s,%s);", (int(page), int(size)))
        result = cur.fetchone()[0]
        # Если вернулась строка
        # data = json.loads(raw_result)
        #
        # data = json.dumps(result, ensure_ascii=False, indent=2, default=str)
        # Если вернулся json
        data = result        
        # if isinstance(result, tuple):
        #     data = result[0]
        # else:
        #     data = result
        return data

  except Exception as e:
    print_error(e)

def main():
  # query_params = get_query_params()

  # raw_page = query_params.get("page", "1")
  # try:
  #   page = int(raw_page)
  # except ValueError:
  #   page = 1    

  config = get_config()
  home = f"{config.get('HOME') or 'http://localhost'}:{config.get('PORT') or '8080'}"

  template = get_template('servers.twig')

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

  return data

if __name__ == "__main__":
  main()
