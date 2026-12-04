export default class Form {
  constructor($element){
    this.$element = $element;
    this.home = $('meta[name="home"]').attr('content');    
    this.callBack = function(){};
  }

  validator(data){
    this.$element.validate(data);
  }

  submit(e){
    e.preventDefault();
    // this.$element.submit(e);
    this.$element.find('.ui-button-submit').trigger('click');
  }

  reset(){
    this.$element.find('.dynamic-error').empty();   // сбрасываем текст во всех созданных нами контейнерах ошибок  
    this.$element[0].reset();       // полностью очищаем текстовые поля формы
    this.$element.find('input')     // возвращаем инпутам исходный серый цвет бордеров (убираем красный)
      .removeClass('border-red-500 focus:ring-red-500 focus:border-red-500')
      .addClass('border-gray-300 focus:ring-blue-500 focus:border-blue-500')
      .val('');
    
    this.$element.find('input:focus').trigger('blur')

    const validator  = this.$element.validate();
    validator.resetForm();
  }

  setValues(data){
    const $element = this.$element;
    $.each(data, function(key, value) {
      $element.find('input[name="' + key + '"]').data('val', value).val(value);
    });    
  }

  getValue(name){
    return this.$element.find('input[name="' + name + '"]').val();
  }

  focus(name){
    this.$element.find('input[name="' + name + '"]').focus();
  }

}