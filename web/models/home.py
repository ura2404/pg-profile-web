from pathlib import Path
import psycopg2
from jinja2 import Environment, FileSystemLoader

# 1. Находим абсолютный путь к папке ../templates относительно текущего файла скрипта
base_dir = Path(__file__).resolve().parent
templates_dir = base_dir / '../templates'

# 2. Инициализируем загрузчик Jinja2
file_loader = FileSystemLoader(str(templates_dir))
env = Environment(loader=file_loader)

# Загружаем шаблон из этой папки
template = env.get_template('home.twig')

# 3. Подключение к PostgreSQL и вызов функции
# Укажите свои параметры подключения в строке connection string
conn_info = "dbname=pg_profile user=postgres password=postgres host=10.116.41.208 port=54321"

try:
    with psycopg2.connect(conn_info) as conn:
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
    print(f"Ошибка при работе с базой данных или шаблоном: {e}")
