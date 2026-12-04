import sys
import psycopg
import re
import json
from pathlib import Path
from jinja2 import Environment, FileSystemLoader

CONNECT_TIMEOUT = 10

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

# получение параметров из config файла (строки export NAME=value)
def get_config():
  try:
    base_dir = Path(__file__).resolve().parent
    config = {}
    with open(base_dir / '../../env.sh', "r", encoding="utf-8") as f:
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
  except Exception as e:
    print_error(e)

# конструктор строки подключения к БД
def get_connstr():
  config = get_config()
  return (
    f"dbname={config['DBNAME']} user={config['DBUSER']} password={config['DBPASS']} "
    f"host={config['DBHOST']} port={config['DBPORT']} connect_timeout={CONNECT_TIMEOUT}"
  )

def get_template(name):
  # Находим абсолютный путь к папке ../templates относительно текущего файла скрипта
  base_dir = Path(__file__).resolve().parent
  templates_dir = base_dir / '../templates'
  try:
    file_loader = FileSystemLoader(str(templates_dir))
    env = Environment(loader=file_loader)
    return env.get_template(name)
  except Exception as e:
    print_error(e)

# загрузка записей журнала (profile.urx_log) с пагинацией
def get_data():
  query_params = get_query_params()

  try:
    server_id = int(query_params.get("server_id", "-1"))
  except ValueError:
    server_id = -1
  try:
    page = int(query_params.get("page", "1"))
  except ValueError:
    page = 1
  try:
    size = int(query_params.get("size", "-1"))
  except ValueError:
    size = -1

  page = max(page, 1)

  try:
    with psycopg.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        # размер страницы по умолчанию — из profile.urx_config (как в urx_get_*)
        cur.execute("select \"value\"::int from profile.urx_config where name = 'page_size';")
        row = cur.fetchone()
        defsize = row[0] if row and row[0] else 10
        size = defsize if size in (-1, 0) else max(size, 1)

        where = "where l.server_id = %s" if server_id != -1 else ""
        offset = (page - 1) * size

        cur.execute(
          "select l.server_id, "
          "       coalesce(s.server_name, 'id ' || l.server_id) as server_name, "
          "       l.tag, l.status, "
          "       to_char(l.created_at, 'YYYY-MM-DD HH24:MI:SS') as created, "
          "       l.info "
          "from profile.urx_log as l "
          "  left join profile.servers as s using (server_id) "
          + where +
          "order by l.created_at desc, l.server_id desc "
          "limit %s offset %s;",
          (server_id, size, offset) if server_id != -1 else (size, offset),
        )
        rows = cur.fetchall()

        cur.execute(
          "select count(*) from profile.urx_log as l" + where + ";",
          (server_id,) if server_id != -1 else (),
        )
        total = cur.fetchone()[0]

        data = [
          {
            'number'   : offset + idx + 1,
            'server'   : row[1],
            'tag'      : row[2],
            'status'   : row[3],
            'created'  : row[4],
            'info'     : row[5],
            'server_id': row[0],
          }
          for idx, row in enumerate(rows)
        ]

        return {
          'server' : {'server_id': server_id, 'server': rows[0][1] if server_id != -1 and rows else None},
          'paging' : {
            'page'   : page,
            'pages'  : max(1, (total + size - 1) // size),
            'size'   : size,
            'defsize': defsize,
            'total'  : total,
            'from'   : 0 if total == 0 else offset + 1,
            'to'     : min(offset + size, total),
          },
          'data'   : data,
        }

  except Exception as e:
    print_error(e)

def main():
  config = get_config()
  home = f"{config.get('HOME') or 'http://localhost'}:{config.get('PORT') or '8080'}"

  template = get_template('journal.twig')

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