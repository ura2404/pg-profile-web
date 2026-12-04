import Esc     from './lib/esc.js';
import Ajax    from './lib/ajax.js';
import Menu    from './lib/menu.js';
import Storage from './lib/storage.js';
import {Button} from './lib/button.js';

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
    const $diff = $panel.find('.urx-samples-diff');

    if(!samples.length){
      $samples.find('tbody tr').removeClass('!bg-cyan-50').removeClass('bg-cyan-100');
      $panel.addClass('hidden');
      $awr.addClass('hidden').attr('href','');
      $diff.addClass('hidden').text('');
    }
    else{
      $samples.find('tbody tr').each(function(index, element) {
        const sample_id = $(element).find('td[data-column="sample_id"]').text().trim();
        if(samples.includes(sample_id)) $(element).addClass('bg-cyan-100');
        if(sample_id > samples[0] && sample_id < samples[1]) $(element).addClass('!bg-cyan-50');

        if(sample_id >= samples[0] && sample_id <= samples[1]) $(element).find('td[data-column="selected"]').text(1);
      });
      
      const created = storage.getArrayValue('created');
      const $count   = $panel.find('.urx-samples-count');
      const $created = $panel.find('.urx-samples-created');
      
      $count.text(samples.length);
      $created.html(String(created).replaceAll(',', '<span class="mx-2">•</span>'));
 
      if(samples.length != 2){
        $awr.addClass('hidden');
        $diff.addClass('hidden').text('');
      }
      else{
        const home = $('meta[name="home"]').attr('content');
        const server = storage.getValue('server'); 
        $awr.removeClass('hidden').attr('href',home + '/report?server=' + server + '&from='+samples[0]+'&to='+samples[1]);
        $diff.removeClass('hidden').text(_diff(created));
      }
      $panel.removeClass('hidden');
    }
  };
  _samples();

  // ----------------------------------------------------
  // кнопка "Сделать снимок"
  $('.ui-button.urx-sample').on('click', async function(e) {
    e.stopPropagation();

    const button = new Button($(this));
    if(! button.isEnabled()) return;

    button.setStatus('wait');
    let response = await ajax.get('/ajax/samplet.py',{server_id, server_id});   
    if(response.status == -1){
      button.resetStatus('error');
      setTimeout(() => { alert(response.message) }, 100);
    }
    else{
      button.resetStatus('success');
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
    const selected  = $tr.find('td[data-column="selected"]').text().trim();
    const baseline  = $tr.find('td[data-column="baseline"]').text().trim();
    
    storage.putValue('server', server); // для кнопки Сформировать отчёт

    const $select = $menu.find('.urx-select').data('server_id', server_id).data('sample_id', sample_id).data('created', created);
    const $clear  = $menu.find('.urx-clear').data('server_id', server_id).data('sample_id', sample_id).data('created', created);
    const $delete = $menu.find('.urx-delete').data('server_id', server_id).data('sample_id', sample_id).data('created', created);
    
    const $group   = $menu.find('.urx-group');
    const $ungroup = $menu.find('.urx-ungroup');

    const samples = storage.getArrayValue('samples');

    if(samples.length){
      if(samples.length == 1) menuAction.enableItem($select);
      if(samples.length == 2) menuAction.hideItem($select);
      menuAction.enableItem($clear);
      menuAction.hideItem($delete);
      if(selected) menuAction.enableItem($group);
      // menuAction.hideItem($group);
      menuAction.hideItem($ungroup);
    }
    else{
      menuAction.enableItem($select);
      menuAction.hideItem($clear);
      if(baseline) menuAction.hideItem($delete); else menuAction.enableItem($delete);

      menuAction.hideItem($group);
      if(baseline) menuAction.enableItem($ungroup); else menuAction.hideItem($ungroup);
    }


    // switch(samples.length){
    //   case 2:
    //     menuAction.disableItem($select);
    //     menuAction.enableItem($clear);
    //     if(samples.includes(sample_id)) menuAction.disableItem($delete);
    //     else{
    //       if(ismax == 1) menuAction.disableItem($delete);
    //       else menuAction.enableItem($delete);
    //     }
    //     break;
    //   case 1:
    //     if(samples.includes(sample_id)) {
    //       menuAction.disableItem($select);
    //       menuAction.disableItem($delete);
    //     }
    //     else{
    //       menuAction.enableItem($select);
    //       if(ismax == 1) menuAction.disableItem($delete);
    //       else menuAction.enableItem($delete);
    //     }
    //     menuAction.enableItem($clear);
    //     break;
    //   default:
    //     menuAction.enableItem($select);
    //     menuAction.disableItem($clear);
    //     if(ismax == 1 && total != 1) menuAction.disableItem($delete);
    //     else menuAction.enableItem($delete);
    // }

    menuAction.show();
  });

  // ----------------------------------------------------
  // кнопка "Выбрать снимок"
  $('.ui-menu-item.urx-select').on('click', function(e) {
    e.stopPropagation();
    esc.hide(e);
    storage.putArrayValue('samples', $(this).data('sample_id'), (a, b) => a - b);
    storage.putArrayValue('created', $(this).data('created'), (a, b) => Date.parse(b) - Date.parse(a));
    _samples();
  });
  
  // ----------------------------------------------------
  // кнопка "Очистить выбор"
  $('.ui-menu-item.urx-clear').on('click', function(e) {
    e.stopPropagation();
    esc.hide(e);
    storage.removeValue('samples');
    storage.removeValue('created');
    _samples();
  });

  // ----------------------------------------------------
  // кнопка "Удалить"
  $('.ui-menu-item.urx-delete').on('click', async function(e) {
    e.stopPropagation();
    esc.hide(e);
    if(!confirm('Вы уверены?')) return;

    const button = new Button($(this).parent().prev());
    if(! button.isEnabled()) return;

    const $tr = $(this).parents('tr');
    const server_id = $tr.find('td[data-column="server_id"]').text().trim();
    const sample_id = $tr.find('td[data-column="sample_id"]').text().trim();

    button.setStatus('wait');
    let response = await ajax.get('/ajax/samplesr.py',{server_id: server_id, from: sample_id, to: sample_id});
    if(response.status == -1){
      button.resetStatus('error');
      setTimeout(() => { alert(response.message) }, 0);
    }
    else{
      button.resetStatus('success');
      location.reload();
    }
  });

});
