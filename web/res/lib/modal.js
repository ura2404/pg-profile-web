export default class Modal {
  constructor($element, title=undefined){
    this.$element = $element;
    this.title = title;
    this.cleaned = false;

    let $this = this;

    // Закрытие по клику на крестик или кнопку "Отмена"
    // this.$element.find('.ui-button-close').on('click', () => this.hide());
    this.$element.find('.ui-modal-close').on('click', () => this.hide());

    // Закрытие по клику на серый фон вокруг окна
    // this.$element.on('click', function(e) {
    //   if ($(e.target).is($element)) $this.hide()
    // });

    // esc
    // window.esc[this.$id] = function(e){
    //   if (e.key === "Escape" || e.keyCode === 27){
    //     if (!$element.hasClass('hidden')) $this.hide() // Проверяем, открыто ли окно в данный момент, чтобы не выполнять код вхолостую
    //   }
    // };
  }

  setAction(id, action){
    let $win = $(this.$id);
    let $btn = this.$element.find('.ui-bottom').find('.ui-modal-' + id);
    this.$element.data('ok', $btn);
    if(this.$element.length && typeof action === 'function') $btn.on('click',action);
  }

  // добавление контента
  setContent(content=undefined){
    let $container = $(this.$element).find('.ui-container');
    let $spinner = $(this.$element).find('.ui-spinner');
    $container.prepend(content);
    $spinner.addClass('hidden');
    $container.removeClass('hidden');
  }

  clearContent(){
    let $container = $(this.$element).find('.ui-container');
    let $spinner = $(this.$element).find('.ui-spinner');
    $container.addClass('hidden').empty();
    $spinner.removeClass('hidden');
  }

  setTitle(title){
    this.$element.find('.ui-top .ui-title').text(title);
  } 

  // отрисовка окна
  async show() {
    this.$element.removeClass('hidden');
    $('body').addClass('overflow-hidden'); // запретить прокрутку страницы

    let id = this.$element.attr('id');
    window.Urx.Esc.add(id, this);
  }
 
  // скрытие окна
  async hide(){   
    if(this.$element.length === 0) return;

    if(this.cleaned) this.clearContent();

    this.$element.addClass('hidden');
    $('body').removeClass('overflow-hidden'); // разрешить прокрутку страницы

    // esc
    let id = this.$element.attr('id');
    delete window.Urx.Esc.remove(id);
  }
}
