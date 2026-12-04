from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import os
import subprocess
import mimetypes
import sys
import re
import psycopg2
import json
import subprocess

# Пути к директориям проекта
BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "res"
MODELS_DIR = BASE_DIR / "models"
AJAX_DIR = BASE_DIR / "ajax"

class PgProfileHandler(BaseHTTPRequestHandler):
    def _send_text(self, status_code, text_content, content_type="text/html; charset=utf-8"):
        """Отправка ответов с поддержкой CORS для AJAX."""
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.end_headers()
        self.wfile.write(text_content.encode("utf-8"))

    def _serve_static_file(self, file_path):
        """Безопасная отправка статики."""
        try:
            resolved_path = file_path.resolve()
            if STATIC_DIR not in resolved_path.parents or not resolved_path.is_file():
                self._send_text(404, "<h3>404 Static File Not Found</h3>")
                return

            mime_type, _ = mimetypes.guess_type(str(resolved_path))
            if not mime_type:
                mime_type = "application/octet-stream"

            with open(resolved_path, "rb") as f:
                content = f.read()

            self.send_response(200)
            self.send_header("Content-Type", mime_type)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self._send_text(500, f"<h3>Internal Server Error: {str(e)}</h3>")

    def _execute_python_script(self, target_dir, script_name, query_params):
        """Выполнение Python-скрипта из заданной папки (models или ajax)."""
        script_path = os.path.join(target_dir, script_name)

        if not os.path.exists(script_path):
            # return -1, f'{{"error": "Script not found", "path": "{script_name}"}}'
            return -1, f'{{"status": -2, "message": "Script not found {script_name}"}}'

        cmd = [sys.executable, script_path]
        for key, values in query_params.items():
            for value in values:
                cmd.append(f"{key}={value}")

        try:
            result = subprocess.run(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30 
            )
            if result.returncode != 0:
                stderr_msg = result.stderr.strip().replace('"', '\\"')
                return result.returncode, f'{{"error": "Script error", "details": "{stderr_msg}"}}'
            return 0, result.stdout.strip()
        except subprocess.TimeoutExpired:
            # return -1, '{"error": "Timeout", "message": "Script execution timed out (30s)"}'
            return -1, '{"status": -1, "message": "Timeout, script execution timed out (30s)"}'
        except Exception as e:
            err_msg = str(e).replace('"', '\\"')
            return -1, f'{{"error": "Unexpected error", "details": "{err_msg}"}}'

    def do_OPTIONS(self):
        """Обработка предзапросов CORS preflight."""
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "X-Requested-With, Content-Type")
        self.end_headers()

    def do_GET(self):
        """Маршрутизация GET-запросов."""
        parsed_url = urlparse(self.path)
        clean_path = parsed_url.path
        query_params = parse_qs(parsed_url.query)
        
        # 1. Сначала проверяем AJAX-скрипты (из папки ajax)
        if clean_path.startswith("/ajax/"):
            script_name = clean_path.replace("/ajax/", "", 1).rstrip("/")
            if not script_name.endswith(".py"):
                script_name += ".py"

            exit_code, script_output = self._execute_python_script(AJAX_DIR, script_name, query_params)
            # Если сам файл скрипта не найден, _execute_python_script вернет json с ошибкой
            status_code = 200 if exit_code == 0 else (404 if "Script not found" in script_output else 500)
            self._send_text(status_code, script_output, "application/json; charset=utf-8")
            return

        # 2. Проверяем статику (из папки res) — только если это НЕ ajax и содержит расширение (.css, .js и т.д.)
        has_extension = len(Path(clean_path).suffix) > 0
        if has_extension or clean_path.startswith("/res/"):
            relative_path = clean_path.replace("/res/", "", 1) if clean_path.startswith("/res/") else clean_path.lstrip("/")
            self._serve_static_file(STATIC_DIR / relative_path)
            return

        # 3. Обработка обычных HTML-страниц (из папки models)
        endpoints = {
            "/":        "servers.py",
            "/servers": "servers.py",
            "/samples": "samples.py",
            "/report" : "report.py"
        }

        if clean_path in endpoints:
            script_name = endpoints[clean_path]
            exit_code, script_output = self._execute_python_script(MODELS_DIR, script_name, query_params)
            status_code = 200 if exit_code == 0 else 500
            self._send_text(status_code, script_output, "text/html; charset=utf-8")
        else:
            self._send_text(404, '{"error": "Endpoint Not Found"}', "application/json")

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

def init_db():
  connstr = get_connstr()
  config = get_config()
  port = int(config.get('PORT'))
  data = {
    'connstr': connstr,
    'port': port
  }
  
  try:
    with psycopg2.connect(connstr) as conn:
      with conn.cursor() as cur:
        cur.execute("select * from profile.urx_init_db(%s);", (json.dumps(data),))
  
  except Exception as e:
    print_error(e)

def init_cron():
  result = subprocess.run(
    # [sys.executable, "worker.py", "--arg1", "value"],
    [sys.executable, "cron.py"],
    capture_output=True, # Перехватываем вывод в консоль
    text=True            # Получаем вывод в виде обычной строки, а не байтов
  )

  # print("Вывод скрипта:", result.stdout)
  # if result.stderr:
  #   print("Ошибки:", result.stderr)  

def run():
  init_db()
  init_cron()

  config = get_config()
  port = int(config.get('PORT'))

  if port:
    server_address = ("", port)
    httpd = ThreadingHTTPServer(server_address, PgProfileHandler)
    print(f"Сервер запущен на порту {port}...")

    try:
      httpd.serve_forever()
    except KeyboardInterrupt:
      httpd.server_close()
  else:
    print('Error: порт не определён, проверьте параметр PORT в конфигурационном файле')

if __name__ == "__main__":
  run()
