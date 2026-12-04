set client_min_messages = error;
set client_encoding to 'UTF8';

-- ------------------------------------
set search_path to public;
create extension if not exists dblink; -- schema public;
create extension if not exists pg_stat_statements; -- schema public;

CREATE SCHEMA if not exists profile;
CREATE EXTENSION if not exists pg_profile schema profile;

-- CREATE EXTENSION IF NOT EXISTS pg_stat_kcache;

select profile.disable_server('local');

-- select profile.create_server('10.116.41.199', 'host=10.116.41.199 port=5432 dbname=EDOdb-41-195-ci user=postgres password=postgres');
select profile.create_server('10.116.41.199', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
select profile.set_server_db_exclude('10.116.41.199', array[
  'EDOdb-41-195',
  -- 'EDOdb-41-195-ci',
  'EDOdb-41-195-cifw',
  'EDOdb-41-69',
  'EDOdb-41-69-ci',
  'efrosci',
  -- 'postgres'  
]);


select profile.create_server('10.116.41.199-all', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
