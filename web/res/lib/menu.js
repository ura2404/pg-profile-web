export default class Menu {
  constructor($element){
    this.$element = $element;
    // this.home = $('meta[name="home"]').attr('content');
  }

  show(){
    if(!this.$element.find('.ui-menu-item:not(.hidden)').length) return;
    let $element = this.$element;
    this.$element.find('.ui-menu-divider').each(function(index, element){
      let before = $(element).attr('data-before').split(',').map(s => `${s}:not(.hidden)`).join(', ');
      let after  = $(element).attr('data-after').split(',').map(s => `${s}:not(.hidden)`).join(', ');

      if($element.find(before).length && $element.find(after).length) $(element).removeClass('hidden');
      else $(element).addClass('hidden');
    });
    this.$element.removeClass('hidden');
    // esc
    let id = this.$element.attr('id');
    window.Urx.Esc.add(id, this);
  }

  hide(){
    this.$element.addClass('hidden');
    // esc
    let id = this.$element.attr('id');
    delete window.Urx.Esc.remove(id);
  }

  hideItem($element){
    $element.filter('.ui-item-enabled').addClass('hidden');
    $element.filter('.ui-item-disabled').addClass('hidden');
  }

  enableItem($element){
    $element.filter('.ui-item-enabled').removeClass('hidden');
    $element.filter('.ui-item-disabled').addClass('hidden');
  }

  disableItem($element){
    $element.filter('.ui-item-enabled').addClass('hidden');
    $element.filter('.ui-item-disabled').removeClass('hidden');
  }
}
