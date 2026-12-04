import re
import sys
from pathlib import Path
import psycopg
from jinja2 import Environment, FileSystemLoader

def parse_env_file(path):
    """Читает строки `export NAME=value` из env.sh; при дубликатах побеждает последнее."""
    config = {}
    with open(path, "r", encoding="utf-8") as f:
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

# 1. Находим абсолютный путь к папке ../templates относительно текущего файла скрипта
base_dir = Path(__file__).resolve().parent
templates_dir = base_dir / '../templates'

# 2. Инициализируем загрузчик Jinja2
file_loader = FileSystemLoader(str(templates_dir))
env = Environment(loader=file_loader)

# Загружаем шаблон из этой папки
template = env.get_template('home.twig')

# 3. Подключение к PostgreSQL и вызов функции
# Параметры подключения — из env.sh (без хардкода учётных данных)
def get_connstr():
    config = parse_env_file(Path(__file__).resolve().parent / '../../env.sh')
    return (
        f"dbname={config['DBNAME']} user={config['DBUSER']} password={config['DBPASS']} "
        f"host={config['DBHOST']} port={config['DBPORT']} connect_timeout=10"
    )

try:
    with psycopg.connect(get_connstr()) as conn:
        with conn.cursor() as cur:
            # Вызываем встроенную функцию Postgres. 
            # Передаем аргумент (например, ID пользователя = 42)
            cur.execute("SELECT profile.urx_get_home();", ())
            
            # Получаем результат (строку JSON или сырой словарь)
            data = cur.fetchone()[0]

    # 3. Рендеринг шаблона полученными данными
    output = template.render(data)
    print(output)

except Exception as e:
    # Детали — только в stderr, код выхода — 1
    print(f"Ошибка при работе с базой данных или шаблоном: {e}", file=sys.stderr)
    sys.exit(1)
