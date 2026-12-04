#!/bin/bash

export BSRC=$BASH_SOURCE
export DSRC=$(dirname $BSRC)

source $DSRC/env.sh
source $DSRC/lib.sh

ACTION=$1

declare -A PARAMS

# Проходим по всем остальным аргументам (GET-параметрам)
for arg in "${@:2}"; do
    # Разделяем строку вида "user=ladmin" на ключ и значение
    if [[ "$arg" =~ ^([^=]+)=(.*)$ ]]; then
        key="${BASH_REMATCH[1]}"
        value="${BASH_REMATCH[2]}"
        # echo "Параметр: Ключ=$key, Значение=$value"

        # Здесь вы можете делать проверки, например:
        # if [ "$key" == "user" ]; then ...
        PARAMS["$key"]="$value"
    fi
done

case "$ACTION" in
    home)
        $DSRC/controller.sh $DSRC/models/home.sh $DSRC/templates/home.twig PARAMS
        ;;

    servers)
        $DSRC/controller.sh $DSRC/models/servers.sh $DSRC/templates/servers.twig PARAMS
        ;;

    samples)
        $DSRC/controller.sh $DSRC/models/samples.sh $DSRC/templates/samples.twig PARAMS
        ;;

    report)
        # echo_report PARAMS
        ;;

    *)
        echo "Unknown action: $ACTION"
        exit 1
        ;;
esac