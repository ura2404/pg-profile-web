import sys
import re
import json
import psycopg
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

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

# получение данных з бд
def get_data():
  query_params = get_query_params()
  server_id = query_params.get("server_id", "null")

  try:
    with psycopg.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        cur.execute("select * from profile.urx_get_tasks(%s);", (int(server_id),))
        # Получаем результат (строку JSON или сырой словарь)
        raw_result = cur.fetchone()[0]
        # print(raw_result)

        # Если функция возвращает тип JSON/JSONB, psycopg3 автоматически 
        # превратит его в Python-словарь. Если вернулась строка, раскомментируйте:
        # data = json.loads(raw_result)
        data = {
          'server_id': server_id,
          'tasks': raw_result
        }
        return data
  
  except Exception as e:
    print_error(e)

# генерация html
def get_html():
  # расположение папки с шаблонами
  base_dir = Path(__file__).resolve().parent
  templates_dir = base_dir / '../templates'

  try:
    # инициализация загрузчик Jinja2
    file_loader = FileSystemLoader(str(templates_dir))
    # env = Environment(loader=file_loader)
    env = Environment(
        loader=file_loader,
        trim_blocks=True,      # Удаляет первую пустую строку после тега {% %}
        lstrip_blocks=True     # Удаляет пробелы и табы перед тегом {% %} с начала строки
    )

    # # загрузка шаблон
    template = env.get_template('tasks.twig')

    # # подготовка данных
    data = get_data()

    # # рендеринг шаблона полученными данными
    output = template.render(data or {})
    output = re.sub(r'\s+', ' ', output).strip()
    # # print(output)
    return output 
  except Exception as e:
    print_error(e)

if __name__ == "__main__":
  html = get_html()
  print(json.dumps({'status': 1, 'data': html}, ensure_ascii=False, indent=2, default=str))
