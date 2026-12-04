#!/bin/bash

export BSRC=$BASH_SOURCE
export DSRC=$(dirname $BSRC)

MODEL=$1
TEMPLATE=$2

source $MODEL

# -----------------------------------------------------------------------------
# # 1. Заменяем {{ VAR }} на $VAR с помощью sed
# # 2. Подставляем переменные через envsubst
# sed 's/{{\s*\([A-Z0-9_]*\)\s*}}/\$\1/g' $1 |  envsubst

# Читаем шаблон построчно и заменяем {{ ПЕРЕМЕННАЯ }} на её значение из окружения
while IFS= read -r line; do
  while [[ "$line" =~ \{\{\ *([A-Za-z0-9_]+)\ *\}\} ]]; do
    var_name="${BASH_REMATCH[1]}"
    # Берем значение переменной по её имени (косвенная ссылка)
    var_value="${!var_name}" 
    line="${line//"${BASH_REMATCH[0]}"/"$var_value"}"
  done
  echo "$line"
done < $TEMPLATE

# while IFS= read -r line; do
#     while [[ "$line" =~ \{\{\ *([A-Za-z0-9_]+)\ *\}\} ]]; do
#         full_match="${BASH_REMATCH[0]}"
#         var_name="${BASH_REMATCH[1]}"
        
#         if [[ -v "$var_name" ]]; then
#             var_value="${!var_name}"
#             # Исправлено: кавычки закрываются корректно
#             line="${line//"$full_match"/"$var_value"}"
#         else
#             # Защита от бесконечного цикла: временно экранируем плейсхолдер
#             line="${line//"$full_match"/"__SKIP__${var_name}__"}"
#         fi
#     done
#     # Возвращаем пропущенные переменные в исходный вид {{ VAR }}
#     line="${line//__SKIP__/{{}"
#     line="${line//__/\}\}}"
#     echo "$line"
# done < $TEMPLATE
