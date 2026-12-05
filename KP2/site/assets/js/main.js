// Спільні HTTP-запити, відображення тарифів та автентифікація.
const $ = id => document.getElementById(id);
function status(text, error = false) {
    if ($('state')) {
        $('state').textContent = text;
        $('state').className = error ? 'error' : 'muted';
    }
}
async function api(path, method = 'GET', data = null, token = null) {
    const headers = {};
    if (data !== null) headers['Content-Type'] = 'application/json';
    if (token) headers.Authorization = `Bearer ${token}`;
    const response = await fetch('/api' + path, {
        method, headers, body: data === null ? undefined : JSON.stringify(data)
    });
    const result = await response.json();
    if (!response.ok) {
        const detail = result.errors?.[0]?.message;
        throw new Error(detail || result.detail || `HTTP ${response.status}`);
    }
    return result;
}
// textContent замість вставки HTML із БД: текст не стає виконуваним кодом.
function element(tag, text, cls = '') {
    const el = document.createElement(tag);
    el.textContent = text;
    if (cls) el.className = cls;
    return el;
}
function link(text, href, cls) {
    const a = element('a', text, cls); a.href = href; return a;
}
async function loadCatalog() {
    const items = await api('/tariffs');
    const grid = $('tariffs');
    for (const t of items) {
        const card = element('article', '', 'card tariff');
        card.append(element('p',t.category,'eyebrow'), element('h2',t.name), element('p',`${t.speed} Мбіт/с`,'speed'), element('p',t.description));
        const bottom = element('div','','tariff-bottom');
        bottom.append(element('strong',`${t.price} грн/міс.`),link('Детальніше',`tariff.html?id=${t.id}`,'text-link'));
        card.append(bottom); grid.append(card);
    }
    status(items.length ? '' : 'Тарифів поки немає.');
}
async function loadDetail() {
    const id = Number(new URLSearchParams(location.search).get('id') || 1);
    if (!Number.isInteger(id) || id < 1) throw new Error('Некоректний номер тарифу');
    const t = await api(`/tariffs/${id}`);
    const info = element('div','');
    info.append(element('p',t.category,'eyebrow'),element('h1',t.name),element('p',t.description));
    const specs = element('dl','','specs');
    for (const [key,value] of [['Швидкість',`${t.speed} Мбіт/с`],['Абонплата',`${t.price} грн/міс.`]]) {
        const row = element('div',''); row.append(element('dt',key),element('dd',value)); specs.append(row);
    }
    info.append(specs,link('Зареєструватися',`register.html?tariff=${t.id}`,'button'));
    const img = document.createElement('img'); img.src='assets/img/router.svg'; img.alt='Роутер'; img.width=320; img.height=200;
    $('detail').append(info,img); $('detail').hidden=false; status('');
}
async function registerForm() {
    const form = $('register-form');
    const items = await api('/tariffs');
    for (const t of items) {
        const option = element('option',`${t.name} — ${t.speed} Мбіт/с`); option.value=t.id; $('tariff').append(option);
    }
    $('tariff').value=new URLSearchParams(location.search).get('tariff') || '';
    form.querySelector('button').disabled=false; status('');
    form.addEventListener('submit',async event=>{
        event.preventDefault(); const button=form.querySelector('button'); button.disabled=true;
        try {
            status('Реєстрація…');
            await api('/register','POST',{name:$('username').value,email:$('email').value,password:$('password').value,tariff_id:Number($('tariff').value)});
            form.reset(); status('Реєстрацію завершено. Тепер можна увійти.');
        } catch(error) {status(error.message,true);} finally {button.disabled=false;}
    });
}
async function showProfile(token) {
    const user=await api('/me','GET',null,token);
    $('profile-text').textContent=`${user.name} · ${user.email} · роль: ${user.role}`;
    $('profile').hidden=false; $('login-form').hidden=true; status('Вхід успішний.');
}
function loginForm() {
    const form=$('login-form');
    const token=sessionStorage.getItem('netline_token');
    if(token) showProfile(token).catch(()=>{sessionStorage.removeItem('netline_token');status('Увійдіть повторно.',true);});
    form.addEventListener('submit',async event=>{
        event.preventDefault(); const button=form.querySelector('button'); button.disabled=true;
        try {
            status('Вхід…');
            const result=await api('/login','POST',{email:$('email').value,password:$('password').value});
            sessionStorage.setItem('netline_token',result.access_token); form.reset(); await showProfile(result.access_token);
        } catch(error) {status(error.message,true);} finally {button.disabled=false;}
    });
    $('logout').addEventListener('click',()=>{sessionStorage.removeItem('netline_token');$('profile').hidden=true;form.hidden=false;status('Ви вийшли.');});
}
async function init() {
    try {
        if ($('tariffs')) await loadCatalog();
        if ($('detail')) await loadDetail();
        if ($('register-form')) await registerForm();
        if ($('login-form')) loginForm();
    } catch(error) {status(error.message,true);}
}
init();
