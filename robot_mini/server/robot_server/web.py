"""MODULE web — trang bán hàng + tài khoản khách + quản trị (1 file HTML).
Giao diện kiểu Apple: một khung cuộn, thẻ bo tròn, popup trong trang,
hợp mobile + Windows. JS gọi API JSON của http_api, không chứa khóa nào.
"""
from . import sales

CSS = """
*{box-sizing:border-box}body{margin:0;font-family:-apple-system,'Segoe UI',Roboto,sans-serif;
background:#f5f5f7;color:#1d1d1f}header{position:sticky;top:0;background:rgba(251,251,253,.85);
backdrop-filter:blur(12px);padding:14px 20px;display:flex;justify-content:space-between;
align-items:center;border-bottom:1px solid #d2d2d7;z-index:5}
.logo{font-size:22px;font-weight:700}.wrap{max-width:980px;margin:0 auto;padding:24px 16px 60px}
.hero{text-align:center;padding:48px 10px 20px}.hero h1{font-size:44px;margin:0 0 10px}
.hero p{font-size:19px;color:#6e6e73;max-width:640px;margin:0 auto}
.eyes{font-size:64px;letter-spacing:18px;margin:18px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px;margin:28px 0}
.card{background:#fff;border-radius:18px;padding:22px;box-shadow:0 2px 14px rgba(0,0,0,.06)}
.card h3{margin:0 0 8px}.price{font-size:30px;font-weight:700}
.mut{color:#6e6e73}button{background:#0071e3;color:#fff;border:0;border-radius:980px;
padding:11px 22px;font-size:16px;cursor:pointer}button:hover{background:#0077ed}
button.ghost{background:#e8e8ed;color:#1d1d1f}button.danger{background:#d70015}
input,select{width:100%;padding:12px;border:1px solid #d2d2d7;border-radius:12px;
font-size:16px;margin:6px 0 12px}.modal{position:fixed;inset:0;background:rgba(0,0,0,.4);
display:none;align-items:center;justify-content:center;z-index:9;padding:16px}
.modal .box{background:#fff;border-radius:20px;padding:26px;width:100%;max-width:420px;
max-height:90vh;overflow:auto}.err{color:#d70015;min-height:20px}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:8px;
border-bottom:1px solid #e8e8ed;text-align:left;word-break:break-all}
.bar{height:8px;background:#e8e8ed;border-radius:99px;overflow:hidden}
.bar i{display:block;height:100%;background:#0071e3}
@media(max-width:600px){.hero h1{font-size:32px}}
"""

JS = """
const $=id=>document.getElementById(id);
async function api(path,opt={}){const r=await fetch(path,{headers:{'Content-Type':'application/json',
...(opt.headers||{})},...opt});let d={};try{d=await r.json()}catch(e){}
return{status:r.status,data:d}}
function openModal(id){$(id).style.display='flex'}
function closeModal(id){$(id).style.display='none'}
document.querySelectorAll('.modal').forEach(m=>m.addEventListener('click',
e=>{if(e.target===m)m.style.display='none'}));
let ME=null,PLANS={},PAYPAL=false;
async function loadMe(){const r=await api('/api/me');ME=r.data.user;PLANS=r.data.plans;
PAYPAL=r.data.paypal;$('authBtn').textContent=ME?ME.email:'Đăng nhập';
renderPlans();if(ME)renderRobots()}
function renderPlans(){$('plans').innerHTML=Object.entries(PLANS).map(([k,p])=>`
<div class="card"><h3>${p.name}</h3><div class="price">${p.price_vnd?
p.price_vnd.toLocaleString('vi-VN')+'₫':'Miễn phí'}</div>
<p class="mut">${p.turns.toLocaleString()} lượt nói/tháng${p.price_vnd?' · $'+p.price_usd:''}</p>
${k==='free'?'<button onclick="needAuth()">Đăng ký dùng thử</button>':
`<button onclick="buy('${k}')">${PAYPAL?'Mua bằng PayPal':'Liên hệ mua'}</button>`}
</div>`).join('')}
function needAuth(){if(!ME)openModal('authModal');else
document.getElementById('robots').scrollIntoView({behavior:'smooth'})}
async function doAuth(mode){const r=await api('/api/'+mode,{method:'POST',body:JSON.stringify(
{email:$('email').value,password:$('password').value})});
if(r.status>=400){$('authErr').textContent=r.data.error||'Lỗi';return}
closeModal('authModal');loadMe()}
async function logout(){await api('/api/logout',{method:'POST',body:'{}'});location.reload()}
async function renderRobots(){const r=await api('/api/my/robots');
$('robots').innerHTML='<h2>Robot của tôi</h2>'+(r.data.robots.length?
r.data.robots.map(b=>`<div class="card" style="margin-bottom:12px">
<b>${b.name||b.device_id}</b> <span class="mut">${b.device_id}</span><br>
Gói <b>${PLANS[b.effective_plan].name}</b> · còn ${b.turns_left}/${b.turns_limit} lượt tháng này
${b.locked?' · <span class="err">Đã khóa</span>':''}
<div class="bar"><i style="width:${100*b.turns_left/b.turns_limit}%"></i></div><br>
<button class="ghost" onclick="renameRobot('${b.device_id}')">Đổi tên</button>
<button class="ghost" onclick="forgetRobot('${b.device_id}')">Xóa trí nhớ</button>
<button onclick="buyFor('${b.device_id}')">Nâng gói</button></div>`).join(''):
'<p class="mut">Chưa có robot nào. Thêm bằng mã robot + mã kích hoạt trong hộp.</p>')+
`<div class="card"><h3>Thêm robot</h3>
<input id="devId" placeholder="Mã robot (vd robot-xxxxxx)">
<input id="actCode" placeholder="Mã kích hoạt (MILU-...)">
<div class="err" id="actErr"></div>
<button onclick="activate()">Kích hoạt</button></div>
<p><button class="ghost" onclick="logout()">Đăng xuất</button></p>`}
async function activate(){const r=await api('/api/my/activate',{method:'POST',body:JSON.stringify(
{device_id:$('devId').value,code:$('actCode').value})});
if(r.status>=400){$('actErr').textContent=r.data.error;return}renderRobots()}
async function renameRobot(id){const name=prompt('Tên mới cho robot:');if(!name)return;
await api('/api/my/rename',{method:'POST',body:JSON.stringify({device_id:id,name})});
renderRobots()}
async function forgetRobot(id){if(!confirm('Xóa toàn bộ trí nhớ của robot này?'))return;
await api('/api/my/forget',{method:'POST',body:JSON.stringify({device_id:id})});
alert('Đã xóa trí nhớ')}
let buyDevice='';
function buy(plan){needAuth();if(ME)startBuy(plan)}
function buyFor(id){buyDevice=id;document.getElementById('plans')
.scrollIntoView({behavior:'smooth'})}
async function startBuy(plan){const r=await api('/api/my/order',{method:'POST',
body:JSON.stringify({plan,device_id:buyDevice})});
if(r.data.approve_url)location.href=r.data.approve_url;
else alert(r.data.message||r.data.error||'Liên hệ người bán để mua gói')}
loadMe();
"""

ADMIN_JS = """
const $=id=>document.getElementById(id);
async function api(path,opt={}){const r=await fetch(path,{headers:
{'Content-Type':'application/json','X-Admin-Key':sessionStorage.getItem('ak')||''},
...opt});let d={};try{d=await r.json()}catch(e){}return{status:r.status,data:d}}
async function load(){const r=await api('/api/admin/overview');
if(r.status>=400){$('err').textContent='Sai khóa admin';return}
const d=r.data;$('stats').textContent=`Khách: ${d.users.length} · Robot: ${d.robots.length} · `+
`Lượt dùng tháng này: ${d.robots.reduce((s,b)=>s+b.usage_count,0)}`;
$('users').innerHTML=d.users.map(u=>`<tr><td>${u.id}</td><td>${u.email}</td><td>${u.created_at}</td></tr>`).join('');
$('robots').innerHTML=d.robots.map(b=>`<tr><td>${b.device_id}</td><td>${b.owner_id}</td>
<td>${b.effective_plan}</td><td>${b.usage_count}/${b.turns_limit}</td>
<td>${b.locked?'Khóa':'Mở'}</td><td>
<select id="plan-${b.device_id}">${Object.keys(d.plans).map(p=>
`<option ${p===b.effective_plan?'selected':''}>${p}</option>`).join('')}</select>
<button onclick="setPlan('${b.device_id}')">Đổi gói</button>
<button class="ghost" onclick="setLock('${b.device_id}',${b.locked?0:1})">
${b.locked?'Mở khóa':'Khóa'}</button></td></tr>`).join('');
$('codes').innerHTML=d.codes.map(c=>`<tr><td>${c.code}</td><td>${c.plan}</td>
<td>${c.months}</td><td>${c.used_by?'Đã dùng (khách '+c.used_by+')':'Chưa dùng'}</td></tr>`).join('');
$('orders').innerHTML=d.orders.map(o=>`<tr><td>${o.id}</td><td>${o.user_id}</td>
<td>${o.device_id||''}</td><td>${o.plan}</td><td>$${o.amount_usd}</td><td>${o.status}</td></tr>`).join('')}
async function setPlan(id){await api('/api/admin/plan',{method:'POST',body:JSON.stringify(
{device_id:id,plan:$('plan-'+id).value,months:1})});load()}
async function setLock(id,v){await api('/api/admin/lock',{method:'POST',body:JSON.stringify(
{device_id:id,locked:!!v})});load()}
async function makeCode(){const r=await api('/api/admin/code',{method:'POST',body:JSON.stringify(
{plan:$('codePlan').value,months:+$('codeMonths').value})});
$('newCode').textContent=r.data.code||r.data.error;load()}
async function uploadFw(){const f=$('fwFile').files[0];if(!f)return alert('Chọn file .bin');
const r=await fetch('/api/admin/firmware?version='+$('fwVer').value,{method:'POST',
headers:{'X-Admin-Key':sessionStorage.getItem('ak')||''},body:await f.arrayBuffer()});
alert(r.ok?'Đã phát hành OTA '+$('fwVer').value:'Lỗi phát hành')}
function saveKey(){sessionStorage.setItem('ak',$('ak').value);load()}
if(sessionStorage.getItem('ak'))load();
"""


def landing_page():
    return f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Milu — Robot mini biết nói chuyện</title><style>{CSS}</style></head><body>
<header><div class="logo">🤖 Milu</div>
<button class="ghost" id="authBtn" onclick="needAuth()">Đăng nhập</button></header>
<div class="wrap">
<div class="hero"><div class="eyes">● ●</div>
<h1>Gọi "Milu ơi", là nó trả lời.</h1>
<p>Robot mini để bàn biết nghe, biết nói tiếng Việt, nhớ sở thích của bạn
và tự cập nhật phần mềm qua Wi-Fi. Không cần bấm nút.</p></div>
<div class="grid">
<div class="card"><h3>🎙️ Gọi tên là nghe</h3><p class="mut">Nói chuyện tự nhiên,
hỏi gì đáp nấy, kể chuyện, học tiếng Anh cùng bé.</p></div>
<div class="card"><h3>🧠 Bộ não tự học</h3><p class="mut">Milu nhớ tên, sở thích,
thói quen của từng người trong nhà.</p></div>
<div class="card"><h3>🔄 Tự nâng cấp</h3><p class="mut">Bản mới tự tải qua mạng,
không cần cắm máy tính.</p></div></div>
<h2 style="text-align:center">Gói cước</h2>
<div class="grid" id="plans"></div>
<div id="robots"></div>
<p class="mut" style="text-align:center">Milu — robot mini ESP32-S3, Wi-Fi, giọng nói AI.</p>
</div>
<div class="modal" id="authModal"><div class="box"><h3>Tài khoản Milu</h3>
<input id="email" type="email" placeholder="Email">
<input id="password" type="password" placeholder="Mật khẩu (tối thiểu 6 ký tự)">
<div class="err" id="authErr"></div>
<button onclick="doAuth('login')">Đăng nhập</button>
<button class="ghost" onclick="doAuth('register')">Đăng ký mới</button>
</div></div>
<script>{JS}</script></body></html>"""


def admin_page():
    return f"""<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Quản trị Milu</title><style>{CSS}</style></head><body>
<header><div class="logo">🤖 Quản trị Milu</div></header><div class="wrap">
<div class="card"><h3>Khóa admin</h3>
<input id="ak" type="password" placeholder="ADMIN_KEY trong .env">
<div class="err" id="err"></div><button onclick="saveKey()">Vào quản trị</button>
<p class="mut" id="stats"></p></div>
<div class="card"><h3>Tạo mã kích hoạt</h3>
<select id="codePlan">{''.join(f'<option>{p}</option>' for p in sales.PLANS)}</select>
<input id="codeMonths" type="number" value="1" min="1" placeholder="Số tháng">
<button onclick="makeCode()">Tạo mã</button> <b id="newCode"></b></div>
<div class="card"><h3>Phát hành OTA</h3>
<input id="fwVer" placeholder="Phiên bản, vd 2.8.0">
<input id="fwFile" type="file" accept=".bin">
<button onclick="uploadFw()">Tải firmware.bin lên</button></div>
<div class="card"><h3>Robot khách</h3><table><tr><th>Mã</th><th>Khách</th><th>Gói</th>
<th>Lượt</th><th>Trạng thái</th><th></th></tr><tbody id="robots"></tbody></table></div>
<div class="card"><h3>Khách hàng</h3><table><tr><th>#</th><th>Email</th><th>Ngày</th></tr>
<tbody id="users"></tbody></table></div>
<div class="card"><h3>Mã kích hoạt</h3><table><tr><th>Mã</th><th>Gói</th><th>Tháng</th>
<th>Trạng thái</th></tr><tbody id="codes"></tbody></table></div>
<div class="card"><h3>Đơn hàng</h3><table><tr><th>#</th><th>Khách</th><th>Robot</th>
<th>Gói</th><th>Tiền</th><th>Trạng thái</th></tr><tbody id="orders"></tbody></table></div>
</div><script>{ADMIN_JS}</script></body></html>"""
