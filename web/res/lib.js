// export let _modal = async function(id, title, buttons){
//   try {
//     let result = await _ajax('form.py', 'GET', { 'template' : 'modal.py' });
//   }
//   catch (error){
//     // На всякий случай ловим непредвиденные ошибки самого JS
//     $table_container.text('Критическая ошибка отправки запроса.');
//     console.error(error);
//   }
//   finally {
//     // В любом случае (успех или ошибка) возвращаем кнопку в рабочее состояние
//     $load_timer_btn.prop('disabled', false);
//   }    
// }



// обработка ESC
window.esc = {};
$(document).on('keydown', function(e) { Object.values(window.esc).forEach(fn => fn(e)); });

export default class Modal3 {
  constructor(id='modal', title=undefined){
    this.id = id;
    this.title = title;
    this.$id = '#' + this.id;
    this.cleaned = false;

    let $win = $(this.$id);
    let $this = this;

    // Закрытие по клику на крестик или кнопку "Отмена"
    $win.find('.urx-action-close').on('click', () => this.hide());

    // Закрытие по клику на серый фон вокруг окна
    $win.on('click', function(e) { if ($(e.target).is(this.$id)) this.hide() });

    // esc
    window.esc[this.$id] = function(e){
      if (e.key === "Escape" || e.keyCode === 27){
        if (!$win.hasClass('hidden')) $this.hide() // Проверяем, открыто ли окно в данный момент, чтобы не выполнять код вхолостую
      }
    };
  }

  setAction(id, action){
    let $win = $(this.$id);
    let $btn = $win.find('.urx-bottom').find('.urx-action-' + id);
    if($btn.length && typeof action === 'function') $btn.on('click',action);
  }

  // добавление контента
  setContent(content=undefined){
    let $container = $(this.$id).find('.urx-container');
    let $spinner = $(this.$id).find('.urx-spinner');
    $container.prepend(content);
    $spinner.addClass('hidden');
    $container.removeClass('hidden');
  }

  clearContent(){
    alert('clearContent');

    let $container = $(this.$id).find('.urx-container');
    let $spinner = $(this.$id).find('.urx-spinner');
    console.log(this, this.$id, $container, $spinner);
    $container.addClass('hidden').empty();
    $spinner.removeClass('hidden');
  }
  // отрисовка окна
  async show() {
    let $win = $(this.$id);
    let $this = this;

    $win.removeClass('hidden');
    $('body').addClass('overflow-hidden'); // запретить прокрутку страницы

    // esc
    window.esc[this.$id] = function(e){
      if (e.key === "Escape" || e.keyCode === 27){
        if (!$win.hasClass('hidden')) $this.hide() // Проверяем, открыто ли окно в данный момент, чтобы не выполнять код вхолостую
      }
    };
  }
 
  // скрытие окна
  async hide(){   
    console.log('click hide');

    let $win = $(this.$id);
    if($win.length === 0) return;

    if(this.cleaned) this.clearContent();

    $win.addClass('hidden');
    $('body').removeClass('overflow-hidden'); // разрешить прокрутку страницы

    // esc
    delete window.esc[this.$id];

    // destroy
    // if(this.destroyed){
    //   this.initable = false;
    //   $win.remove();
    // }
  }
}

/*
export default class Modal {
  constructor(id='modal', title=undefined){
    this.id = id;
    this.title = title;
    this.$id = '#' + this.id;
    this.content = '';
    // console.log('id=', this.id, 'title=', this.title);
}

  init(params={}){
    if(this.initable) return;
    this.destroyed = params.destroyed || false;
    this.buttons   = params.buttons   || {};

    let $win = $(this.$id);
    let $this = this;

    // Закрытие по клику на крестик или кнопку "Отмена"
    $win.find('.urx-action-close').on('click', () => this.hide());

    // Закрытие по клику на серый фон вокруг окна
    $win.on('click', function(e) { if ($(e.target).is($this.$id)) $this.hide() });

    // установка title
    this.set_title(this.title);

    // actions
    for(const [id, data] of Object.entries(this.buttons)) {
      let action = data.action || function(){};
      let $btn = $win.find('.urx-bottom').find('.urx-action-' + id);
      if($btn.length && typeof action === 'function') $btn.on('click',action);
    }
    this.initable = true;
  };

  // async destroy(){
  //   let $win = $(this.$id);
  //   $win.find('.urx-action-close').off('click');
  //   $win.on('click');
  // }

  // установка title
  set_title(title){
    let $win = $(this.$id);
    if(this.title) $win.find('.urx-title').text(title);
  }

  // async load(){
  //   try {
  //     let result = await _ajax('form.py', 'GET', { 'template' : 'modal.py', data : { id: this.id, title: this.title }});
  //     if(result.status == 1) this.content = result.data;
  //   }
  //   catch (error){
  //     $table_container.text('Критическая ошибка отправки запроса.');
  //     console.error(error);
  //   }
  // }

  // async append(){
  //   $('body').append(this.content);
  // }
 
  // remove(){
  //   this.hide();
  //   $('body').remove(this.$id);
  //   delete window.esc[this.$id];
  // }

  // добавление контента
  cont(content=undefined){
    let $container = $(this.$id).find('.urx-container');
    $container.find('.urx-spinner').addClass('hidden');
    $container.prepend(content);
  }

  // удаление контента
  remcont(){
    let $container = $(this.$id).find('.urx-container');
    $container.children().first().remove();
    $container.find('.urx-spinner').removeClass('hidden');
  }

  // отрисовка окна
  async show(content=undefined){
    if(content) this.cont(content);

    let $win = $(this.$id);
    let $this = this;

    $win.removeClass('hidden');
    $('body').addClass('overflow-hidden'); // запретить прокрутку страницы

    // esc
    window.esc[this.$id] = function(e){
      if (e.key === "Escape" || e.keyCode === 27){
        if (!$win.hasClass('hidden')) $this.hide() // Проверяем, открыто ли окно в данный момент, чтобы не выполнять код вхолостую
      }
    };
  }

  // скрытие окна
  hide(){   
    let $win = $(this.$id);
    if($win.length === 0) return;

    this.remcont();

    $win.addClass('hidden');
    $('body').removeClass('overflow-hidden'); // разрешить прокрутку страницы

    // esc
    delete window.esc[this.$id];

    // destroy
    if(this.destroyed){
      this.initable = false;
      $win.remove();
    }
  }

}*/