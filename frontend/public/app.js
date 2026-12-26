'use strict';
const ui = Object.fromEntries([...document.querySelectorAll('[id]')].map(el => [el.id, el]));
const limit = 12;
const number = new Intl.NumberFormat('fa-IR');
const percent = new Intl.NumberFormat('fa-IR', {style:'percent', maximumFractionDigits:1});
let token, timeout, session = 0, page = 0, patients = [], selected;
let listRequest = 0, detailRequest = 0;
const node = (tag, text, cls) => {
  const el = document.createElement(tag);
  if (text != null) el.textContent = text;
  if (cls) el.className = cls;
  return el;
};

function reset(message = '') {
  session++;
  listRequest++;
  detailRequest++;
  token = selected = null;
  clearTimeout(timeout);
  patients = [];
  for (const el of [ui.list, ui.results, ui.subject, ui.who]) el.replaceChildren();
  ui.login.reset();
  ui.search.value = '';
  ui.gate.hidden = false;
  ui.workspace.hidden = ui.exit.hidden = ui.more.hidden = true;
  ui.error.textContent = message;
  ui.login.querySelector('button').disabled = false;
}
function touch() {
  if (!token) return;
  clearTimeout(timeout);
  timeout = setTimeout(() => reset('نشست به دلیل عدم فعالیت بسته شد.'), 15 * 60 * 1000);
}
for (const event of ['pointerdown','keydown']) document.addEventListener(event, touch);
window.addEventListener('pagehide', () => reset());
ui.exit.onclick = () => reset();

async function api(path, body) {
  const current = session;
  const response = await fetch('/api/v1/' + path, {
    method: body ? 'POST' : 'GET', body,
    headers: token ? {Authorization: 'Bearer ' + token} : {},
    cache: 'no-store', credentials: 'omit', redirect: 'error',
    signal: AbortSignal.timeout(20000)
  });
  if (!response.ok) {
    if (current === session && !body && [401,403].includes(response.status)) {
      reset('نشست منقضی شده یا دسترسی ندارید. دوباره وارد شوید.');
    }
    throw new Error('request failed');
  }
  return response.json();
}

ui.login.onsubmit = async event => {
  event.preventDefault();
  const current = ++session;
  const form = new URLSearchParams(new FormData(ui.login));
  ui.login.elements.password.value = '';
  ui.login.querySelector('button').disabled = true;
  ui.error.textContent = 'در حال بررسی حساب…';
  try {
    const auth = await api('auth/login', form);
    if (current !== session) return;
    if (!auth.access_token) throw new Error();
    token = auth.access_token;
    const user = await api('auth/me');
    if (current !== session) return;
    if (!['doctor','admin'].includes(user.role)) return reset('این حساب دسترسی به پنل پزشک ندارد.');
    touch();
    ui.login.reset();
    ui.gate.hidden = true;
    ui.workspace.hidden = ui.exit.hidden = false;
    ui.who.textContent = user.full_name;
    loadPage(0);
  } catch {
    if (current === session) reset('ورود انجام نشد. مشخصات حساب و اتصال را بررسی کنید.');
  }
};

function clearDetail() {
  detailRequest++;
  selected = null;
  ui.subject.replaceChildren();
  ui.results.replaceChildren(node('p','برای مرور نتایج، یک بیمار را انتخاب کنید.'));
  ui.more.hidden = true;
}
const nameOf = p => [p.first_name, p.last_name].join(' ');
function drawList() {
  ui.list.replaceChildren();
  const q = ui.search.value.trim().toLowerCase();
  for (const p of patients) {
    if (!(nameOf(p) + ' ' + p.patient_id).toLowerCase().includes(q)) continue;
    const btn = node('button', nameOf(p));
    btn.append(node('small', 'کد پرونده ' + p.patient_id));
    btn.setAttribute('aria-pressed', String(selected === p.id));
    btn.onclick = () => {
      clearDetail();
      selected = p.id;
      drawList();
      ui.subject.append(node('h2',nameOf(p)), node('p','کد پرونده ' + p.patient_id));
      loadHistory(0);
      if (matchMedia('(max-width:760px)').matches) ui.subject.scrollIntoView();
    };
    ui.list.append(btn);
  }
  if (!ui.list.childElementCount) ui.list.append(node('p', q ? 'موردی پیدا نشد.' : 'پرونده‌ای در دسترس نیست.'));
}
ui.search.oninput = () => {clearDetail();drawList();};
ui.prev.onclick = () => loadPage(page - 1);
ui.next.onclick = () => loadPage(page + 1);
async function loadPage(index) {
  const current = ++listRequest;
  clearDetail();
  patients = [];
  ui.search.value = '';
  ui.search.disabled = ui.prev.disabled = ui.next.disabled = true;
  ui.page.textContent = '';
  ui.list.replaceChildren(node('p','در حال بارگذاری…'));
  try {
    const rows = await api('patients?limit=' + (limit+1) + '&skip=' + index*limit);
    if (current !== listRequest) return;
    if (!Array.isArray(rows) || rows.some(p => !Number.isSafeInteger(p.id))) throw new Error();
    patients = rows.slice(0,limit);
    page = index;
    ui.page.textContent = 'صفحه ' + number.format(page+1);
    ui.search.disabled = false;
    ui.prev.disabled = page === 0;
    ui.next.disabled = rows.length <= limit;
    drawList();
  } catch {
    if (current !== listRequest) return;
    const retry = node('button','تلاش دوباره');
    retry.onclick = () => loadPage(index);
    ui.list.replaceChildren(node('p','دریافت پرونده‌ها ممکن نشد.'),retry);
  }
}

function entry(row) {
  const card = node('section',null,'entry');
  const head = node('div',null,'row');
  const date = new Date(row.created_at);
  head.append(node('h3',row.created_at && Number.isFinite(+date) ? date.toLocaleString('fa-IR') : 'زمان نامشخص'),
    node('small',row.is_reviewed === true ? 'مرور شده' : 'مرور نشده'));
  const warning = node('p','مدل اعتبارسنجی نشده است. این امتیازها فقط برای پژوهش‌اند و نباید مبنای تشخیص یا درمان قرار گیرند.','warning');
  const scores = node('div', null, 'scores');
  for (const [key,label] of [['alzheimer','آلزایمر'],['parkinson','پارکینسون']]) {
    if (!['both',key].includes(row.disease_type)) continue;
    const result = row[key + '_prediction'];
    const item = node('div',null,'score');
    item.append(node('h3','امتیاز مدل · ' + label));
    if (result && [result.risk_score,result.confidence].every(v => Number.isFinite(v) && v >= 0 && v <= 1)) {
      const meter = node('meter');
      meter.value = result.risk_score;
      meter.setAttribute('aria-label',label);
      item.append(node('strong',percent.format(result.risk_score)),meter);
    } else item.append(node('p','نتیجه کامل در دسترس نیست.'));
    scores.append(item);
  }
  if (!scores.childElementCount) scores.append(node('p','نوع نتیجه نامشخص است.'));
  card.append(head,warning,scores,node('small','مدل ' + (row.model_name || 'نامشخص') + ' · نسخه ' + (row.model_version || 'نامشخص')));
  return card;
}

async function loadHistory(offset) {
  const current = ++detailRequest;
  const patient = selected;
  ui.more.hidden = true;
  const status = node('p','در حال دریافت نتایج…');
  ui.results.append(status);
  try {
    const rows = await api('predictions?patient_id=' + patient + '&limit=6&skip=' + offset);
    if (current !== detailRequest) return;
    if (!Array.isArray(rows) || rows.some(row => row.patient_id !== patient)) throw new Error();
    const cards = rows.slice(0,5).map(entry);
    status.remove();
    ui.results.append(...cards);
    if (!rows.length && !offset) ui.results.append(node('p','هیچ نتیجه‌ای ثبت نشده است.'));
    ui.more.textContent = 'نتایج قدیمی‌تر';
    ui.more.hidden = rows.length <= 5;
    ui.more.onclick = () => loadHistory(offset+5);
  } catch {
    if (current !== detailRequest) return;
    status.textContent = 'دریافت نتیجه ممکن نشد.';
    ui.more.textContent = 'تلاش دوباره';
    ui.more.hidden = false;
    ui.more.onclick = () => {status.remove();loadHistory(offset);};
  }
}
