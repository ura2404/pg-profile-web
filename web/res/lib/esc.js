export default class Esc {
  constructor(){
    const $this = this;
    window.Urx = { Esc : $this, esc: {} };
    
    // window.esc = {};
    // window.menus = {};

    // закрытие добавленных UI элементов
    $(document).on('keydown', function(e) {
      // console.log(123, e.key, e.keyCode, window.Urx.esc);
      Object.values(window.Urx.esc).forEach(component => {
        // console.log(component);
        if (e.key === "Escape" || e.keyCode === 27) component.hide(e);
      });
      // console.log(window.Urx.esc);
    });

    $(document).on('click', function(e) {
      // console.log(e.target, $(e.target), $(e.target).closest('.ui-modal-overlay').length, $(e.target).hasClass('ui-item-disabled'));
      if($(e.target).closest('.ui-modal-overlay').length || $(e.target).hasClass('ui-item-disabled')) return;
      Object.values(window.Urx.esc).forEach(component => component.hide(e))
      // Object.values(window.Urx.esc).forEach(function(component,index,array){
      //   // console.log(component,index,array);
      //   component.hide(e);
      // });
    }); 
  }

  // init() {
  //   const $this = this;
  //   $(document).on('click',   function(e) {
  //     $this.hide(e);
  //   }); 
  //   return this;
  // }

  hide(e) {
    if ($(e.target).hasClass('ui-item-disabled')) return;
    $('.ui-dropdown-menu').addClass('hidden');
    // $('.ui-modal-overlay').addClass('hidden');
  }

  add(tag, $element) {
    window.Urx.esc[tag] = $element;
  }

  remove(tag){
    delete window.Urx.esc[tag];
  }
}
