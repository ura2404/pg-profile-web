export class Button {
  constructor($element){
    this.$element = $element;
    this.$all = this.$element.find('.ui-button-icon');
    this.$default = this.$all.eq(0);
    this.isAction = this.$element.is('.ui-action-button');
  }

  setEnable(){
    this.$element.data('enabled', true);
  }

  setDisable(){
    this.$element.data('enabled', false);
  }

  isEnabled(){
    const enabled = this.$element.data('enabled');
    return enabled == undefined || enabled == true;
  }

  resetStatus(tag){
    const $current = this.$element.find('.ui-icon-' + tag);
    this.setDisable();
    if(this.isAction) {
      this.$all.addClass('hidden');
      $current.removeClass('hidden');
    }
    setTimeout(() => {
      if(this.isAction){
        this.$all.addClass('hidden');
        this.$default.removeClass('hidden');
      }
      this.setEnable();
    }, 1500);
  }

  setStatus(tag){
    const $current = this.$element.find('.ui-icon-' + tag);
    this.setDisable();
    if(this.isAction) {
      this.$all.addClass('hidden');
      $current.removeClass('hidden');
    }
  }
}
