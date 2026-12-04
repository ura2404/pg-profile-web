#!/bin/bash

export BSRC=$BASH_SOURCE
export DSRC=$(dirname $BSRC)

source "$DSRC/../../env.sh"
source "$DSRC/../../lib.sh"

# -----------------------------------------------------------------------------
DBNAME=case_0101

echo && params $* || exit
echo && title     || exit
echo && choice    || exit

if [ "$PNEW" == "y" ]; then
  drop_database   || exit
  create_database || exit
fi

# -----------------------------------------------------------------------------
PGPASSWORD=$DBPASS psql $DBCONPARAMS $DBPARAMS \
  -f $DSRC/scripts/create.sql \
  >> $LOG/out.log  2>>$LOG/err.log

make_snapshot

sleep 5

make_snapshot

# -----------------------------------------------------------------------------
make_base_report '10.116.41.199' 1 2 $DSRC/log/report-12.html
make_base_report '10.116.41.199-all' 1 2 $DSRC/log/report-12-all.html

server='10.116.41.199'
from=1
to=2
file=$DSRC/log/report.html
PGPASSWORD=$DBPASS psql $DBCONPARAMS $DBPARAMS -Aqtc "SELECT profile.get_report(
    '$server', 
    $from, 
    $to, 
    NULL, 
    false, 
    ARRAY['EDOdb-41-195', 'EDOdb-41-195-cifw', 'EDOdb-41-69', 'EDOdb-41-69-ci', 'efrosci'  ]
)" -o $file >> $LOG/log.txt  2>> $LOG/log.txt
