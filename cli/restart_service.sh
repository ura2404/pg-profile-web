#!/bin/bash

export BSRC=$BASH_SOURCE
export DSRC=$(dirname $BSRC)

# 1. Настройки (измените под себя при необходимости)
SERVICE_NAME="pg-profile-web"
SCRIPT_PATH="$WDIR/server.py"
DESCRIPTION="pg_profile web control"
USERNAME=ura

# 2. Проверка прав (скрипт нужно запускать через sudo)
if [ "$EUID" -ne 0 ]; then
  echo "Пожалуйста, запустите скрипт с правами суперпользователя: sudo $0"
  exit 1
fi

# 2. Перезапуск
echo "Перезапускаю сервис прямо сейчас..."
systemctl restart ${SERVICE_NAME}.service

echo "Готово! Статус вашего нового сервиса:"
systemctl status ${SERVICE_NAME}.service
