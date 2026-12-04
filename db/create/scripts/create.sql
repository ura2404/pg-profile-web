set client_min_messages = error;
set client_encoding to 'UTF8';

-- ----------------------------------------------------------------------------
set search_path to public;
create extension if not exists dblink; -- schema public;
create extension if not exists pg_stat_statements; -- schema public;

CREATE SCHEMA if not exists profile;
CREATE EXTENSION if not exists pg_profile schema profile;

-- CREATE EXTENSION IF NOT EXISTS pg_stat_kcache;

select profile.disable_server('local');

-- select profile.create_server('10.116.41.199', 'host=10.116.41.199 port=5432 dbname=EDOdb-41-195-ci user=postgres password=postgres');

-- select profile.create_server('10.116.41.199', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-1', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-2', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-3', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-4', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-5', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-6', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-7', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-8', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-9', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-10', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-11', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');
-- select profile.create_server('10.116.41.199-12', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');

-- select profile.set_server_db_exclude('10.116.41.199', array[
--   'EDOdb-41-195',
--   -- 'EDOdb-41-195-ci',
--   'EDOdb-41-195-cifw',
--   'EDOdb-41-69',
--   'EDOdb-41-69-ci',
--   'efrosci',
--   -- 'postgres'  
-- ]);


-- select profile.create_server('10.116.41.199-all', 'host=10.116.41.199 port=5432 dbname=postgres user=postgres password=postgres');

\i /var/tmp/awr_settings.sql

-- ----------------------------------------------------------------------------
-- drop table if exists profile.urx_config;
create table if not exists profile.urx_config(
   name        text    not null primary key
  ,value       text    not null
  ,is_manual   boolean default null
  ,description text
);
do $$ begin alter table profile.urx_config add column is_manual boolean default null;  exception when sqlstate '42701' then null; end $$;

-- ----------------------------------------------------------------------------
-- Уровни логирования:
--   0 - NULL    - логирования нет
--   1 - ERROR   - ошибки
--   2 - INFO    - общая информация
--   3 - DETAILS - подробная информация
--   4 - DEBUG   - отладочная информация
insert into profile.urx_config(name, value, description, is_manual) values
   ('connstr'   , 'default', 'строка подключения к БД pg_profile', null)
  ,('page_size' , '10'     , 'кол-во строк страницы пагинации'   , true)
  ,('sample_age', '30'     , 'срок хранения снимков, дни'        , true)
  ,('log_level' , '1'      , 'уровень логирования событий:
- 0 - NULL    - логирования нет
- 1 - ERROR   - ошибки
- 2 - INFO    - общая информация
- 3 - DETAILS - подробная информация
- 4 - DEBUG   - отладочная информация'                           , true)
on conflict (name) do nothing; --update
-- on conflict (name) do update
-- set value       = excluded.value
--    ,description = excluded.description;

-- ----------------------------------------------------------------------------
-- drop table if exists profile.urx_log;
create table if not exists profile.urx_log(
   log_level  int         not null
  ,server_id  int         not null
  ,tag        text        not null
  ,status     int         not null
  ,created_at timestamptz not null default now()
  ,info       text
  ,resolved   boolean              default null
);
-- do $$ begin alter table if exists profile.urx_log add constraint "urx_log_server_id_fkey" foreign key (server_id) references profile.servers(server_id) on delete cascade; exception when sqlstate '42710' then null; end $$;

do $$ begin alter table profile.urx_log add column resolved boolean default null;  exception when sqlstate '42701' then null; end $$;

-- ----------------------------------------------------------------------------
-- drop table if exists profile.urx_samples_dbs;
create table if not exists profile.urx_samples_dbs(
   server_id int
  ,sample_id int
  ,dbs       text[]
  ,primary key(server_id, sample_id)
);
create index if not exists idx_urx_samples_dbs_server_id on profile.urx_samples_dbs (server_id);

do $$ begin alter table if exists profile.urx_samples_dbs add constraint "urx_samples_dbs_server_id_fkey" foreign key (server_id) references profile.servers(server_id) on delete cascade; exception when sqlstate '42710' then null; end $$;
do $$ begin alter table if exists profile.urx_samples_dbs add constraint "urx_samples_dbs_sample_id_fkey" foreign key (server_id, sample_id) references profile.samples(server_id, sample_id) on delete cascade; exception when sqlstate '42710' then null; end $$;

-- ----------------------------------------------------------------------------
do $$ begin
  insert into profile.urx_samples_dbs(server_id, sample_id, dbs)
  with _dbs as (
    select srv.server_id, array(  
      select db.datname
      from public.dblink(srv.connstr, 'select datname from pg_database where not datistemplate') as db(datname name)
      order by db.datname
    ) as dbs
    from profile.servers as srv
  )
  select smp.server_id, smp.sample_id, dbs.dbs
  from profile.samples as smp
    left join _dbs as dbs using(server_id)
  on conflict(server_id, sample_id) do nothing;

  exception when others then null;
end $$;

-- ----------------------------------------------------------------------------
-- drop table if exists profile.urx_tasks;
create table if not exists profile.urx_tasks(
  --  id         int  generated always as identity (start with 1 increment by 1) primary key
   server_id  int  not null
  ,expression text not null
  ,command    text not null
  ,comment    text not null
  ,primary key(server_id, comment)
);
do $$ begin alter table if exists profile.urx_tasks add constraint "urx_tasks_server_id_fkey" foreign key (server_id) references profile.servers(server_id) on delete cascade; exception when sqlstate '42710' then null; end $$;

-- ----------------------------------------------------------------------------
-- обновление connstr в urx_setup
-- обновление command в urx_tasks
drop function if exists profile.urx_init_db;
create or replace function profile.urx_init_db(
  pData text
)
returns void
language plpgsql security definer
as $function$
declare
  lConnstr text;
begin
  lConnstr = pData::json->>'connstr';

  update profile.urx_config set "value" = pData::json->>'connstr' where "name" = 'connstr';

  update profile.urx_tasks as t
  set command = foo.command
  from (
    select 
       server_id
      ,format(concat('psql -d %L -c "select profile.urx_take_sample(%s)"'), lConnstr, server_id) as command
    from profile.urx_tasks
  ) as foo
  where t.server_id = foo.server_id;
end $function$;

-- ----------------------------------------------------------------------------
drop function if exists profile.urx_log;
create or replace function profile.urx_log(
   pLogLevel int
  ,pServerId int
  ,pTag      text
  ,pStatus   int
  ,pInfo     text
)
returns void
language plpgsql security definer
as $function$
declare
  lLogLevel int;
begin
  select value::int into lLogLevel from profile.urx_config where name='log_level';

  if pLogLevel <= lLogLevel then
    insert into profile.urx_log(log_level, server_id, tag, status, info)
    select pLogLevel, pServerId, pTag, pStatus, pInfo;
  end if;
end $function$;

-- ----------------------------------------------------------------------------
drop function if exists profile.urx_get_tasks;
create or replace function profile.urx_get_tasks(
  pServerId int default null
)
returns json
language plpgsql security definer
as $function$
declare
  lResult json;
begin
  select jsonb_agg(to_jsonb(tasks)) into lResult
  from profile.urx_tasks as tasks
  where pServerId is null or server_id = pServerId;

  -- select jsonb_agg(
  --   jsonb_build_object(
  --     'server_id',  t.server_id,
  --     'expression', t.expression,
  --     'comment',    t.comment,
  --     'command',    t.command
  --   )
  -- ) into lResult
  -- from profile.urx_tasks AS t
  -- where pServerId is null or t.server_id = pServerId;

  return coalesce(lResult,'[]'::json);
end $function$;

-- ----------------------------------------------------------------------------
-- сохранение заданий, в параметре pTasks нужно передать весь пакет заданий для каждого сервера
drop function if exists profile.urx_put_tasks;
create or replace function profile.urx_put_tasks(
  pData text
)
returns json
language plpgsql security definer
as $function$
declare
  lServerId int;
  lServer   text;
  lTasks    json;
begin
  -- raise exception '%', pData;

  for lServerId, lTasks in ( 
    select (elm->>'server_id')::int, elm->'tasks'
    from json_array_elements(pData::json) as elm        
  )
  loop
    with _data as(
      select trim(expression) as expression, trim(comment) as comment
      from json_to_recordset(lTasks) as x(expression text, comment text)
      -- where json_array_length(lTasks) != 0
    ),
    _pre as (
      select lServerId as server_id, d.expression, d.comment, format(concat('psql -d %L -c "select profile.urx_take_sample(%s)"'), c.value, lServerId) as command
      from _data as d
        join profile.urx_config as c on c.name = 'connstr'
      where d.expression is not null and d.comment is not null
    ),
    _delete as (
      delete from profile.urx_tasks
      where comment not in (select coalesce(comment,'-1') from _data)
        and server_id = lServerId
    )
    insert into profile.urx_tasks(server_id, expression, command, comment)
    select server_id, expression, command, comment from _pre
    on conflict(server_id, comment) do update set
       expression = excluded.expression
      ,command = excluded.command;

    select server_name into lServer from profile.servers where server_id = lServerId;
    perform profile.urx_log(2, coalesce(lServerId, -1), 'put_task', 1, lServer);
  end loop;




  -- lServerId = pData::json->>'server_id';
  -- lTasks = pData::json->'tasks';


  -- for lServerId, lTasks in (
  --   select (elem->>'server_id')::int, json_agg(elem)::json
  --   from json_array_elements(pTasks::json) AS elem
  --   group by elem->>'server_id'
  -- )
  -- loop
  --   with _data as(
  --     select server_id, expression, comment
  --     from json_to_recordset(lTasks::json) as x(server_id int, expression text, comment text)
  --   ),
  --   _pre as (
  --     select d.server_id, d.expression, d.comment, format(concat('psql -d %L -c "select profile.urx_take_sample(%s)"'), c.value, d.server_id) as command
  --     from _data as d
  --       join profile.urx_config as c on c.name = 'connstr'
  --     where d.expression is not null and d.comment is not null
  --   ),
  --   _delete as (
  --     delete from profile.urx_tasks
  --     where comment not in (select coalesce(comment,'-1') from _data)
  --       and server_id = lServerId
  --   )
  --   insert into profile.urx_tasks(server_id, expression, command, comment)
  --   select server_id, expression, command, comment from _pre
  --   on conflict(server_id, comment) do update set
  --      expression = excluded.expression
  --     ,command = excluded.command;
  -- end loop;

  return profile.urx_get_tasks();
end $function$;

-- ----------------------------------------------------------------------------
drop function if exists profile.urx_get_servers;
create or replace function profile.urx_get_servers(
   pPage int default 1
  ,pSize int default -1
)
returns json
language plpgsql security definer
as $function$
declare
  lResult   json;
  lServers  json;
  lTotal    int;
  lFrom     int;
  lTo       int;
  lMaxPage  int;
  lDefSize  int;
  lSize     int;
  lProblems int;
begin 
  select "value"::int into lDefSize from profile.urx_config where "name" = 'page_size';
  lSize = coalesce(nullif(pSize, -1), lDefSize, 10);
  lFrom = (greatest(pPage, 1) - 1) * lSize;
  lTo = lFrom + lSize;

  select 
    json_agg(
      json_build_object(
        'number'   , t.rn,
        'server'   , t.server_name,
        'created'  , t.server_created,
        'status'   , case when t.problems > 0 then 2
                          else case when t.enabled is true then 1 
                                    when t.enabled = false then 0
                                    else 0
                               end
                     end,

        -- 'status'   , case when t.enabled is true then 1 
        --                 when t.enabled = false then -1
        --                 else 0
        --               end,
        -- 'status' , (ARRAY[true, false, null])[floor(random() * 3 + 1)]
        -- 'status' , (ARRAY[-1, 0, 1])[floor(random() * 3 + 1)],

        'tasks'    , t.tasks_count,
        'samples'  , t.samples_count,
        'action'   , null,
        'enabled'  , case when t.enabled = false then 0 else 1 end,
        'server_id', t.server_id,
        'connstr'  , t.connstr
      ) order by t.server_created, t.server_id
    ),
    coalesce(max(t.total_count), 0),
    coalesce(max(t.problems_count), 0)
  into lServers, lTotal, lProblems
  from (
    with _log as (
      select srv.server_id, count(*) as problems
      from profile.servers as srv
        left join profile.urx_log as log using(server_id)
      where log.resolved is null and log.status = -1
      group by server_id
    )
    select 
      row_number() over (order by srv.server_created) as rn,
      count(*) over () as total_count,
      srv.server_id,
      srv.server_name, 
      srv.connstr, 
      to_char(server_created, 'YYYY-MM-DD HH24:MI:SS') as server_created,
      enabled,
      (select count(*) from profile.samples   where server_id = srv.server_id) as samples_count,
      (select count(*) from profile.urx_tasks where server_id = srv.server_id) as tasks_count,
      (select count(*) from _log) as problems_count,
      log.problems
    from profile.servers as srv
      left join _log as log using(server_id)
    limit lSize offset lFrom
  ) t;    

  lTo = least(lFrom + lSize, lTotal);
  if lTotal = 0 then lFrom = 0; else lFrom = lFrom + 1; end if;

  lMaxPage = ceil(lTotal::numeric / lSize);

  lResult = json_build_object (
    'paging', json_build_object (
      'page' , pPage,
      'pages', lMaxPage,
      'size' , lSize,
      'defsize' , lDefSize,
      'total', lTotal,
      'from' , lFrom,
      'to'   , lTo
    ),
    'data', coalesce(lServers, '[]'::json),
    'problems', lProblems
  );

  if lTotal = 0 then lFrom = 0; else lFrom = lFrom + 1; end if;

  return coalesce(lResult, '[]'::json);
end $function$;


-- ----------------------------------------------------------------------------
drop function if exists profile.urx_remove_server;
create or replace function profile.urx_remove_server(
   pServerId int
)
returns json
language plpgsql security definer
as $function$
declare
  lServer text;
begin
  -- perform profile.urx_remove_all_samples(pServerId);
  select server_name into lServer from profile.servers where server_id = pServerId;
  perform profile.drop_server(lServer);
  delete from profile.urx_log where server_id = pServerId;
  perform profile.urx_log(2, pServerId, 'remove_server', 1, lServer);
  return json_build_object ('status', 1);

exception
  when others then 
    perform profile.urx_log(1, pServerId, 'remove_server', -1, concat(coalesce(lServer || ', ', '') , sqlerrm));
    return json_build_object(
      'status' , -1, 
      'message', sqlerrm
    ); 
end $function$;

-- ----------------------------------------------------------------------------
drop function if exists profile.urx_save_server;
create or replace function profile.urx_save_server(
   pServerId int
  ,pServer   text
  ,pConnstr  text
)
returns json
language plpgsql security definer
as $function$
declare
  lServer   text;
  lCount    int = 0;
  lRecord   RECORD;
  lQuery    text;
begin
  if(pServerId is not null and pServerId != -1) then
    select server_name into lServer from profile.servers where server_id = pServerId;
    if exists( select 1 from profile.servers where server_name=pServer) and pServer != lServer
    then
      return json_build_object ('status', -1, 'message', 'Сервер с таким именем уже существует');
    else
      perform profile.rename_server(lServer, pServer);
      perform profile.set_server_connstr(pServer, pConnstr);
      perform profile.urx_log(2, pServerId, 'save_server', 1, pServer);
      return json_build_object ('status', 1);
    end if;
  end if;

  if(pServerId is null or pServerId = -1) then
    if exists( select 1 from profile.servers where server_name=pServer) then
      return json_build_object ('status', -1, 'message', 'Сервер с таким именем уже существует');
    else
      perform profile.create_server(pServer, pConnstr);
      perform profile.urx_log(2, pServerId, 'save_server', 1, pServer);
      return json_build_object ('status', 1);
    end if;
  end if;

  perform profile.urx_log(1, pServerId, 'save_server', -1, sqlerrm);
  return json_build_object ('status', -1, 'message', 'Error mode ' || pMode);

exception
  when others then 
    perform profile.urx_log(1, pServerId, 'save_server', -1, pServer || sqlerrm);
    return json_build_object(
      'status' , -1,
      'message', sqlerrm
    ); 
end $function$;


-- ----------------------------------------------------------------------------
drop function if exists profile.urx_get_samples;
create or replace function profile.urx_get_samples(
   pServerId int default -1
  ,pPage     int default 1
  ,pSize     int default -1

)
returns json
language plpgsql security definer
as $function$
declare
  lResult  json;  -- итоговый json
  lSamples json;  -- собранный список снимков
  lTotal   int;
  lFrom    int;
  lTo      int;
  lMaxPage int;
  lSize    int;
  lDefSize int;
  lServer text;
  lMaxSampleID int;
begin
    select "value"::int into lDefSize from profile.urx_config where "name" = 'page_size';
    select server_name into lServer from profile.servers where server_id = pServerId;
    select max(sample_id) into lMaxSampleID from profile.samples where server_id = pServerId;
  
    lSize = coalesce(nullif(pSize, -1), lDefSize, 10);
    lFrom = (greatest(pPage, 1) - 1) * lSize;
    lTo = lFrom + lSize;

    select 
      json_agg(
        json_build_object(
          'number'   , t.rn,
          'server'   , t.server,
          'sample_id', t.sample_id,
          'created'  , t.sample_time,
          'diff'     , t.diff,
          'baseline' , t.bl_name,
          'action'   , null,
          'total'    , t.total_count,
          'server_id', t.server_id,
          'ismax'    , t.ismax,
          'selected' , ''
        ) order by t.server_id, t.sample_id, t.sample_time
      ),
      coalesce(max(t.total_count), 0)
    into lSamples, lTotal
    from (
      with baselines as (
        select
          row_number() over (order by bl_id) as bln,
          server_id, bl_id, bl_name
        from profile.baselines
        where server_id = pServerId
        group by server_id, bl_id
      ),
      prepared_data as (
        select
          server_id,
          sample_id,
          sample_time,
          -- Находим разницу между текущим замером и предыдущим для этой же группы (server_id, sample_id)
          sample_time - lag(sample_time) over ( 
              partition by server_id 
              order by sample_id, sample_time
          ) as diff_interval
        from 
          profile.samples
        where server_id = pServerId
      ),
      extracted_units as (
        select 
          server_id,
          sample_id,
          case when sample_id = lMaxSampleID then 1 else 0 end as ismax,
          sample_time,
          diff_interval,
          -- Извлекаем компоненты времени
          EXTRACT(DAY    from diff_interval)          as d,
          EXTRACT(HOUR   from diff_interval)          as h,
          EXTRACT(MINUTE from diff_interval)::integer as m,
          EXTRACT(SECOND from diff_interval)::integer as s
        from 
          prepared_data
      )
      --select * from extracted_units
      select 
        row_number() over (order by smp.server_id, smp.sample_id, smp.sample_time) as rn,
        count(*) over () as total_count,    
        smp.server_id,
        srv.server_name as server,
        smp.sample_id,
        smp.ismax,
        to_char(smp.sample_time, 'YYYY-MM-DD HH24:MI:SS') as sample_time,
        case 
          -- Если предыдущей записи нет (первая строка)
          when diff_interval is null then '' --'Первая запись'
          -- Форматируем строку в зависимости от того, есть ли дни и часы
          else 
          '+ ' || concat_ws(' ',
            case when d > 0 then d || ' дн' end,
            case when h > 0 or d > 0 then h || ' ч' end, -- выводим часы, если есть дни или сами часы
            case when m > 0 or h > 0 or d > 0 then m || ' мин' end, -- выводим минуты, если есть часы/дни или сами минуты
            s || ' сек'
          )
        end as diff,
        -- coalesce(bl.bl_name,'') as bl_name
        coalesce(bl.bln::text,'') as bl_name
      from  
        extracted_units as smp
        join profile.servers as srv using (server_id)
        left join profile.bl_samples as bls on bls.server_id = smp.server_id and bls.sample_id = smp.sample_id
        -- left join profile.baselines as bl on bl.server_id = smp.server_id and bl.bl_id = bls.bl_id
        left join baselines as bl on bl.server_id = smp.server_id and bl.bl_id = bls.bl_id
      where
        (pServerId = -1 or srv.server_id = pServerId)
        limit lSize offset lFrom
      -- order by
      --   server_id, sample_id, sample_time
    ) as t;

    lTo = least(lFrom + lSize, lTotal);
    if lTotal = 0 then lFrom = 0; else lFrom = lFrom + 1; end if;

    lMaxPage = ceil(lTotal::numeric / lSize);

    lResult = json_build_object (
      'paging', json_build_object (
        'page'  , pPage,
        'pages' , lMaxPage,
        'size'  , lSize,
        'defsize' , lDefSize,
        'total' , lTotal,
        'from'  , lFrom,
        'to'    , lTo
      ),
      'server', json_build_object (
        'server_id', pServerId,
        'server'   , lServer
      ),
      'data', coalesce(lSamples, '[]'::json)
    );

    return coalesce(lResult, '[]'::json);
end $function$;


-- ----------------------------------------------------------------------------
drop function if exists profile.urx_take_sample;
create or replace function profile.urx_take_sample(
   pServerId int
  ,pDbName   text default null
)
returns json
language plpgsql security definer
as $function$
declare
  lServer   text;
  lResult   text;
  lCount    int;
  lSampleId int;
  lConnstr  text;
begin
  select server_name, connstr into lServer, lConnstr from profile.servers where server_id = pServerId;
  select result into lResult from profile.take_sample(lServer);

  if(lower(lResult) = 'ok') then
    select max(sample_id) into lSampleId from profile.samples where server_id = pServerId;
    select count(*) into lCount from profile.samples where server_id = pServerId;

    insert into profile.urx_samples_dbs(server_id, sample_id, dbs)
    select pServerId, lSampleId, array(
      select db.datname
      from public.dblink(
        'host=10.116.41.204 port=5432 dbname=postgres user=postgres password=postgres',
         'SELECT datname FROM pg_database WHERE NOT datistemplate'
      ) as db(datname name)
    );
    perform profile.urx_log(2, pServerId, 'take sample', 1, lServer);
    return json_build_object ('status', 1, 'data', lCount);
  else
    perform profile.urx_log(1, pServerId, 'take sample', -1, concat(coalesce(lServer || ', ', ''), lResult));
    return json_build_object(
      'status' , -1, 
      'message', lResult
    ); 
  end if;

exception
  when others then 
    perform profile.urx_log(1, pServerId, 'take_sample', -1, concat(coalesce(lServer || ', ', ''), sqlerrm));
    return json_build_object(
      'status' , -1, 
      'message', sqlerrm
    ); 
end $function$;


-- ----------------------------------------------------------------------------
drop function if exists profile.urx_remove_all_samples(int);
create or replace function profile.urx_remove_all_samples(
   pServerId int
)
returns json
language plpgsql security definer
as $function$
declare
  lCount   int;
  lRecord  RECORD;
  lQuery   text;
  lServer  text;
  lMessage text;
begin
  select count(*) from into lCount profile.samples where server_id = pServerId;

  for lRecord IN 
    select c.relname AS table_name from pg_class c join pg_namespace n on n.oid = c.relnamespace
    WHERE c.relkind IN ('r', 'p')     -- 'r' Обычная таблица 'p' Партиционированная таблица
      and not c.relispartition        --  исключение дочерних партиций
      and n.nspname NOT IN ('pg_catalog', 'information_schema')
      and n.nspname NOT LIKE 'pg_toast%'
      and n.nspname = 'profile'       -- выбор схемы
      and (c.relname like 'last_%' or c.relname like 'sample_%')
      and exists ( select 1 from pg_attribute a where a.attrelid = c.oid and a.attname = 'server_id' and a.attnum > 0 and not a.attisdropped )  -- выбор поля
      and exists ( select 1 from pg_attribute a where a.attrelid = c.oid and a.attname = 'sample_id' and a.attnum > 0 and not a.attisdropped )  -- выбор поля
  loop
    lQuery = format('delete from %I.%I where server_id = %s', 'profile', lRecord.table_name, pServerId);
    execute lQuery;
  end loop;

  for lRecord IN 
    select c.relname AS table_name from pg_class c join pg_namespace n on n.oid = c.relnamespace
    where c.relkind IN ('r', 'p')     -- 'r' Обычная таблица 'p' Партиционированная таблица
      and not c.relispartition        --  исключение дочерних партиций
      and n.nspname NOT IN ('pg_catalog', 'information_schema')
      and n.nspname NOT LIKE 'pg_toast%'
      and n.nspname = 'profile'       -- выбор схемы
      and c.relname like '%_list'
      and exists     ( select 1 from pg_attribute a where a.attrelid = c.oid and a.attname = 'server_id' and a.attnum > 0 and not a.attisdropped )  -- выбор поля
      and not exists ( select 1 from pg_attribute a where a.attrelid = c.oid and a.attname = 'sample_id' and a.attnum > 0 and not a.attisdropped )  -- выбор поля
  loop
    lQuery = format('delete from %I.%I where server_id = %s', 'profile', lRecord.table_name, pServerId);
    execute lQuery;
  end loop;

  select server_name into lServer from profile.servers where server_id = pServerId;
  lMessage = concat(lServer, ', количество удалённых снимков: ', coalesce(lCount, 0));
  perform profile.urx_log(2, pServerId, 'remove_samples', 1, lMessage);
  return json_build_object (
    'status', 1,
    'message', lQuery --lMessage
  );
exception
  when others then 
    perform profile.urx_log(1, pServerId, 'remove_samples', -1,  concat(coalesce(lServer || ', ', ''), sqlerrm));
    return json_build_object(
      'status' , -1, 
      'message', sqlerrm
    ); 
end $function$;


-- ----------------------------------------------------------------------------
drop function if exists profile.urx_remove_samples(int, int, int);
create or replace function profile.urx_remove_samples(
   pServerId int
  ,pFrom     int
  ,pTo       int
)
returns json
language plpgsql security definer
as $function$
declare
  lCount   int = 0;
  lFrom    int;
  lTo      int;
  lServer  text;
  lMessage text;
begin
  select count(*) from into lCount profile.samples where server_id = pServerId;
  select server_name into lServer from profile.servers where server_id = pServerId;

  if (pFrom = -1 and pTo = -1) then
    return profile.urx_remove_all_samples(pServerId);
  else
    if lCount = 1 then
      return profile.urx_remove_all_samples(pServerId);
    else
      if pFrom = -1 then select min(sample_id) into lFrom from profile.samples where server_id = pServerId; else lFrom = pFrom; end if;
      if pTo   = -1 then select max(sample_id) into lTo   from profile.samples where server_id = pServerId; else lTo   = pTo;   end if;
      select count into lCount from profile.delete_samples(lServer, lFrom, lTo) as count;
    end if;
  end if;

  lMessage = concat(lServer, ', количество удалённых снимков: ', coalesce(lCount, 0));
  perform profile.urx_log(2, pServerId, 'remove_samples', 1, lMessage);
  return json_build_object (
    'status', 1,
    'message', lMessage
  );

exception
  when others then 
    perform profile.urx_log(1, pServerId, 'remove_samples', -1,  concat(coalesce(lServer || ', ', ''), sqlerrm));
    return json_build_object(
      'status' , -1, 
      'message', sqlerrm
    ); 
end $function$;
