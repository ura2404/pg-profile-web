## ----------------------------------------------------------------------------
export HELP_HEAD=(
  ' # run.sh             - скрипт выполняется с параметрами, описанными в файле env.sh;'
  ' # run.sh /параметры/ - скрипт выполняется с указанными параметрами, если не указан необходимый параметр,'
  '                           то его значение читается из файла env.sh.'
)

## ----------------------------------------------------------------------------
export HELP_ITEMS=(
  ' -h|--host   - ip или hostname сервера БД;'
  ' -p|--port   - порт сервера БД;'
  ' -U|--user   - имя пользователя БД с правами, достаточными для создания БД;'
  ' -P|--pass   - пароль пользователя БД с правами, достаточными для создания БД;'
  ' -d|--dbname - имя БД;'
  ' -y|--yes    - на все вопросы отвечать "уеs";'
  ' -m|--mute   - тихий режим;'
  ' --new       - пересоздание БД;'
  ' '
  ' Параметры для pgbench'
  ' -bench-T - время проведения теста в секундах;'
  ' -bench-c - количество имитируемых клиентов (параллельных сессий);'
  ' -bench-j - количество рабочих потоков pgbench (обычно выставляется по числу ядер процессора);'
)

## ----------------------------------------------------------------------------
export PYES=n
export PMUTE=n
export PNEW=n

## ----------------------------------------------------------------------------
 # Функция common_ts
 # Формирование timestamp.
 #
 # @param $1 0|1 - вид 
 #    0 - 2025-01-01 12:00:00 (default)
 #    1 - 2025-01-01_12-00-00
 #
function ts {
  ( [ -z $1 ] || [ $1 -eq 0 ] ) && echo $(date +'%Y-%m-%d %H:%M:%S') || echo $(date +'%Y-%m-%d_%H-%M-%S')
}

## ----------------------------------------------------------------------------
 # Функция common_delimiter
 # Вывод разделителя последовательности (-)
 #
 # @param $1 - кол-во символов
 # @param $2 - символ разделителя, по умолчанию '-'
 #
function delimiter {
  [ -z $1 ] && n=80  || n=$1
  [ -z $2 ] && d='-' || d=$2
  head -c $n < /dev/zero | tr '\0' $d
  echo
}

## ----------------------------------------------------------------------------
 # Функция title
 #
function title {
  # -----------------------------------
  # параметры соединения
  export DBCONPARAMS="-h $DBHOST -p $DBPORT -U $DBUSER -d $DBNAME"

  # -----------------------------------
  # очистка папки log
  [ -d $DSRC/log ] && rm -dr $DSRC/log
  mkdir -p $DSRC/log

  # [ -d $DSRC/out ] && rm -dr $DSRC/out
  mkdir -p $DSRC/out

  export LOG=$DSRC/log
  export OUT=$DSRC/out

  # -----------------------------------
  [ "$PMUTE" == "y" ] && return 0

  sed '/----/,$d' $DSRC/README.md
  echo

  echo "Параметры подключения:"
  echo "- HOST = $DBHOST"
  echo "- PORT = $DBPORT"
  echo "- NAME = $DBNAME"
  echo "- USER = $DBUSER"

  if [ ! -z $PBENCH_T ]; then
    echo && echo 'pgbench параметры:'
    [ -z $PBENCH_T ] || echo "- T = $PBENCH_T"
    [ -z $PBENCH_c ] || echo "- c = $PBENCH_c"
    [ -z $PBENCH_j ] || echo "- j = $PBENCH_j"

  fi

  return 0
}

## ----------------------------------------------------------------------------
 # Функция ok
 #
function ok {
  [ "$PMUTE" == "y" ] && return 0
  echo && echo 'OK'

  return 0
}

## ----------------------------------------------------------------------------
 # Функция error
 #
function error {
  [ "$PMUTE" == "y" ] && return 0
  echo && echo 'Обработка прервана'

  return 0
}

## ----------------------------------------------------------------------------
 # Функция choice
 # Вывод текста в консоль и обработка ответа
 # ----------------------------------------------------------------------------
function choice {
  ( [ "$PMUTE" == "y" ] || [ "$PYES" == "y" ] ) && return 0

  [ -z $1 ] && t=10 || t=$1
 
  echo
  read -t $t -r -p "Продолжать ? (y/n) " response
  echo
  if [[ "$response" =~ ^([yY][eE][sS]|[yY])$ ]]; then 
    return 0
  else
    return 1
  fi

  return 2
}

## ----------------------------------------------------------------------------
 # Функция cont
 #
function cont {
  [ "$PMUTE" == "y" ] && return 0
  [ -z $1 ] && n=10  || n=$1
  # echo
  read -t $n -r -p 'Нажмите любую клавишу для продолжения...'
  echo

  return 0
}

## ----------------------------------------------------------------------------
 # Функция show_help
 # Вывод блока информации по ключу --help
 # Используются $HELP_HEAD и $HELP_ITEMS
 # ----------------------------------------------------------------------------
function show_help {
  local errors=0
  (
    # echo                                  &&
    # echo $MSG_HELLO                       &&
    # echo                                  &&
    # echo $MSG_USSAGE                      &&
    show_help_params "${HELP_HEAD[@]}"  &&
    echo                                &&
    # echo $MSG_PARAMETERS                  &&
    show_help_params "${HELP_ITEMS[@]}" #&&
    # echo                                  &&
    # echo $MSG_SEE_README                  &&
    # echo
  ) || errors=1
  [ $errors -ne 0 ] && return 1

  return 0
}

## ----------------------------------------------------------------------------
 # Функция common_help_params
 # Построчный вывод содержимого текстового массива
 #
 # @param $1 - текстовый массив
 #
function show_help_params {
  items=("$@")

  lh=${#items[@]} 
  for (( ih=0; ih<$lh; ih++ )); do
    echo "${items[ih]}"
  done

  return 0
}

## ----------------------------------------------------------------------------
 # Функция params
 # Обработка параметров командной строки
 # Подготовка параметров подключения
 # ----------------------------------------------------------------------------
function params {
  POSITIONAL_ARGS=()
  while [[ $# -gt 0 ]]; do
    case $1 in
      -h|--host)
        export DBHOST="$2"
        shift # past argument
        shift # past value
      ;;

      -p|--port)
        export DBPORT="$2"
        shift # past argument
        shift # past value
      ;;

      -U|--user)
        export DBUSER="$2"
        shift # past argument
        shift # past value
      ;;

      -P|--pass)
        export DBPASS="$2"
        shift # past argument
        shift # past value
      ;;

      -d|--dbname)
        export DBNAME="$2"
        shift # past argument
        shift # past value
      ;;

      -y|--yes)
        export PYES=y
        shift # past argument
      ;;       

      -m|--mute)
        export PMUTE=y
        export PYES=y
        shift # past argument
      ;;

      --new)
        export PNEW=y
        shift # past argument
      ;;

      --help)
        show_help
        exit 0
      ;;

      --bench-T)
        export PBENCH_T="$2"
        shift # past argument
        shift # past value
      ;;

      --bench-c)
        export PBENCH_c="$2"
        shift # past argument
        shift # past value
      ;;

      --bench-j)
        export PBENCH_j="$2"
        shift # past argument
        shift # past value
      ;;

      -*|--*)
        echo && echo "Ошибка: неверный параметр $1"
        exit 1
      ;;

      *)
        POSITIONAL_ARGS+=("$1") # save positional arg
        shift # past argument
      ;;
    esac
  done

  return 0
}

## ----------------------------------------------------------------------------
 # Функция create_database
 # Создание БД
 #
function create_database {
  if [ "$PNEW" == "y" ]; then
    drop_database || exit
  fi

  [ "$MUTE" == "n" ] && echo "Создание БД $DBNAME" | tee -a $LOG/log.txt

  if [ "$LOCALE_PROVIDER" == "icu" ]; then
    psql -d "host=$DBHOST port=$DBPORT user=$DBUSER password=$DBPASS dbname=postgres" \
      -c "set client_min_messages = error" \
      -c "create database $DBNAME with template = template0 tablespace = pg_default encoding 'UTF8' locale_provider icu icu_locale 'ru'" \
      -c "alter database $DBNAME set search_path=$SEARCH_PATH" >> $LOG/log.txt  2>&1
    [ $? -ne 0 ] && return 1
  
  else 
    psql -d "host=$DBHOST port=$DBPORT user=$DBUSER password=$DBPASS dbname=postgres" \
      -c "set client_min_messages = error" \
      -c "create database $DBNAME with template = template0 tablespace = pg_default" \
      -c "alter database $DBNAME set search_path=$SEARCH_PATH" >> $LOG/log.txt  2>&1
    [ $? -ne 0 ] && return 1
  fi

  return 0
}

## ----------------------------------------------------------------------------
 # Функция create_database
 # Удаление БД
 #
function drop_database {
  mkdir -p $DSRC/tmp
  file="$DSRC/tmp/terminate.sql"

  echo "do \$\$ begin"                                               > $file
  echo "perform pg_terminate_backend(pid) from pg_stat_activity"    >> $file
  echo "where client_addr is not null and datname = '$DBNAME' "     >> $file
  echo "and pid != pg_backend_pid();"                               >> $file
  echo "end \$\$;"                                                  >> $file

  [ "$MUTE" == "n" ] && echo "Удаление БД $DBNAME" | tee -a $LOG/log.txt

  psql -d "host=$DBHOST port=$DBPORT user=$DBUSER password=$DBPASS dbname=postgres" -f $file >> $LOG/log.txt 2>&1
  [ $? -ne 0 ] && return 1

  psql -d "host=$DBHOST port=$DBPORT user=$DBUSER password=$DBPASS dbname=postgres" -c "drop database if exists $DBNAME" >> $LOG/log.txt 2>&1
  [ $? -ne 0 ] && return 1

  rm -dr $DSRC/tmp/

  return 0
}

## ----------------------------------------------------------------------------
 # Функция is_server_exists
 #
function is_server_exists {
  PGCONNECT_TIMEOUT=$SERVER_WAIT PGPASSWORD=$PASS psql -U "$DBUSER" -h "$DBHOST" -p "$DBPORT" -d postgres -tAc "\q" >> $LOG/log.txt 2>> $LOG/log.txt
  [ $? -ne 0 ] && echo "Сервер $DBHOST не доступен" | tee -a $LOG/log.txt && return 1

  return 0
}

## ----------------------------------------------------------------------------
 # Функция is_database_exists
 #
function is_database_exists {
  do_server_exists || return 1
  EXISTS=$(PGPASSWORD=$PASS psql -U "$DBUSER" -h "$DBHOST" -p "$DBPORT" -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DBNAME';" >> $LOG/log.txt 2>> $LOG/log.txt)
  [[ "$EXISTS" != "1" ]] && echo "БД $DNAME не существует" | tee -a /log.txt && return 1
  return 0
}

## ----------------------------------------------------------------------------
 # Функция make_snapshot
 #
function make_snapshot {
  [ "$MUTE" == "n" ] && echo "Создание снимка" | tee -a $LOG/log.txt
  PGPASSWORD=$DBPASS psql $DBCONPARAMS $DBPARAMS -Aqtc "select profile.take_sample()" >> $LOG/log.txt  2>> $LOG/log.txt
}

## ----------------------------------------------------------------------------
 # Функция make_report
 #
function make_report {
  from=$1
  to=$2
  file=$3
  [ "$MUTE" == "n" ] && echo "Создание отчета ($1-$2)" | tee -a $LOG/log.txt
  PGPASSWORD=$DBPASS psql $DBCONPARAMS $DBPARAMS -Aqtc "select profile.get_report($from, $to)" -o $file >> $LOG/log.txt  2>> $LOG/log.txt
}

## ----------------------------------------------------------------------------
 # Функция make_report
 #
function make_base_report {
  dbname=$1
  from=$2
  to=$3
  file=$4
  [ "$MUTE" == "n" ] && echo "Создание отчета ($2-$3)" | tee -a $LOG/log.txt
  echo "select profile.get_report('$dbname', $from, $to)"
  PGPASSWORD=$DBPASS psql $DBCONPARAMS $DBPARAMS -Aqtc "select profile.get_report('$dbname', $from, $to)" -o $file >> $LOG/log.txt  2>> $LOG/log.txt
}