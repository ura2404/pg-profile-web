#!/bin/bash

export BSRC=$BASH_SOURCE
export DSRC=$(dirname $BSRC)

source "$DSRC/../../env.sh"
source "$DSRC/../lib.sh"

# -----------------------------------------------------------------------------
echo && params $* || exit
echo && title     || exit
echo && choice    || exit

if [ "$PNEW" == "y" ]; then
  drop_database   || exit
fi
create_database || exit

tmpfile=/var/tmp/awr_settings.sql
echo "\set HOME $HOME" > $tmpfile

# -----------------------------------------------------------------------------
PGPASSWORD=$DBPASS psql $DBCONPARAMS $DBPARAMS \
  -f $DSRC/scripts/create.sql \
  >> $LOG/out.log  2>>$LOG/err.log

[ -f $tmpfile ] && rm -f $tmpfile
