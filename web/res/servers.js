import Esc   from './lib/esc.js';
import Ajax  from './lib/ajax.js';
import Modal from './lib/modal.js';
import Menu  from './lib/menu.js';
import Form  from './lib/form.js';

const esc = new Esc();
const ajax = new Ajax();

// ----------------------------------------------------------------------------
$(document).ready(function(){
  const $servers = $('#urx-servers-list');
  if(!$servers.length) return;

  // ----------------------------------------------
  const winTasks = new Modal($('#urx-modal-tasks'));
  winTasks.cleaned = true;

  // валидатор формы "Расписание"
  const validatorTasks = {
    submitHandler: async function(form, e) {
      e.preventDefault(); // отключить submit

      // сбор данных
      let data = [];
      $(form).find('tbody tr').each((index, element) => {
        const $elm = $(element);
        const id = $elm.find('input[name="server_id"]').val();
        
        if (!id) return; // Пропускаем пустые строки

        // 1. Ищем, добавляли ли мы уже этот сервер ранее
        let server = data.find(item => item.server_id == id);

        // 2. Если такого сервера еще нет в массиве, создаем его
        if (!server) {
            server = { server_id: Number(id), tasks: [] };
            data.push(server);
        }

        // 3. Добавляем данные в массив этого сервера
        const expression = $elm.find('input[name="expression"]').val();
        const comment    = $elm.find('input[name="comment"]').val();
        if(expression && comment) server.tasks.push({
            expression: expression,
            comment:    comment
        });
      });

      const rules = JSON.stringify(data);
      const response = await ajax.get('/ajax/tasksp.py',{rules, rules});
      if(response.status == -1) alert(response.message); //console.log(response.message);
      else{
        // winTasks.hide();
        location.reload();
      }

      return false;   // отключить submit
    }
  }
  // winTasks.setAction('close', function(){console.log('click close')});
  winTasks.setAction('ok', function(e){
    const formTasks = new Form($('#urx-form-tasks'));
    formTasks.validator(validatorTasks);
    formTasks.submit(e);

  });

  // ----------------------------------------------------
  const winServer = new Modal($('#urx-modal-server'));
  const formServer = new Form($('#urx-form-server'));

  //валидатор формы
  const validatorServer = {
    rules : {  
      name    : { required: true, minlength: 2 },
      connstr : { required: true, /*number: true, min: 1*/  }
    },
    message: {
        name    : { required: "Это поле обязательно для заполнения", /*minlength: "Введите хотя бы 3 символа"*/ },
        connstr : { required: "Укажите строку подключения", /* min: "Срок должен быть больше 0" */ }
    },
    // errorElement: 'p',
    // errorClass: 'text-sm text-red-600 mt-1',
    errorPlacement: function(error, element) {
      // Находим зарезервированный тег внутри родительского контейнера текущего инпута
      element.closest('div').find('.dynamic-error').html(error.text());
    },
    // Очищаем текст, когда ошибка исчезает
    success: function(label, element) {
      $(element).closest('div').find('.dynamic-error').empty();
    },
    
    // Ваши прошлые настройки highlight / unhighlight для смены бордеров
    highlight: function(element) {
      $(element).removeClass('border-gray-300 focus:ring-blue-500').addClass('border-red-500 focus:ring-red-500');
    },
    unhighlight: function(element) {
      $(element).removeClass('border-red-500 focus:ring-red-500').addClass('border-gray-300 focus:ring-blue-500');
    },      
    // Красивая подсветка бордеров инпутов при ошибке
    highlight: function(element) {
      $(element)
        .removeClass('border-gray-300 focus:ring-blue-500 focus:border-blue-500')
        .addClass('border-red-500 focus:ring-red-500 focus:border-red-500');
    },
    unhighlight: function(element) {
      $(element)
        .removeClass('border-red-500 focus:ring-red-500 focus:border-red-500')
        .addClass('border-gray-300 focus:ring-blue-500 focus:border-blue-500');
    },   
    submitHandler: async function(form, e) {       // хэндлер успешной отправки формы
      e.preventDefault(); // отключить submit
      const $form   = $(form);
      const server_id = $form.find('input[name="server_id"]').val();
      const server    = $form.find('input[name="server"]').val();
      const connstr   = $form.find('input[name="connstr"]').val();

      const response = await ajax.get('/ajax/serverp.py',{server_id: server_id, server: server, connstr: connstr });
      if(response.status == -1) { alert(response.message); /*console.log(response.message);*/ }
      else{
        // winServer.hide();
        location.reload();
      }
    }            
  };

  formServer.validator(validatorServer);
  winServer.setAction('ok', function(e){
    formServer.submit(e);
  });


  // ----------------------------------------------------
  // кнопка "Сделать снимок"
  $('.ui-button.urx-sample').on('click', async function(e){
    e.stopPropagation();

    const $button = $(this);
    if($button.hasClass('disabled')) return;

    $button.addClass('disabled');

    const $tr = $(this).parents('tr');
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    const $samples   = $tr.find('td[data-column="samples"]');

    const $action  = $(this).find('.ui-button-icon.urx-sample');
    const $success = $(this).find('.ui-button-icon.urx-success');
    const $error   = $(this).find('.ui-button-icon.urx-error');
    const $loading = $(this).find('.ui-button-icon.urx-loading');

    $action.addClass('hidden'); $loading.removeClass('hidden');

    let response = await ajax.get('/ajax/samplet.py',{server_id, server_id});
    if(response.status == -1){
      $loading.addClass('hidden'); $error.removeClass('hidden');
      setTimeout(() => { $error.addClass('hidden'); $action.removeClass('hidden'); $button.removeClass('disabled'); }, 1000);
      alert(response.message);
    }
    else{
      $loading.addClass('hidden'); $success.removeClass('hidden'); 
      setTimeout(() => { $success.addClass('hidden'); $action.removeClass('hidden'); $button.removeClass('disabled'); }, 1000);
      $samples.text(response.data);
    }
  })


  // ----------------------------------------------------
  // кнопка "Управление"
  $servers.find('.ui-button.urx-action').on('click', function(e) {
    e.stopPropagation();
    esc.hide(e);
    
    let $menu = $(this).next('.ui-dropdown-menu');
    let menuAction = new Menu($menu);

    const $tr = $(this).parents('tr');
    const samples   = $tr.find('td[data-column="samples"]').text().trim();
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    
    const $edit   = $menu.find('.urx-edit').data('server_id',server_id);
    const $copy   = $menu.find('.urx-copy').data('server_id',server_id);
    const $clear  = $menu.find('.urx-clear').data('server_id',server_id);
    const $timer  = $menu.find('.urx-timer').data('server_id',server_id);
    const $delete = $menu.find('.urx-delete').data('server_id',server_id);

    menuAction.enableItem($edit);
    menuAction.enableItem($copy);
    if(samples == '') menuAction.hideItem($clear); else menuAction.enableItem($clear);
    menuAction.enableItem($timer);
    menuAction.enableItem($delete);
    menuAction.show();
  });

  // ----------------------------------------------------
  // кнопка "Расписание"
  $('.ui-menu-item.ui-item-enabled.urx-timer').on('click', async function(e) {
    e.stopPropagation();
    esc.hide(e);
    const server_id = $(this).data('server_id');
    // console.log('id=',id);

    // вариант #1
    // let result = ajax.get('/ajax/tasksg.py',{server_id, server_id});
    // if(result.status == -1) alert(result.message);
    // else{
    //   winTasks.setContent(result.data);
    //   winTasks.show();
    // }

    // вариант #2
    winTasks.show();
    let result = await ajax.get('/ajax/tasksg.py',{server_id, server_id});
    if(result.status == -1) console.log(result.message);
    else winTasks.setContent(result.data);

    // кнопка очистить
    winTasks.$element.find('.ui-button-clear').on('click', function(e){
      e.preventDefault();
      $(this).closest('tr').find('input').val('');
      $(this).addClass('hidden');
    });
    winTasks.$element.find('input').on('change', function(e){
      e.preventDefault();
      $(this).closest('tr').find('.ui-button-clear').removeClass('hidden');
    });
  });

  // ----------------------------------------------------
  // кнопка "Удалить"
  $('.ui-menu-item.ui-item-enabled.urx-delete').on('click', async function(e){
    e.stopPropagation();
    esc.hide(e);
    if(!confirm('Вы уверены?')) return;

    const $tr = $(this).parents('tr');
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();

    const $parent  = $(this).parent().prev();
    const $action  = $parent.find('.ui-button-icon.urx-action');
    const $success = $parent.find('.ui-button-icon.urx-success');
    const $error   = $parent.find('.ui-button-icon.urx-error');
    const $loading = $parent.find('.ui-button-icon.urx-loading');

    $action.addClass('hidden'); $loading.removeClass('hidden');

    const response = await ajax.get('/ajax/serverr.py',{server_id, server_id});
    if(response.status == -1){
      $loading.addClass('hidden'); $error.removeClass('hidden');
      setTimeout(() => { $error.addClass('hidden'); $action.removeClass('hidden'); }, 1000);
      alert(response.message);
    }
    else{
      // $loading.addClass('hidden'); $success.removeClass('hidden'); 
      // setTimeout(() => { $success.addClass('hidden'); $action.removeClass('hidden'); }, 1000);
      location.reload();
    }
  });


  // ----------------------------------------------------
  // кнопка "Очистить"
  $('.ui-menu-item.ui-item-enabled.urx-clear').on('click', async function(e){
    e.stopPropagation();
    esc.hide(e);
    if(!confirm('Вы уверены?')) return;

    const $tr = $(this).parents('tr');
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    const $samples   = $tr.find('td[data-column="samples"]');

    const $parent  = $(this).parent().prev();
    const $action  = $parent.find('.ui-button-icon.urx-action');
    const $success = $parent.find('.ui-button-icon.urx-success');
    const $error   = $parent.find('.ui-button-icon.urx-error');
    const $loading = $parent.find('.ui-button-icon.urx-loading');

    $action.addClass('hidden'); $loading.removeClass('hidden');

    let result = await ajax.get('/ajax/samplesr.py',{server_id, server_id});
    if(result.status == -1){
      $loading.addClass('hidden'); $error.removeClass('hidden');
      setTimeout(() => { $error.addClass('hidden'); $action.removeClass('hidden'); }, 1000);
      alert(result.message);
    }
    else{
      $loading.addClass('hidden'); $success.removeClass('hidden'); 
      setTimeout(() => { $success.addClass('hidden'); $action.removeClass('hidden'); }, 1000);
      $samples.text('');
      // location.reload();
    }
  });

  // ----------------------------------------------------
  // кнопка "Добавить"
  $('.ui-button.urx-add').on('click', function(e){
    e.stopPropagation();
    esc.hide(e);
    winServer.setTitle('Новый сервер');
    winServer.show();
    formServer.reset();
  });

  // ----------------------------------------------------
  // кнопка "Редактировать"
  $('.ui-menu-item.ui-item-enabled.urx-edit').on('click', function(e){
    e.stopPropagation();
    esc.hide(e);
    winServer.setTitle('Изменить параметры сервера');
    winServer.show();
    formServer.reset();

    const $tr       = $(this).parents('tr');
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    const server    = $tr.find('td[data-column="server"]').find('a').text().trim();
    const connstr   = $tr.find('td[data-column="connstr"]').text().trim();

    formServer.setValues({
      server_id : server_id,
      server    : server,
      connstr   : connstr
    });
  });

  // ----------------------------------------------------
  // кнопка "Дублировать"
  $('.ui-menu-item.ui-item-enabled.urx-copy').on('click', function(e){
    e.stopPropagation();
    esc.hide(e);
    winServer.setTitle('Дублировать праметры сервера');
    winServer.show();
    formServer.reset();

    const $tr       = $(this).parents('tr');
    // const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    const server    = $tr.find('td[data-column="server"]').find('a').text().trim();
    const connstr   = $tr.find('td[data-column="connstr"]').text().trim();

    formServer.setValues({
      // server_id : server_id,
      server    : server,
      connstr   : connstr
    });
  });

  // ----------------------------------------------------
  // кнопка "Проверить connstr"
  $('.ui-button.urx-check').on('click', async function(e){
    const connstr = formServer.getValue('connstr');
    if(connstr){
      const response = await ajax.get('/ajax/connstrc.py',{connstr, connstr});
      if(response.status == -1){
        alert(response.message);
      }
      else{
        alert('OK');
      }
    }
  })

});
