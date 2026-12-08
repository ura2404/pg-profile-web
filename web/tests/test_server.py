"""Unit-тесты ключевой логики web/server.py.

Запуск из корня проекта: python -m pytest web/tests -q
"""
from __future__ import annotations

import http.client
import json
import sys
import threading
from pathlib import Path

import pytest

WEB_DIR = Path(__file__).resolve().parents[1]
if str(WEB_DIR) not in sys.path:
    sys.path.insert(0, str(WEB_DIR))

import server  # noqa: E402
from server import build_json_error, load_config, parse_env_file, resolve_script  # noqa: E402

AJAX_DIR_PATH = WEB_DIR / "ajax"
if str(AJAX_DIR_PATH) not in sys.path:
    sys.path.insert(0, str(AJAX_DIR_PATH))

import connstrc  # noqa: E402


# ---------------------------------------------------------------------------
# Парсинг env.sh
# ---------------------------------------------------------------------------
@pytest.fixture()
def env_file(tmp_path: Path) -> Path:
    return tmp_path / "env.sh"


def test_parse_env_file_matches_real_env_sh(env_file: Path) -> None:
    """Формат реального env.sh: кавычки, комментарии, #export, дубликаты."""
    env_file.write_text(
        "## Конфигурационный файл.\n"
        "export HOME=\"http://localhost\"\n"
        "export PORT=8080\n"
        "#export DBHOST=10.116.41.208\n"
        "export DBHOST=10.116.61.51\n"
        "export LOCALE_PROVIDER=\"icu\"\n",
        encoding="utf-8",
    )
    assert parse_env_file(env_file) == {
        "HOME": "http://localhost",
        "PORT": "8080",
        "DBHOST": "10.116.61.51",
        "LOCALE_PROVIDER": "icu",
    }


def test_parse_env_file_value_with_spaces(env_file: Path) -> None:
    env_file.write_text('export A="a b c"\n', encoding="utf-8")
    assert parse_env_file(env_file) == {"A": "a b c"}


def test_parse_env_file_comments_ignored(tmp_path: Path) -> None:
    path = tmp_path / "env.sh"
    path.write_text("#export X=1\n# обычный комментарий\nexport X=2\n", encoding="utf-8")
    assert parse_env_file(path) == {"X": "2"}


def test_parse_env_file_missing(tmp_path: Path) -> None:
    with pytest.raises(server.ConfigError):
        parse_env_file(tmp_path / "nope.sh")


def test_load_config_missing_required(env_file: Path) -> None:
    env_file.write_text("export PORT=8080\n", encoding="utf-8")
    with pytest.raises(server.ConfigError, match="DBNAME"):
        load_config(env_file)


# ---------------------------------------------------------------------------
# Защита путей (анти-traversal) и JSON-ошибки
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "name",
    ["", "../cron.py", "..\\cron.py", "/abs/server.py", "a/../../cron.py"],
)
def test_resolve_script_rejects_traversal(name: str) -> None:
    assert resolve_script(server.AJAX_DIR, name) is None


def test_resolve_script_finds_existing() -> None:
    candidates = sorted(server.AJAX_DIR.glob("*.py"))
    assert candidates, "В web/ajax нет ни одного скрипта — тест некорректен"
    name = candidates[0].name
    assert resolve_script(server.AJAX_DIR, name) == (server.AJAX_DIR / name).resolve()
    assert resolve_script(server.AJAX_DIR, "no_such_script_xyz.py") is None


def test_build_json_error_survives_newlines_and_quotes() -> None:
    message = 'line1\nline2 "quoted"'
    assert json.loads(build_json_error(-1, message)) == {"status": -1, "message": message}


# ---------------------------------------------------------------------------
# HTTP-обработчик end-to-end (реальный сервер на эфемерном порту)
# ---------------------------------------------------------------------------
@pytest.fixture()
def live_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    ajax, static, models = tmp_path / "ajax", tmp_path / "res", tmp_path / "models"
    for directory in (ajax, static, models):
        directory.mkdir()
    (ajax / "ping.py").write_text(
        'import json\nprint(json.dumps({"status": 1, "data": "pong"}))\n', encoding="utf-8"
    )
    (static / "app.css").write_text("body { color: red; }", encoding="utf-8")
    (models / "servers.py").write_text('print("<h1>ok</h1>")\n', encoding="utf-8")
    (models / "journal.py").write_text('print("<h1>journal</h1>")\n', encoding="utf-8")

    monkeypatch.setattr(server, "AJAX_DIR", ajax)
    monkeypatch.setattr(server, "MODELS_DIR", models)
    monkeypatch.setattr(server, "STATIC_DIR", static.resolve())

    httpd = server.ThreadingHTTPServer(("127.0.0.1", 0), server.PgProfileHandler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"127.0.0.1:{httpd.server_address[1]}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=5)


def _get(host_port: str, url: str) -> tuple[int, str]:
    host, port = host_port.rsplit(":", 1)
    conn = http.client.HTTPConnection(host, int(port), timeout=15)
    try:
        conn.request("GET", url)
        response = conn.getresponse()
        return response.status, response.read().decode("utf-8")
    finally:
        conn.close()


def test_ajax_script_ok(live_server: str) -> None:
    status, body = _get(live_server, "/ajax/ping")
    assert status == 200
    assert json.loads(body) == {"status": 1, "data": "pong"}


def test_ajax_traversal_blocked(live_server: str) -> None:
    """Критичный кейс: /ajax/../cron.py не должен исполняться."""
    status, body = _get(live_server, "/ajax/../cron.py")
    assert status == 404
    assert json.loads(body)["status"] == -2


def test_ajax_unknown_script_404(live_server: str) -> None:
    status, body = _get(live_server, "/ajax/no_such")
    assert status == 404
    assert json.loads(body)["status"] == -2


def test_static_file_ok(live_server: str) -> None:
    assert _get(live_server, "/app.css") == (200, "body { color: red; }")


def test_static_traversal_blocked(live_server: str) -> None:
    status, _ = _get(live_server, "/res/../../env.sh")
    assert status == 404


def test_html_endpoint_ok(live_server: str) -> None:
    status, body = _get(live_server, "/")
    assert status == 200
    assert body == "<h1>ok</h1>"


def test_unknown_endpoint_404(live_server: str) -> None:
    status, body = _get(live_server, "/nope")
    assert status == 404
    assert json.loads(body)["status"] == -2


def test_options_preflight(live_server: str) -> None:
    host, port = live_server.rsplit(":", 1)
    conn = http.client.HTTPConnection(host, int(port), timeout=15)
    try:
        conn.request("OPTIONS", "/ajax/ping")
        assert conn.getresponse().status == 204
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Пункт 1: web/ajax/connstrc.py — подключение только к хосту/порту из env.sh
# ---------------------------------------------------------------------------
_CONNSTRC_CONFIG = {
    "DBHOST": "127.0.0.1", "DBPORT": "5432",
    "DBNAME": "pg_profile", "DBUSER": "cfg_user", "DBPASS": "cfg_pass",
}


def test_connstrc_parse_connstr() -> None:
    parsed = connstrc.parse_connstr('dbname=db user="u s" password=\'p w\' host=h port=5432')
    assert parsed == {
        "dbname": "db", "user": "u s", "password": "p w", "host": "h", "port": "5432",
    }


def test_connstrc_rejects_foreign_host() -> None:
    connstr, error = connstrc.resolve_connstr(
        "dbname=d user=u password=p host=10.9.9.9 port=5432", _CONNSTRC_CONFIG,
    )
    assert connstr is None
    assert "хост" in error


def test_connstrc_rejects_foreign_port() -> None:
    connstr, error = connstrc.resolve_connstr(
        "dbname=d user=u password=p host=127.0.0.1 port=5433", _CONNSTRC_CONFIG,
    )
    assert connstr is None
    assert "порт" in error


def test_connstrc_forces_configured_endpoint() -> None:
    connstr, error = connstrc.resolve_connstr("dbname=d user=u password=p", _CONNSTRC_CONFIG)
    assert error is None
    assert "host=127.0.0.1" in connstr
    assert "port=5432" in connstr
    assert "connect_timeout=" in connstr
    assert "password=p" in connstr


def test_connstrc_defaults_from_config() -> None:
    connstr, error = connstrc.resolve_connstr("", _CONNSTRC_CONFIG)
    assert error is None
    assert "dbname=pg_profile" in connstr and "user=cfg_user" in connstr


# ---------------------------------------------------------------------------
# Пункт 2: маршрут /journal
# ---------------------------------------------------------------------------
def test_journal_endpoint(live_server: str) -> None:
    status, body = _get(live_server, "/journal")
    assert status == 200
    assert body == "<h1>journal</h1>"


def test_journal_template_renders() -> None:
    from jinja2 import Environment, FileSystemLoader

    env = Environment(loader=FileSystemLoader(str(WEB_DIR / "templates")))
    template = env.get_template("journal.twig")
    output = template.render({
        "server": {"server_id": -1, "server": None},
        "links": {
            "Home": "http://localhost:8080",
            "Серверы": "http://localhost:8080/servers",
            "Снимки": "http://localhost:8080/samples",
            "Журнал": "http://localhost:8080/journal",
        },
        "paging": {"page": 1, "pages": 1, "size": 10, "defsize": 10, "total": 2, "from": 1, "to": 2},
        "data": [
            {"number": 1, "server": "srv1", "tag": "sample", "status": -1,
             "created": "2024-01-01 00:00:00", "info": "boom <b>", "server_id": 1},
            {"number": 2, "server": "srv2", "tag": "task", "status": 1,
             "created": "2024-01-02 00:00:00", "info": None, "server_id": 2},
        ],
    })
    assert "Журнал" in output
    assert "srv1" in output
    assert "boom &lt;b&gt;" in output   # содержимое info экранируется
    assert "Ошибка" in output          # статус -1
    assert "OK" in output              # статус 1
    assert "None" not in output        # info=None не рендерится как строка


# ---------------------------------------------------------------------------
# Пункт 3: cron.py и models/* — без exit(), без опечатки ' status'
# ---------------------------------------------------------------------------
def test_scripts_without_exit_and_status_typo() -> None:
    files = (
        [WEB_DIR / "cron.py"]
        + sorted((WEB_DIR / "models").glob("*.py"))
        + sorted((WEB_DIR / "ajax").glob("*.py"))
    )
    assert files, "Не найдено ни одного проверяемого файла"
    for path in files:
        source = path.read_text(encoding="utf-8")
        assert "exit()" not in source, f"exit() запрещён в {path.name}"
        assert "' status'" not in source, f"Опечатка ' status' в {path.name}"
        assert "not id" not in source, f"Бракованная проверка `not id` в {path.name}"


def test_requirements_txt_pins_core_deps() -> None:
    reqs = (WEB_DIR.parent / "requirements.txt").read_text(encoding="utf-8")
    for dep in ("psycopg", "jinja2", "python-crontab", "pytest"):
        assert dep in reqs


def test_home_script_uses_env_sh() -> None:
    src = (WEB_DIR / "models" / "home.py").read_text(encoding="utf-8")
    assert "env.sh" in src
    assert "password=postgres" not in src
# ---------------------------------------------------------------------------
# Фаза 1 UI-ревизии: защитный разбор /samples, подсветка строк, меню, ESC-реестр
# ---------------------------------------------------------------------------
def _load_model(name: str):
    """Загружает web/models/<name>.py как модуль (без запуска main())."""
    import importlib.util

    path = WEB_DIR / "models" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"awr_model_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_samples_parse_query_guards() -> None:
    samples_model = _load_model("samples")
    assert samples_model.parse_query({}) == (-1, 1, -1)
    assert samples_model.parse_query({"server_id": "", "page": "abc", "size": ""}) == (-1, 1, -1)
    assert samples_model.parse_query({"server_id": "7", "page": "3", "size": "10"}) == (7, 3, 10)
    assert samples_model.parse_query({"page": "0"}) == (-1, 1, -1)
    assert samples_model.parse_query({"page": "-2"}) == (-1, 1, -1)


def test_samples_template_row_highlight() -> None:
    from jinja2 import Environment, FileSystemLoader

    env = Environment(loader=FileSystemLoader(str(WEB_DIR / "templates")))
    template = env.get_template("samples.twig")
    links = {
        "Home": "http://localhost:8080",
        "Серверы": "http://localhost:8080/servers",
        "Снимки": "http://localhost:8080/samples",
        "Журнал": "http://localhost:8080/journal",
    }
    paging = {"page": 1, "pages": 1, "size": 10, "defsize": 10, "total": 2, "from": 1, "to": 2}
    base = {"number": 1, "server": "srv", "sample_id": 10, "created": "<script>x</script>",
            "diff": "( 1 день )", "action": None, "total": 5, "server_id": 3, "ismax": 1,
            "selected": None}

    # Известный baseline → полные классы подсветки
    output = template.render({"server": {"server_id": 3, "server": "srv"}, "links": links,
                              "paging": paging, "data": [{**base, "baseline": "1"}]})
    assert "bg-amber-50" in output and "hover:bg-amber-100" in output
    assert "bg--" not in output

    # Неизвестный baseline (N>7) → нейтральная строка без мусорных классов
    output = template.render({"server": {"server_id": 3, "server": "srv"}, "links": links,
                              "paging": paging, "data": [{**base, "baseline": "99"}]})
    assert "bg--" not in output and "bg-amber-50" not in output

    # created экранируется (фильтр | safe убран)
    assert "&lt;script&gt;" in output


def test_samples_menu_without_group_items() -> None:
    template = (WEB_DIR / "templates" / "samples.twig").read_text(encoding="utf-8")
    assert "urx-group" not in template and "urx-ungroup" not in template
    source = (WEB_DIR / "res" / "samples.js").read_text(encoding="utf-8")
    assert "urx-group" not in source and "urx-ungroup" not in source


def test_esc_registry_removed_in_modal_and_menu() -> None:
    for name in ("modal.js", "menu.js"):
        source = (WEB_DIR / "res" / "lib" / name).read_text(encoding="utf-8")
        assert "delete window.Urx.Esc.remove" not in source, f"{name}: сломано снятие регистрации ESC"
        assert "window.Urx.Esc.remove(id)" in source, f"{name}: нет снятия регистрации ESC"


def test_servers_js_tasks_modal_error_state() -> None:
    source = (WEB_DIR / "res" / "servers.js").read_text(encoding="utf-8")
    assert "console.log(result.message)" not in source, \
        "Модалка «Расписание» при ошибке всё ещё только пишет в console.log"