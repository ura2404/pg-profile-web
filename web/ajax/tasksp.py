# import os
import sys
import re
import json
import psycopg2
import subprocess
from urllib.parse import unquote, parse_qs
from crontab import CronTab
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
  rules = query_params.get("rules", "null")
  # print(rules) 

  try:
    with psycopg2.connect(get_connstr()) as conn:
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

# def sync_cron():
#   logs = []
#   cron = CronTab(user=True)
#   parsed_rules = json.loads(get_data())
#   # print(parsed_rules)
#   input_comments = {rule['comment'] + '#' + str(rule['server_id']): rule for rule in parsed_rules if 'comment' in rule}
#   # print(input_comments)
#   existing_jobs = {job.comment: job for job in cron if job.comment}
#   # print(existing_jobs)

#   try:
#     # 1. УДАЛЕНИЕ
#     for comment, job in list(existing_jobs.items()):
#       if comment not in input_comments:
#         cron.remove(job)
#         logs.append(f"Удалено: [{comment}]")

#     # 2. ДОБАВЛЕНИЕ И ИЗМЕНЕНИЕ
#     for rule in parsed_rules:
#       server_id, comment, expression, command = rule.get('server_id'), rule.get('comment'), rule.get('expression'), rule.get('command')
#       if not comment or not expression or not id:
#         continue

#       comment = comment + '#' + str(server_id)
    
#       if comment in existing_jobs:
#         job = existing_jobs[comment]
#         changed = False
#         if job.command != command:
#           job.set_command(command)
#           changed = True
#         if str(job.slices) != expression:
#           job.setall(expression)
#           changed = True
#         if changed:
#           logs.append(f"Изменено: [{comment}]")
#       else:
#         new_job = cron.new(command=command, comment=comment)
#         new_job.setall(expression)
#         logs.append(f"Добавлено: [{comment}]")

#     cron.write()
#     return logs
  
#   except Exception as e:
#     print_error(e)

def sync_cron():
  base_dir = Path(__file__).resolve().parent
  script = base_dir / "../cron.py"
  result = subprocess.run(
    # [sys.executable, "worker.py", "--arg1", "value"],
    [sys.executable, script],
    capture_output=True, # Перехватываем вывод в консоль
    text=True,           # Получаем вывод в виде обычной строки, а не байтов
    encoding="utf-8"     # Явно задаем кодировку для корректной работы с кириллицей
  )

  print(result.stdout)

  # Проверяем, что скрипт завершился без системных ошибок (код 0)
  # if result.returncode == 0:
  #     try:
  #         # Преобразуем строку из stdout в словарь Python
  #         response_data = json.loads(result.stdout.strip())
  #         print("Статус:", response_data["status"])
  #         print("Обработано:", response_data["message"])
  #     except json.JSONDecodeError as e:
  #         print("Ошибка парсинга JSON:", e)
  #         print("Сырой вывод скрипта:", result.stdout)
  # else:
  #     print(f"Скрипт упал с кодом {result.returncode}")
  #     print("Текст ошибки:", result.stderr)

  # print("Вывод скрипта:", result.stdout)
  # if result.stderr:
  #   print("Ошибки:", result.stderr)
  #    
  # print json.load(result.stdout.strip())
  # print(result.stdout.strip())

if __name__ == "__main__":
  get_data() 
  sync_cron() 
#  changes = sync_cron()
    
  # Выводим JSON-ответ (валидный для веб-вызовов)
  # print("Content-Type: application/json\n")
#  print(json.dumps({
#      "status": 1,
#      "message": changes if changes else ["Изменений нет"]
#  }, ensure_ascii=False))
