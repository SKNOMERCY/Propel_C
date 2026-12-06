const API_BASE='/api';
const publicPaths = new Set(['/auth/login/', '/auth/register/', '/jobs/', '/twin/catalog/', '/twin/sample/']);
class ApiClient {
  // "Remember me" keeps the sign-in in localStorage; otherwise it lives in sessionStorage and ends when the browser closes.
  constructor(){this.store=localStorage.getItem('propel_token')?localStorage:(sessionStorage.getItem('propel_token')?sessionStorage:localStorage);this.token=this.store.getItem('propel_token');try{this.user=JSON.parse(this.store.getItem('propel_user')||'null');}catch{this.user=null;}}
  async request(method,path,body=null){
    const headers = {};
    const token = publicPaths.has(path.split('?')[0]) ? null : this.token;
    if (token) headers.Authorization = `Token ${token}`;
    if(body && !(body instanceof FormData))headers['Content-Type']='application/json';
    let res;try{res=await fetch(API_BASE+path,{method,headers,body:body?(body instanceof FormData?body:JSON.stringify(body)):undefined});}
    catch{throw new Error('Could not reach Propel. Check your connection and try again.');}
    if(res.status===429){const wait=Number(res.headers.get('Retry-After'));throw new Error(wait?`Too many requests. Please wait ${wait} seconds and try again.`:'Too many requests. Please wait a moment and try again.');}
    if(res.status===503||res.status===502||res.status===504){throw new Error('Propel is busy right now. Please try again shortly.');}
    let data;try{data=await res.json();}catch{throw new Error('Something went wrong on our side. Please try again shortly.');}
    if(!res.ok){if(res.status===401 && token && this.token===token){this.clearAuth();}const msg=data.error||data.detail||Object.values(data).flat().join(' ');throw new Error(msg||'Request failed.');}
    return data;
  }
  saveAuth(data,remember=true){this.clearStored();this.store=remember?localStorage:sessionStorage;this.token=data.token;this.user=data.user;this.store.setItem('propel_token',data.token);this.store.setItem('propel_user',JSON.stringify(data.user));window.dispatchEvent(new Event('propel-auth'));return data;}
  clearStored(){for(const s of [localStorage,sessionStorage]){s.removeItem('propel_token');s.removeItem('propel_user');}}
  async login(username,password,remember=true){return this.saveAuth(await this.request('POST','/auth/login/',{username,password}),remember);}
  async register(username,email,password,career_goal,remember=true){return this.saveAuth(await this.request('POST','/auth/register/',{username,email,password,career_goal}),remember);}
  async logout(){
    await this.request('POST','/auth/logout/');
    this.clearAuth();
  }
  updateSession({token,user}={}){if(token){this.token=token;this.store.setItem('propel_token',token);}if(user){this.user={...this.user,...user};this.store.setItem('propel_user',JSON.stringify(this.user));}window.dispatchEvent(new Event('propel-auth'));}
  getAccount(){return this.request('GET','/account/');}
  updateAccount(fields){return this.request('PATCH','/account/',fields);}
  clearAuth(){this.token=null;this.user=null;this.clearStored();window.dispatchEvent(new Event('propel-auth'));}
  isLoggedIn(){return !!this.token;}
  getJobs(params={}){return this.request('GET',`/jobs/?${new URLSearchParams(params)}`);}
  scrapeJobs(search_term,location){return this.request('POST','/jobs/scrape/',{search_term,location});}
  getNotifications(){return this.request('GET','/notifications/');}
  getTracker(){return this.request('GET','/tracker/');}
  completeTask(task_id){return this.request('POST','/tracker/complete/',{task_id});}
  sendContact(name,email,subject,message){return this.request('POST','/contact/',{name,email,subject,message});}
}
export const api=new ApiClient();
export const escapeHTML=(v)=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const safeURL=(v)=>{try{const u=new URL(v);return ['https:','http:'].includes(u.protocol)?u.href:'';}catch{return '';}};
