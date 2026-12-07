export default class Storage {
  constructor(){}

  putValue(key, value){
    localStorage.setItem(key, value);
  }

  getValue(key){
    return localStorage.getItem(key);
  }

  putArrayValue(key, value, _sortRule){
    let arr = this.getArrayValue(key);
    if(arr.includes(value)) return;
    arr.push(value);
    arr.sort(_sortRule || function(a, b){});
    localStorage.setItem(key, JSON.stringify(arr));   
  }

  getArrayValue(key){
    return JSON.parse(localStorage.getItem(key)) || [];
  }

  removeValue(key){
    localStorage.removeItem(key);
  }
}
