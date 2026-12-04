#!/bin/bash

## Замена в скриптах питона 
 # объявления и вызова psycopg на psycopg2
 # Актуально для старых версия astralinuх

find ../web -type f -name "*.py" -exec sed -i 's/\bpsycopg\b/psycopg2/g' {} +
# find цуи -type f -name "*.py" -exec perl -i -pe 's/\bpsycopg(?!2)\b/psycopg2/g' {} +

