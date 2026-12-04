

import Esc     from './lib/esc.js';
import Ajax    from './lib/ajax.js';
// import Modal   from './lib/modal.js';
import Menu    from './lib/menu.js';
// import Form    from './lib/form.js';
import Storage from './lib/storage.js';

const esc = new Esc();
const ajax = new Ajax();
const storage = new Storage();

// разница в днях
let _diff = function(dates){
  // Превращаем строки в объекты дат
  const d1 = new Date(dates[0].replace(' ', 'T'));
  const d2 = new Date(dates[1].replace(' ', 'T'));

  // Получаем разницу в миллисекундах и переводим в секунды
  let totalSeconds = Math.abs(Math.floor((d1 - d2) / 1000));

  // Вычисляем дни, часы, минуты и секунды
  const days = Math.floor(totalSeconds / (3600 * 24));
  totalSeconds %= (3600 * 24);
  // Вычисляем часы, минуты и секунды
  const hours = Math.floor(totalSeconds / 3600);
  totalSeconds %= 3600;
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;

  // Собираем массив только из ненулевых значений
  let parts = [];
  if (days > 0) parts.push(`${days} дн`);
  if (hours > 0) parts.push(`${hours} ч`);
  if (minutes > 0) parts.push(`${minutes} мин`);
  if (seconds > 0 || parts.length === 0) parts.push(`${seconds} сек`); // Секунды покажем в любом случае

  // Объединяем всё в одну строку
  const result = parts.join(' ');

  // Выводим результат
  // const result = `${days} дн ${hours} ч ${minutes} мин ${seconds} сек`;
  return '( ' + result + ' )';
}

$(document).ready(function(){
  // разбор параметров GET
  const urlParams = new URLSearchParams(window.location.search);
  const server_id = urlParams.get('server_id');

  // ----------------------------------------------
  const $samples = $('#urx-samples-list');
  if(!$samples.length) return;

  // ----------------------------------------------------
  let _samples = function(){
    const sid = storage.getArrayValue('server_id');
    if(server_id != sid){
      storage.removeValue('samples');
      storage.removeValue('created');
    }
    storage.putValue('server_id', server_id)

    const $panel = $('#urx-samples-panel');
    const samples = storage.getArrayValue('samples');
    const $awr = $('.ui-button.urx-awr');

    if(!samples.length){
      $samples.find('tbody tr').removeClass('bg-cyan-100');
      $panel.addClass('hidden');
      $awr.addClass('hidden').attr('href','');
    }
    else{
      $samples.find('tbody tr').each(function(index, element){
        const sample_id = $(element).find('td[data-column="sample_id"]').text().trim();
        if(samples.includes(sample_id)) $(element).addClass('bg-cyan-100');
      });
      
      const created = storage.getArrayValue('created');
      const $count   = $panel.find('.urx-samples-count');
      const $created = $panel.find('.urx-samples-created');
      const $report  = $panel.find('.urx-samples-report');
      const $diff    = $panel.find('.urx-samples-diff');

      $count.text(samples.length);
      $created.html(String(created).replaceAll(',', '<span class="mx-2">•</span>'));
 
      if(samples.length != 2){
        console.log(111);
        $awr.addClass('hidden');
        $report.addClass('hidden');
      }
      else{
        const home = $('meta[name="home"]').attr('content');
        const server = storage.getValue('server'); 
        // $report.find('a').attr('href',home + '/report?server=' + server + '&from='+samples[0]+'&to='+samples[1]);
        $awr.removeClass('hidden').attr('href',home + '/report?server=' + server + '&from='+samples[0]+'&to='+samples[1]);
        $diff.text(_diff(created));
        $report.removeClass('hidden'); 
      }
      $panel.removeClass('hidden');
    }
  };
  _samples();

  // ----------------------------------------------------
  // кнопка "Сделать снимок"
  $('.ui-button.urx-sample').on('click', async function(e){
    e.stopPropagation();

    const $button = $(this);
    if($button.hasClass('disabled')) return;

    $button.addClass('disabled');

    const $tr = $(this).parents('tr');
    const $action  = $(this).find('.ui-button-icon.urx-sample');
    const $success = $(this).find('.ui-button-icon.urx-success');
    const $error   = $(this).find('.ui-button-icon.urx-error');
    const $loading = $(this).find('.ui-button-icon.urx-loading');

    $action.addClass('hidden'); $loading.removeClass('hidden');

    const response = await ajax.get('/ajax/samplet.py',{server_id, server_id});
    if(response.status == -1){
      $loading.addClass('hidden'); $error.removeClass('hidden');
      setTimeout(() => { $error.addClass('hidden'); $action.removeClass('hidden'); $button.removeClass('disabled'); }, 1000);
      alert(response.message);
    }
    else{
      location.reload();
    }
  });

  // ----------------------------------------------------
  // кнопка "Управление"
  $samples.find('.ui-button.urx-action').on('click', function(e) {
    e.stopPropagation();
    esc.hide(e);
    const $menu = $(this).next('.ui-dropdown-menu');
    const menuAction = new Menu($menu);

    const $tr = $(this).parents('tr');
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    const server    = $tr.find('td[data-column="server"]').text().trim();
    const sample_id = $tr.find('td[data-column="sample_id"]').text().trim();
    const ismax     = $tr.find('td[data-column="ismax"]').text().trim();
    const total     = $tr.find('td[data-column="total"]').text().trim();
    const created   = $tr.find('td[data-column="created"]').text().trim();
    
    storage.putValue('server', server); // для кнопки Сформировать отчёт

    const $select = $menu.find('.urx-select').data('server_id', server_id).data('sample_id', sample_id).data('created', created);
    const $clear  = $menu.find('.urx-clear').data('server_id', server_id).data('sample_id', sample_id).data('created', created);
    const $delete = $menu.find('.urx-delete').data('server_id', server_id).data('sample_id', sample_id).data('created', created);

    const samples = storage.getArrayValue('samples');

    switch(samples.length){
      case 2:
        menuAction.disableItem($select);
        menuAction.enableItem($clear);
        if(samples.includes(sample_id)) menuAction.disableItem($delete);
        else{
          if(ismax == 1) menuAction.disableItem($delete);
          else menuAction.enableItem($delete);
        }
        break;
      case 1:
        if(samples.includes(sample_id)) {
          menuAction.disableItem($select);
          menuAction.disableItem($delete);
        }
        else{
          menuAction.enableItem($select);
          if(ismax == 1) menuAction.disableItem($delete);
          else menuAction.enableItem($delete);
        }
        menuAction.enableItem($clear);
        break;
      default:
        menuAction.enableItem($select);
        menuAction.disableItem($clear);
        if(ismax == 1 && total != 1) menuAction.disableItem($delete);
        else menuAction.enableItem($delete);
    }
    menuAction.show();
  });

  // ----------------------------------------------------
  // кнопка "Выбрать снимок"
  $('.ui-menu-item.urx-select').on('click', function(e){
    e.stopPropagation();
    esc.hide(e);
    storage.putArrayValue('samples', $(this).data('sample_id'), (a, b) => a - b);
    storage.putArrayValue('created', $(this).data('created'), (a, b) => Date.parse(b) - Date.parse(a));
    _samples();
  });
  
  // ----------------------------------------------------
  // кнопка "Очистить выбор"
  $('.ui-menu-item.urx-clear').on('click', function(e){
    e.stopPropagation();
    esc.hide(e);
    storage.removeValue('samples');
    storage.removeValue('created');
    _samples();
  });

  // ----------------------------------------------------
  // кнопка "Удалить"
  $('.ui-menu-item.urx-delete').on('click', async function(e){
    e.stopPropagation();
    esc.hide(e);
    if(!confirm('Вы уверены?')) return;

    const $tr = $(this).parents('tr');
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    const sample_id = $tr.find('td[data-column="sample_id"]').text().trim();

    const $parent  = $(this).parent().prev();
    const $action  = $parent.find('.ui-button-icon.urx-action');
    const $success = $parent.find('.ui-button-icon.urx-success');
    const $error   = $parent.find('.ui-button-icon.urx-error');
    const $loading = $parent.find('.ui-button-icon.urx-loading');

    $action.addClass('hidden'); $loading.removeClass('hidden');

    let result = await ajax.get('/ajax/samplesr.py',{server_id: server_id, from: sample_id, to: sample_id});
    if(result.status == -1){
      $loading.addClass('hidden'); $error.removeClass('hidden');
      setTimeout(() => { $error.addClass('hidden'); $action.removeClass('hidden'); }, 1000);
      alert(result.message);
    }
    else{
      // $loading.addClass('hidden'); $success.removeClass('hidden'); 
      // setTimeout(() => { $success.addClass('hidden'); $action.removeClass('hidden'); }, 1000);
      location.reload();
    }    
  });

});









/*
  $('document').ready(function(){

  const home = $('meta[name="home"]').attr('content');
  
  const $samples = $('#urx-samples-list');
  const $panel   = $('#urx-samples-panel');
  const $count   = $panel.find('.urx-samples-count');
  const $created = $panel.find('.urx-samples-created');
  const $report  = $panel.find('.urx-samples-report');
  const $diff    = $panel.find('.urx-samples-diff');

  // сохранить выбор снимков
  let _save_selected_samples = function(id, ts) {
    let samples = JSON.parse(localStorage.getItem('samples')) || [];
    let created = JSON.parse(localStorage.getItem('created')) || [];
    // if (samples.includes(id)) { alert("Этот снимок уже выбран!"); return; }
    // if (samples.length >= 2) { alert("Ошибка: нельзя выбрать больше двух снимков! Сначала сбросьте выбор."); return; }

    samples.push(id);
    samples.sort((a, b) => a - b);
    created.push(ts);
    created.sort((a, b) => Date.parse(b) - Date.parse(a));
    localStorage.setItem('samples', JSON.stringify(samples));
    localStorage.setItem('created', JSON.stringify(created));

    // if (samples.length == 2) {
    //   $('.urx-sample-select').addClass('hidden');
    // }
    // else {
    //    $('.urx-sample-select').removeClass('hidden');
    // }
    _show_selected_samples();
  };

  // закрашивание выбранных строк
  let _mark_selected_samples = function(){
    let samples = JSON.parse(localStorage.getItem('samples')) || [];
    $samples.find('tbody').find('tr').each((item, element) => {
      let id  = $(element).find('td[data-column="id"]').text();
      if(samples.includes(id)) $(element).addClass('bg-cyan-100');
    });
  };

  // разница в днях
  let _diff = function(dates){
    // Превращаем строки в объекты дат
    const d1 = new Date(dates[0].replace(' ', 'T'));
    const d2 = new Date(dates[1].replace(' ', 'T'));

    // Получаем разницу в миллисекундах и переводим в секунды
    let totalSeconds = Math.abs(Math.floor((d1 - d2) / 1000));

    // Вычисляем дни, часы, минуты и секунды
    const days = Math.floor(totalSeconds / (3600 * 24));
    totalSeconds %= (3600 * 24);
    // Вычисляем часы, минуты и секунды
    const hours = Math.floor(totalSeconds / 3600);
    totalSeconds %= 3600;
    const minutes = Math.floor(totalSeconds / 60);
    const seconds = totalSeconds % 60;

    // Собираем массив только из ненулевых значений
    let parts = [];
    if (days > 0) parts.push(`${days} дн`);
    if (hours > 0) parts.push(`${hours} ч`);
    if (minutes > 0) parts.push(`${minutes} мин`);
    if (seconds > 0 || parts.length === 0) parts.push(`${seconds} сек`); // Секунды покажем в любом случае

    // Объединяем всё в одну строку
    const result = parts.join(' ');

    // Выводим результат
    // const result = `${days} дн ${hours} ч ${minutes} мин ${seconds} сек`;
    return '( ' + result + ' )';
  }

  // показать выбор снимков
  let _show_selected_samples = function(){
    let savedServer = localStorage.getItem('server');
    let samples     = JSON.parse(localStorage.getItem('samples')) || [];
    let created     = JSON.parse(localStorage.getItem('created')) || [];
    if(savedServer == server && samples.length > 0) {
      $panel.removeClass('hidden');
      $count.text(samples.length);
      $created.html(String(created).replaceAll(',', '<span class="mx-2">•</span>'));

      if (samples.length == 2) {
        $('.urx-sample-select').addClass('hidden');
        $report.attr('href',home+'/report?server='+server+'&from='+samples[0]+'&to='+samples[1]);
        $report.removeClass('hidden');
        $diff.text(_diff(created));
      }
      else {
        $('.urx-sample-select').removeClass('hidden');
        $report.addClass('hidden');
      }
    }
    else {
      $panel.addClass('hidden');
      $report.addClass('hidden');
    }
  };

  // очистить выбор снимков
  let _clear_selected_samples = function(){
    $panel.addClass('hidden');
    // localStorage.removeItem('server');
    localStorage.removeItem('samples');
    localStorage.removeItem('created');
    $('.urx-sample-select').removeClass('hidden');
    $('#urx-make-report').addClass('hidden');
    $samples.find('tr').removeClass('bg-cyan-100');
  };

  // закрыть выпавшие меню
  let _close_dropdown_menu = function(e, fl){
    if (fl || !$(e.target).closest('.relative').length) {
      $('.urx-action-menu').addClass('hidden');
    }
  };

  // Закрытие все меню при клике в любое другое место экрана
  $(document).on('click', function(e) { _close_dropdown_menu(e); }); 

  // --------------------------------------------------------------------------
  if($samples.length) {
    // если изменился сервер, сбросить выбор
    const savedServer = localStorage.getItem('server');
    if(savedServer != server){
       localStorage.removeItem('samples');
       localStorage.removeItem('created');
       if(server) localStorage.setItem('server', server); else localStorage.removeItem('server', server);
    }
    _show_selected_samples();
    _mark_selected_samples();
    
    // кнопка "Action"
    $samples.find('.urx-action-btn').on('click', function(e) {
      e.stopPropagation(); // Предотвращаем срабатывание клика по документу
      let $currentMenu = $(this).next('.urx-action-menu');
      $('.urx-action-menu').not($currentMenu).addClass('hidden'); // Закрываем все остальные открытые меню на странице
      $currentMenu.toggleClass('hidden'); // Переключаем видимость текущего меню

      const $select1 = $currentMenu.find('.urx-action-item-select-1');
      const $select0 = $currentMenu.find('.urx-action-item-select-0');
      const $clear1  = $currentMenu.find('.urx-action-item-clear-1');
      const $clear0  = $currentMenu.find('.urx-action-item-clear-0');
      const $delete1 = $currentMenu.find('.urx-action-item-delete-1');
      const $delete0 = $currentMenu.find('.urx-action-item-delete-0');
      const samples = JSON.parse(localStorage.getItem('samples')) || [];
      const $tr = $(this).parents('tr');
      const id  = $tr.find('td[data-column="id"]').text();
      const ismax = $tr.find('td[data-column="ismax"]').text();
      const total = $tr.find('td[data-column="total"]').text();

      switch(samples.length){
        case 2: 
          $select1.addClass('hidden');   $select0.removeClass('hidden');
          $clear1.removeClass('hidden'); $clear0.addClass('hidden');
          if(samples.includes(id)) { $delete1.addClass('hidden');    $delete0.removeClass('hidden'); }
          else { 
            if(ismax == 1) { $delete1.addClass('hidden'); $delete0.removeClass('hidden'); }
            else {$delete1.removeClass('hidden'); $delete0.addClass('hidden'); }
          }
          break;
        case 1:
          if(samples.includes(id)) {
            $select1.addClass('hidden'); $select0.removeClass('hidden');
            $delete1.addClass('hidden'); $delete0.removeClass('hidden');
          }
          else{
            $select1.removeClass('hidden'); $select0.addClass('hidden');
            if(ismax == 1) { $delete1.addClass('hidden'); $delete0.removeClass('hidden'); }
            else {$delete1.removeClass('hidden'); $delete0.addClass('hidden'); }
          }
          $clear1.removeClass('hidden'); $clear0.addClass('hidden');
          break;
        default:
          $select1.removeClass('hidden'); $select0.addClass('hidden');
          $clear1.addClass('hidden');  $clear0.removeClass('hidden');
          if(ismax == 1 && total != 1) { $delete1.addClass('hidden'); $delete0.removeClass('hidden'); }
          else {$delete1.removeClass('hidden'); $delete0.addClass('hidden'); }
      }
    });

    // кнопка "Удалить"
    $('.urx-action-item-delete-1').on('click', function(e){
      if(!confirm('Вы уверены?')) return;

      const $tr    = $(this).parents('tr');
      const server = $tr.find('td[data-column="name"]').text().trim();
      const id     = $tr.find('td[data-column="id"]').text().trim();

      const $parent  = $(this).parents('.urx-action-cnt');
      const $action  = $parent.find('.urx-action-icon');
      const $success = $parent.find('.urx-success-icon');
      const $error   = $parent.find('.urx-error-icon');
      const $loading = $parent.find('.urx-loading-icon');

      _close_dropdown_menu(e, true);
      $action.addClass('hidden'); $loading.removeClass('hidden');

      $.ajax({
        url: home + '/ajax/remove_samples.py',
        method: 'GET',             // Метод (GET, POST, PUT, DELETE)
        dataType: 'json',          // Тип данных, который ожидаем от сервера (json, html, text)
        data: { server: server, from: id, to: id },
        success: function(response) {
          if(response.status == 1){
            // $loading.addClass('hidden'); $success.removeClass('hidden'); 
            // setTimeout(() => { $success.addClass('hidden'); $action.removeClass('hidden'); }, 2000);
            location.reload();
          }
          else{
            $loading.addClass('hidden'); $error.removeClass('hidden');
            setTimeout(() => { $error.addClass('hidden'); $action.removeClass('hidden'); }, 2000);
            alert(response.message);
          }
        },
        error: function(xhr, status, error) {
          $loading.addClass('hidden'); $error.removeClass('hidden');
          setTimeout(() => { $error.addClass('hidden'); $action.removeClass('hidden'); }, 2000);
          alert('Ошибка: ' + error);
        }
      });
    });

    // кнопка "Выбрать снимок"
    $('.urx-action-item-select-1').on('click', function(e){
      e.stopPropagation();
      const $tr = $(this).parents('tr');
      const id  = $tr.find('td[data-column="id"]').text();
      const ts  = $tr.find('td[data-column="created"]').text();
      $tr.addClass('bg-cyan-100');
      _save_selected_samples(id, ts);
      _close_dropdown_menu(e, true);
    });

    // кнопка "Очистить выбор"
    $('.urx-action-item-clear-1').on('click', function(e){
      e.stopPropagation();
      _clear_selected_samples();
      _close_dropdown_menu(e, true);
    });

    // кнопка "Сделать снимок"
    $('.urx-take-sample-btn').on('click', function(e){
      const $button = $(this);
      if($button.hasClass('disabled')) return;

      const home = $('meta[name="home"]').attr('content');
      const $parent  = $(this).parent();
      const $sample  = $parent.find('.urx-sample');
      const $success = $parent.find('.urx-success');
      const $error   = $parent.find('.urx-error');
      const $loading = $parent.find('.urx-loading');

      $button.addClass('disabled'); $sample.addClass('hidden'); $loading.removeClass('hidden');

      $.ajax({
        url: home + '/ajax/take_sample.py',
        method: 'GET',             // Метод (GET, POST, PUT, DELETE)
        dataType: 'json',          // Тип данных, который ожидаем от сервера (json, html, text)
        data: { server: server },
        success: function(response) {
          if(response.status == 1){
            location.reload();
            $loading.addClass('hidden'); $success.removeClass('hidden');
            setTimeout(() => { $button.removeClass('disabled'); $success.addClass('hidden');  $sample.removeClass('hidden'); }, 2000,);
          }
          else{
            alert('Ошибка: ' + response.message);
            $loading.addClass('hidden'); $error.removeClass('hidden');
            setTimeout(() => {  $button.removeClass('disabled'); $error.addClass('hidden'); $sample.removeClass('hidden'); }, 2000,);
          }
        },
        error: function(xhr, status, error) {
          alert('Ошибка: ' + error);
          $loading.addClass('hidden'); $error.removeClass('hidden');
          setTimeout(() => { $button.removeClass('disabled'); $error.addClass('hidden'); $sample.removeClass('hidden'); }, 2000,);
        }
      });
    }) //.urx-take-sample


  } // $samples.length
});
*/