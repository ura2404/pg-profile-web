#!/bin/bash

export BSRC=$BASH_SOURCE
export DSRC=$(dirname $BSRC)

source $DSRC/../env.sh

WDIR=$(realpath $DSRC/../web)

# 1. Настройки (измените под себя при необходимости)
SERVICE_NAME="pg-profile-web"
SCRIPT_PATH="$WDIR/server.py"
DESCRIPTION="pg_profile web control"

# 2. Проверка прав (скрипт нужно запускать через sudo)
if [ "$EUID" -ne 0 ]; then
  echo "Пожалуйста, запустите скрипт с правами суперпользователя: sudo $0"
  exit 1
fi

# 3. Проверка существования пользователя
if ! id "$USER" &>/dev/null; then
    echo "Ошибка: Пользователь $USER не найден в системе."
    exit 1
fi

# 4. Проверка наличия целевого скрипта
if [ ! -f "$SCRIPT_PATH" ]; then
  echo "Внимание: Файл $SCRIPT_PATH не найден. Создаю пустой шаблон..."
  echo -e '#!/bin/bash\nwhile true; do echo "Сервис работает: $(date)"; sleep 60; done' > "$SCRIPT_PATH"
fi

# 5. Делаем целевой скрипт исполняемым
chmod +x "$SCRIPT_PATH"

# 6. Создание файла автозапуска (.service)
echo "Создаю файл сервиса /etc/systemd/system/${SERVICE_NAME}.service..."
cat <<EOF > /etc/systemd/system/${SERVICE_NAME}.service
[Unit]
Description=${DESCRIPTION}
After=network.target

[Service]
Type=simple
# Пользователь, от имени которого будет запускаться скрипт
User=${USER}
# Рабочая директория (откуда запускается скрипт)
WorkingDirectory=${WDIR}
# Команда для запуска скрипта (укажите ваш точный путь к python и скрипту)
ExecStart=/usr/bin/python3 ${SCRIPT_PATH}
# Перезапуск сервиса, если он упадет
Restart=on-failure
RestartSec=5s
# Перенаправление стандартного вывода в системный лог journald
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# 7. Активация и запуск в системе
echo "Перезапускаю systemd демона..."
systemctl daemon-reload

echo "Включаю автозагрузку сервиса при старте системы..."
systemctl enable ${SERVICE_NAME}.service

echo "Запускаю сервис прямо сейчас..."
systemctl start ${SERVICE_NAME}.service

echo "Готово! Статус вашего нового сервиса:"
systemctl status ${SERVICE_NAME}.service
