// export let _ajax = async function(url, method, data){
//   const home = $('meta[name="home"]').attr('content');
//   return new Promise((resolve) => {
//     $.ajax({
//       url: home + '/ajax/' + url,
//       method: method,
//       dataType: 'json',
//       data: data || {},
//       // async: false, 
//       success: function(response) {
//         resolve(response); // Вместо присвоения result возвращаем успешный ответ
//       },
//       error: function(xhr, status, error) {
//         resolve({ status: -1, message: error }); // Возвращаем ошибку в том же формате
//       }
//     });
//   });
// };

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

export default class Ajax {
  constructor(){
    this.home = $('meta[name="home"]').attr('content');    
  }

  async get(url, data) {
    return new Promise((resolve) => {
      $.ajax({
        url: this.home + url,
        method: 'GET',
        dataType: 'json',
        data: data || {},
        // async: false, 
        success: function(response) {
          resolve(response); // Вместо присвоения result возвращаем успешный ответ
        },
        error: function(xhr, status, error) {
          resolve({ status: -1, message: error }); // Возвращаем ошибку в том же формате
        }
      });
    });
  }
}
