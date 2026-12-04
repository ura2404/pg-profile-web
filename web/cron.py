# Обноадение crontab
import sys
import re
import json
import psycopg2
from pathlib import Path
from crontab import CronTab
from jinja2 import Environment, FileSystemLoader

def print_error(e):
  print(json.dumps({' status': -1, 'message': f"Ошибка: {e}"}, ensure_ascii=False, indent=2, default=str))
  exit()

def get_config():
  base_dir = Path(__file__).resolve().parent
  with open(base_dir / '../env.sh', "r", encoding="utf-8") as f:
    bash_content = f.read()
  pattern = r"export\s+(\w+)=[\"\']?([^\s\"\']+)[\"\']?"
  config = dict(re.findall(pattern, bash_content))
  return config

def get_connstr():
  config = get_config()
  connstr = f"dbname={config.get('DBNAME')} user={config.get('DBUSER')} password={config.get('DBPASS')} host={config.get('DBHOST')} port={config.get('DBPORT')}"
  return connstr

def get_data():
  # query_params = get_query_params()
  # rules = query_params.get("rules", "null")
  # print(rules) 

  try:
    with psycopg2.connect(get_connstr()) as conn:
      with conn.cursor() as cur:
        cur.execute("SELECT profile.urx_get_tasks();",)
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

def sync_cron():
  config = get_config()
  port=config.get('PORT')

  logs = []
  cron = CronTab(user=True)
  parsed_rules = json.loads(get_data())
  # print(parsed_rules)
  input_comments = {str(port) + '#' + str(rule['server_id']) + '#' + rule['comment'] : rule for rule in parsed_rules if 'comment' in rule}
  # print(input_comments)
  existing_jobs = {job.comment: job for job in cron if job.comment and job.comment.startswith(str(port))}
  # print(existing_jobs)

  try:
    # 1. УДАЛЕНИЕ
    for comment, job in list(existing_jobs.items()):
      if comment not in input_comments:
        cron.remove(job)
        logs.append(f"Удалено: [{comment}]")

    # 2. ДОБАВЛЕНИЕ И ИЗМЕНЕНИЕ
    for rule in parsed_rules:
      server_id, comment, expression, command = rule.get('server_id'), rule.get('comment'), rule.get('expression'), rule.get('command')
      if not comment or not expression or not id:
        continue

      comment = str(port) + '#' + str(server_id) + '#' + comment
    
      if comment in existing_jobs:
        job = existing_jobs[comment]
        changed = False
        if job.command != command:
          job.set_command(command)
          changed = True
        if str(job.slices) != expression:
          job.setall(expression)
          changed = True
        if changed:
          logs.append(f"Изменено: [{comment}]")
      else:
        new_job = cron.new(command=command, comment=comment)
        new_job.setall(expression)
        logs.append(f"Добавлено: [{comment}]")

    cron.write()
    return logs
  
  except Exception as e:
    print_error(e)  

if __name__ == "__main__":
  changes = sync_cron()
    
  # Выводим JSON-ответ (валидный для веб-вызовов)
  # print("Content-Type: application/json\n")
  print(json.dumps({
      "status": 1,
      "message": changes if changes else ["Изменений нет"]
  }, ensure_ascii=False))

