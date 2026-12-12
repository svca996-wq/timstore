import sqlite3,os,secrets,datetime,random,string,time,json,traceback,base64,re
from datetime import timedelta
from flask import Flask,request,redirect,session,send_from_directory,Response
from collections import defaultdict
app=Flask(__name__);app.secret_key="tim-shop-2026";app.permanent_session_lifetime=timedelta(days=30)
UPLOAD_FOLDER="uploads";os.makedirs(UPLOAD_FOLDER,exist_ok=True);NL=chr(10)
RL=defaultdict(list);BL={};MAX_REQ=40;BLOCK_TIME=600
ADMIN_USER="admim11";ADMIN_PASS="123456789"
TH_MONTHS={1:"ม.ค.",2:"ก.พ.",3:"มี.ค.",4:"เม.ย.",5:"พ.ค.",6:"มิ.ย.",7:"ก.ค.",8:"ส.ค.",9:"ก.ย.",10:"ต.ค.",11:"พ.ย.",12:"ธ.ค."}
def is_valid_tm_envelope(url):
 s=(url or "").strip()
 return bool(re.match(r"^https?://gift\.truemoney\.com/[a-zA-Z0-9_-]+/?(?:\?.*)?$",s))
def db():
 c=sqlite3.connect("shop.db");c.row_factory=sqlite3.Row;return c
def sf(r,k,d=""):
 try:
  v=r[k];return v if v is not None else d
 except:return d
def cur():
 if 'uid' not in session:return None
 c=db();u=c.execute("SELECT * FROM users WHERE id=?",(session['uid'],)).fetchone();c.close();return u
def is_admin(u):return u and u['username']==ADMIN_USER
def stg():
 c=db()
 try:s=c.execute("SELECT * FROM settings WHERE id=1").fetchone()
 except:s=None
 c.close();return s
def maintenance_page(st):
 sn=sf(st,'shop_name','tim SHOP')
 msg=sf(st,'maintenance_msg','กำลังปิดปรับปรุงระบบและอัปเดตเว็บไซต์ชั่วคราว ขออภัยในความไม่สะดวกครับ')
 return f"""<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>{sn} · ปิดปรับปรุงระบบ</title>
 <link href='https://fonts.googleapis.com/css2?family=Kanit:wght@300;400;500;600;700&display=swap' rel='stylesheet'>
 <style>
 *{{box-sizing:border-box;font-family:'Kanit',sans-serif}}
 body{{margin:0;min-height:100vh;background:#09090b;color:#f4f4f5;display:flex;align-items:center;justify-content:center;padding:18px}}
 .m-card{{width:100%;max-width:440px;background:#121216;border:1px solid #24242b;border-radius:20px;padding:28px 20px;text-align:center}}
 .m-badge{{display:inline-flex;align-items:center;gap:6px;background:rgba(220,38,38,.14);border:1px solid rgba(220,38,38,.4);color:#ef4444;font-size:12px;font-weight:600;padding:5px 12px;border-radius:999px;margin-bottom:14px}}
 h1{{margin:0 0 10px;font-size:22px;font-weight:700}}
 p{{margin:0 0 20px;color:#8e8e98;font-size:14px;line-height:1.65;white-space:pre-line}}
 .m-btn{{display:inline-block;background:#dc2626;color:#fff;padding:10px 20px;border-radius:11px;font-size:13.5px;font-weight:500;text-decoration:none}}
 </style></head><body>
  <div class='m-card'>
   <div class='m-badge'>MAINTENANCE MODE</div>
   <h1>{sn} กำลังอัปเดตระบบ</h1>
   <p>{msg}</p>
   <a href='/login' class='m-btn'>เข้าสู่ระบบแอดมิน</a>
  </div>
 </body></html>""",503
@app.before_request
def dd():
 if request.path.startswith(('/static','/uploads')):return
 ip=request.remote_addr or 'x';now=time.time()
 if ip in BL:
  if now<BL[ip]:return f"<h1>โดนบล็อก รอ {int(BL[ip]-now)} วิ</h1>",429
  del BL[ip]
 RL[ip]=[t for t in RL[ip] if now-t<60];RL[ip].append(now)
 if len(RL[ip])>MAX_REQ:BL[ip]=now+BLOCK_TIME;return "<h1>ยิงเว็บ โดนบล็อก 10 นาที</h1>",429
 if request.path not in ('/login','/register','/logout','/reset-admin-tim123','/welcome'):
  st=stg()
  if st and sf(st,'maintenance_on',0)==1:
   u=cur()
   if not is_admin(u):
    return maintenance_page(st)
@app.errorhandler(500)
def e500(e):tb=traceback.format_exc();print(tb);return f"<h1>error</h1><pre>{tb}</pre>",500
def pp(v):
 try:
  s=str(v).replace(',','').strip()
  if '-' in s:s=s.split('-')[0].strip()
  return float(s) if s not in ('','-') else 0
 except:return 0
def fp(v):
 try:
  f=float(v);return str(int(f)) if f==int(f) else str(f)
 except:return "0"
def fmt_th_date(dt_str):
 try:
  s=str(dt_str or '').strip().replace('T',' ')[:19]
  dt=datetime.datetime.fromisoformat(s)
  return f"{dt.day} {TH_MONTHS.get(dt.month,'')} {dt.year+543}"
 except:return str(dt_str or '-')[:10]
def init():
 c=db()
 T=[("users","id INTEGER PRIMARY KEY, username TEXT UNIQUE, email TEXT DEFAULT '', password TEXT, coin REAL DEFAULT 0, role TEXT DEFAULT 'user', avatar TEXT DEFAULT '', last_login TEXT DEFAULT '', date TEXT"),
    ("zones","id INTEGER PRIMARY KEY, name TEXT, icon TEXT DEFAULT '', order_num INTEGER DEFAULT 0, img TEXT DEFAULT ''"),
    ("categories","id INTEGER PRIMARY KEY, name TEXT UNIQUE, icon TEXT DEFAULT '', order_num INTEGER DEFAULT 0"),
    ("products","id INTEGER PRIMARY KEY, zone_id INTEGER, category_id INTEGER DEFAULT 0, name TEXT, price REAL, agent_price REAL DEFAULT 0, desc TEXT, img TEXT DEFAULT '', stock TEXT DEFAULT '', is_popular INTEGER DEFAULT 1, is_updating INTEGER DEFAULT 0, status_badge TEXT DEFAULT 'safe', date TEXT"),
    ("variants","id INTEGER PRIMARY KEY, product_id INTEGER, name TEXT, price REAL, agent_price REAL DEFAULT 0, stock TEXT DEFAULT '', date TEXT"),
    ("settings","id INTEGER PRIMARY KEY, logo TEXT DEFAULT '', banner TEXT DEFAULT '', news_img TEXT DEFAULT '', shop_name TEXT DEFAULT 'tim SHOP', promptpay TEXT DEFAULT '', truemoney_phone TEXT DEFAULT '', bank_name TEXT DEFAULT 'ธนาคารกสิกรไทย', bank_acc_name TEXT DEFAULT 'แอดมิน tim SHOP', bank_acc_no TEXT DEFAULT '', auto_check INTEGER DEFAULT 1, disc_on INTEGER DEFAULT 0, disc_type TEXT DEFAULT 'percent', disc_val REAL DEFAULT 0, disc_label TEXT DEFAULT 'จัดโปรโมชั่น', disc_start TEXT DEFAULT '', disc_end TEXT DEFAULT '', maintenance_on INTEGER DEFAULT 0, maintenance_msg TEXT DEFAULT 'กำลังปิดปรับปรุงระบบและอัปเดตเว็บไซต์ชั่วคราว ขออภัยในความไม่สะดวกครับ'"),
    ("topups","id INTEGER PRIMARY KEY, username TEXT, amount REAL, method TEXT, slip TEXT DEFAULT '', envelope_link TEXT DEFAULT '', phone TEXT DEFAULT '', status TEXT DEFAULT 'pending', date TEXT"),
    ("credit_codes","id INTEGER PRIMARY KEY, code TEXT UNIQUE, amount REAL, used_by TEXT DEFAULT '', used INTEGER DEFAULT 0"),
    ("agent_keys","id INTEGER PRIMARY KEY, code TEXT UNIQUE, discount INTEGER DEFAULT 10, days INTEGER DEFAULT 30, price REAL DEFAULT 0, created_by TEXT DEFAULT 'admin', used_by TEXT DEFAULT '', used INTEGER DEFAULT 0, date TEXT"),
    ("agents","id INTEGER PRIMARY KEY, username TEXT UNIQUE, discount INTEGER DEFAULT 10, expire TEXT, renewed_cycle TEXT DEFAULT '', date TEXT"),
    ("orders","id INTEGER PRIMARY KEY, username TEXT, product_name TEXT, product_img TEXT DEFAULT '', qty INTEGER, total REAL, codes TEXT, date TEXT"),
    ("notifications","id INTEGER PRIMARY KEY, type TEXT, username TEXT, amount REAL, message TEXT, detail TEXT, link TEXT, is_read INTEGER DEFAULT 0, date TEXT"),
    ("coupons","id INTEGER PRIMARY KEY, code TEXT UNIQUE, value REAL, type TEXT DEFAULT 'percent', max_use INTEGER DEFAULT 0, used INTEGER DEFAULT 0, active INTEGER DEFAULT 1")]
 for n,s in T:c.execute(f"CREATE TABLE IF NOT EXISTS {n}({s})")
 NEED={'users':[('email',"TEXT DEFAULT ''"),('password',"TEXT DEFAULT '1234'"),('coin',"REAL DEFAULT 0"),('role',"TEXT DEFAULT 'user'"),('avatar',"TEXT DEFAULT ''"),('last_login',"TEXT DEFAULT ''"),('date',"TEXT")],
       'zones':[('icon',"TEXT DEFAULT ''"),('order_num',"INTEGER DEFAULT 0"),('img',"TEXT DEFAULT ''")],
       'categories':[('icon',"TEXT DEFAULT ''"),('order_num',"INTEGER DEFAULT 0")],
       'products':[('category_id',"INTEGER DEFAULT 0"),('agent_price',"REAL DEFAULT 0"),('desc',"TEXT DEFAULT ''"),('img',"TEXT DEFAULT ''"),('stock',"TEXT DEFAULT ''"),('is_popular',"INTEGER DEFAULT 1"),('is_updating',"INTEGER DEFAULT 0"),('status_badge',"TEXT DEFAULT 'safe'"),('date',"TEXT")],
       'variants':[('agent_price',"REAL DEFAULT 0"),('stock',"TEXT DEFAULT ''"),('date',"TEXT")],
       'settings':[('logo',"TEXT DEFAULT ''"),('banner',"TEXT DEFAULT ''"),('news_img',"TEXT DEFAULT ''"),('shop_name',"TEXT DEFAULT 'tim SHOP'"),('promptpay',"TEXT DEFAULT ''"),('truemoney_phone',"TEXT DEFAULT ''"),('bank_name',"TEXT DEFAULT 'ธนาคารกสิกรไทย'"),('bank_acc_name',"TEXT DEFAULT 'แอดมิน tim SHOP'"),('bank_acc_no',"TEXT DEFAULT ''"),('auto_check',"INTEGER DEFAULT 1"),('disc_on',"INTEGER DEFAULT 0"),('disc_type',"TEXT DEFAULT 'percent'"),('disc_val',"REAL DEFAULT 0"),('disc_label',"TEXT DEFAULT 'จัดโปรโมชั่น'"),('disc_start',"TEXT DEFAULT ''"),('disc_end',"TEXT DEFAULT ''"),('maintenance_on',"INTEGER DEFAULT 0"),('maintenance_msg',"TEXT DEFAULT 'กำลังปิดปรับปรุงระบบและอัปเดตเว็บไซต์ชั่วคราว ขออภัยในความไม่สะดวกครับ'")],
       'topups':[('slip',"TEXT DEFAULT ''"),('envelope_link',"TEXT DEFAULT ''"),('phone',"TEXT DEFAULT ''"),('status',"TEXT DEFAULT 'pending'")],
       'credit_codes':[('used_by',"TEXT DEFAULT ''"),('used',"INTEGER DEFAULT 0")],
       'agent_keys':[('discount',"INTEGER DEFAULT 10"),('days',"INTEGER DEFAULT 30"),('price',"REAL DEFAULT 0")],
       'agents':[('renewed_cycle',"TEXT DEFAULT ''")],
       'orders':[('product_img',"TEXT DEFAULT ''")],
       'coupons':[('type',"TEXT DEFAULT 'percent'"),('max_use',"INTEGER DEFAULT 0"),('used',"INTEGER DEFAULT 0"),('active',"INTEGER DEFAULT 1")]}
 for tbl,cols in NEED.items():
  try:
   have=[r[1] for r in c.execute(f"PRAGMA table_info({tbl})").fetchall()]
   for col,typ in cols:
    if col not in have:c.execute(f"ALTER TABLE {tbl} ADD COLUMN {col} {typ}")
  except:pass
 if not c.execute("SELECT * FROM categories").fetchone():
  for idx,(nm,ic) in enumerate([("สินค้าทั่วไป","box"),("ไอดีเกม","gamepad-2"),("สคริปต์ / ตัวรัน","zap")]):
   try:c.execute("INSERT OR IGNORE INTO categories(name,icon,order_num) VALUES(?,?,?)",(nm,ic,idx))
   except:pass
 if not c.execute("SELECT * FROM settings WHERE id=1").fetchone():c.execute("INSERT INTO settings(id,shop_name) VALUES(1,'tim SHOP')")
 if not c.execute("SELECT * FROM users WHERE username=?",(ADMIN_USER,)).fetchone():c.execute("INSERT INTO users(username,email,password,coin,role,last_login,date) VALUES(?,?,?,999999,'owner',?,?)",(ADMIN_USER,"",ADMIN_PASS,str(datetime.datetime.now()),str(datetime.datetime.now())))
 else:c.execute("UPDATE users SET password=?, role='owner', coin=999999 WHERE username=?",(ADMIN_PASS,ADMIN_USER))
 c.execute("UPDATE users SET role='user' WHERE username!=? AND role IN ('admin','owner')",(ADMIN_USER,))
 c.commit();c.close()

def role_th(role):
 m={'owner':'เจ้าของร้าน','admin':'แอดมิน','agent':'ตัวแทน','user':'Member'}
 return m.get(str(role or 'user').lower(),'Member')

def user_badges_html(u,ag=None):
 if not u:return ""
 r_raw=str(sf(u,'role','user')).lower()
 main_lbl='Member' if r_raw in ('user','agent') else role_th(r_raw)
 h=f"<span class='role-pill'><i data-lucide='user' size='11'></i> {main_lbl}</span>"
 if ag or r_raw=='agent':
  h+="<span class='agent-pill'><i data-lucide='users' size='11'></i> Reseller</span>"
 return f"<div class='badge-row'>{h}</div>"

def agent_7d_topup(c,username):
 try:
  cutoff=(datetime.datetime.now()-datetime.timedelta(days=7)).isoformat(' ')
  rows=c.execute("SELECT amount, date FROM topups WHERE username=? AND status='approved'",(username,)).fetchall()
  tot=0.0
  for r in rows:
   dt_s=str(sf(r,'date','')).replace('T',' ')[:19]
   if not dt_s or dt_s>=cutoff[:19]:
    tot+=float(sf(r,'amount',0) or 0)
  return tot
 except:return 0.0

def check_auto_renew_agent(c,username):
 ag=c.execute("SELECT * FROM agents WHERE username=?",(username,)).fetchone()
 if not ag:return False
 top7=agent_7d_topup(c,username)
 if top7<50.0:return False
 now=datetime.datetime.now()
 cycle_tag=now.strftime("%Y-W%W")
 if sf(ag,'renewed_cycle','')==cycle_tag:return False
 base_dt=now
 try:
  exp_s=str(sf(ag,'expire','')).strip()
  if exp_s:
   exp_dt=datetime.datetime.fromisoformat(exp_s)
   if exp_dt>now:base_dt=exp_dt
 except:pass
 new_exp=(base_dt+datetime.timedelta(days=7)).isoformat(' ')
 c.execute("UPDATE agents SET expire=?, renewed_cycle=? WHERE username=?",(new_exp,cycle_tag,username))
 u_row=c.execute("SELECT role FROM users WHERE username=?",(username,)).fetchone()
 if u_row and str(sf(u_row,'role','user')).lower()=='user':
  c.execute("UPDATE users SET role='agent' WHERE username=?",(username,))
 c.commit()
 return True

def active_agent(c,u):
 if not u:return None
 check_auto_renew_agent(c,u['username'])
 ag=c.execute("SELECT * FROM agents WHERE username=?",(u['username'],)).fetchone()
 u_role=str(sf(u,'role','user')).lower()
 if not ag:
  if u_role=='agent':
   c.execute("UPDATE users SET role='user' WHERE username=? AND role='agent'",(u['username'],));c.commit()
  return None
 try:
  exp=str(sf(ag,'expire','')).strip()
  if exp and datetime.datetime.fromisoformat(exp)<datetime.datetime.now():
   if u_role=='agent':
    c.execute("UPDATE users SET role='user' WHERE username=? AND role='agent'",(u['username'],));c.commit()
   return None
 except:pass
 if u_role=='user':
  c.execute("UPDATE users SET role='agent' WHERE username=?",(u['username'],));c.commit()
 return ag

def agent_rem_text(ag):
 if not ag:return "0 วัน 0 ชม. 0 น. 0 วิ"
 try:
  exp=str(sf(ag,'expire','')).strip()
  if not exp:return "ถาวร"
  diff=datetime.datetime.fromisoformat(exp)-datetime.datetime.now()
  if diff.total_seconds()<=0:return "0 วัน 0 ชม. 0 น. 0 วิ"
  days=diff.days
  hrs=diff.seconds//3600
  mins=(diff.seconds%3600)//60
  secs=diff.seconds%60
  if days>0:return f"{days} วัน {hrs} ชม. {mins} น. {secs} วิ"
  return f"{hrs} ชม. {mins} น. {secs} วิ"
 except:return "-"

def agent_countdown_html(ag, cls="", style=""):
 if not ag:return f"<span class='{cls}' style='{style}'>0 วัน 0 ชม. 0 น. 0 วิ</span>"
 exp=str(sf(ag,'expire','')).strip()
 if not exp:return f"<span class='{cls}' style='{style}'>ถาวร</span>"
 try:
  exp_iso=datetime.datetime.fromisoformat(exp).isoformat(timespec='seconds')
 except:
  exp_iso=exp.replace(' ','T')[:19]
 return f"<span class='agent-countdown {cls}' data-expire='{exp_iso}' style='{style}'>{agent_rem_text(ag)}</span>"

def noti(t,u,a,m,d="",l="/admin"):
 c=db();c.execute("INSERT INTO notifications(type,username,amount,message,detail,link,is_read,date) VALUES(?,?,?,?,?,?,0,?)",(t,u,a,m,d,l,str(datetime.datetime.now())));c.commit();c.close()

def unread():
 c=db()
 try:n=c.execute("SELECT COUNT(*) FROM notifications WHERE is_read=0").fetchone()[0]
 except:n=0
 c.close();return n

def up(f):
 if f and f.filename:
  fn=secrets.token_hex(4)+"_"+os.path.basename(f.filename);f.save(os.path.join(UPLOAD_FOLDER,fn));return fn
 return ""

def build_backup_payload(c=None):
 own_conn=False
 if c is None:
  c=db();own_conn=True
 data={'saved_at':str(datetime.datetime.now()),'files':{}}
 for t in ['settings','categories','zones','products','variants','coupons','credit_codes','agent_keys','agents','topups']:
  data[t]=[dict(r) for r in c.execute(f"SELECT * FROM {t}").fetchall()]
 if own_conn:
  c.close()
 for fn in os.listdir(UPLOAD_FOLDER):
  fpth=os.path.join(UPLOAD_FOLDER,fn)
  if os.path.isfile(fpth):
   try:
    with open(fpth,'rb') as rf:data['files'][fn]=base64.b64encode(rf.read()).decode('ascii')
   except:pass
 return json.dumps(data,ensure_ascii=False)

def write_auto_backup(c=None):
 js=build_backup_payload(c)
 for target in ['backup_timshop.json','/sdcard/Download/backup_timshop.json']:
  try:
   if os.path.dirname(target) and not os.path.exists(os.path.dirname(target)):continue
   with open(target,'w',encoding='utf-8') as f:f.write(js)
  except:pass
 return js

def is_store_promo_active(st=None):
 if st is None:st=stg()
 if not st or sf(st,'disc_on',0)!=1:return False
 val=float(sf(st,'disc_val',0) or 0)
 if val<=0:return False
 now=datetime.datetime.now()
 d_start=str(sf(st,'disc_start','')).strip()
 d_end=str(sf(st,'disc_end','')).strip()
 if d_start:
  try:
   if now<datetime.datetime.fromisoformat(d_start):return False
  except:pass
 if d_end:
  try:
   if now>datetime.datetime.fromisoformat(d_end):return False
  except:pass
 return True

def disc_price(price,ag=None):
 if ag:
  try:
   pct=float(sf(ag,'discount',0) or 0)
   if pct>0:return max(0,round(float(price)*(100-pct)/100,2))
  except:pass
  return round(float(price),2)
 try:
  st=stg()
  if not is_store_promo_active(st):return float(price)
  typ=sf(st,'disc_type','percent');val=float(sf(st,'disc_val',0) or 0)
  if typ=='percent':return max(0,round(float(price)*(100-val)/100,2))
  if typ=='baht':return max(0,round(float(price)-val,2))
 except:pass
 return float(price)

def disc_label():
 try:
  st=stg()
  if not is_store_promo_active(st):return ""
  lbl=sf(st,'disc_label','จัดโปรโมชั่น') or 'จัดโปรโมชั่น'
  return f"{lbl} ลด {fp(sf(st,'disc_val',0))} {'%' if sf(st,'disc_type','percent')=='percent' else 'บาท'}"
 except:return ""

def prod_stock_count(c,pid):
 stk=[x for x in sf(c.execute("SELECT stock FROM products WHERE id=?",(pid,)).fetchone(),'stock','').split(NL) if x.strip()]
 if stk:return len(stk)
 vs=c.execute("SELECT stock FROM variants WHERE product_id=?",(pid,)).fetchall()
 if vs:
  return sum(len([x for x in sf(v,'stock','').split(NL) if x.strip()]) for v in vs)
 return 0

def prod_sold_count(c,prod_name):
 try:
  nm=str(prod_name or '').strip()
  if not nm:return 0
  r=c.execute("SELECT COALESCE(SUM(qty),0) FROM orders WHERE product_name=? OR product_name LIKE ?",(nm,f"{nm} - %")).fetchone()
  return int(float(r[0] or 0))
 except:return 0

def item_agent_price(row, base_price):
 try:
  ap=float(sf(row,'agent_price',0) or 0)
  if ap>0:return round(ap,2)
 except:pass
 return None

def resolve_item_price(row, base_price, ag=None):
 bp=float(base_price or 0)
 if ag:
  ap=item_agent_price(row,bp)
  if ap is not None:return ap
  try:
   pct=float(sf(ag,'discount',0) or 0)
   if pct>0:return max(0,round(bp*(100-pct)/100,2))
  except:pass
  return round(bp,2)
 return disc_price(bp,ag)

def prod_agent_badge_text(c,p):
 try:
  vs=c.execute("SELECT price, agent_price FROM variants WHERE product_id=?",(p['id'],)).fetchall()
  if vs:
   ag_vals=[]
   for v in vs:
    ap=item_agent_price(v,v['price'])
    if ap is not None:ag_vals.append(ap)
   if ag_vals:
    lo,hi=min(ag_vals),max(ag_vals)
    return f"฿{fp(lo)} - ฿{fp(hi)}" if lo!=hi else f"฿{fp(lo)}"
  ap=item_agent_price(p,p['price'])
  if ap is not None:return f"฿{fp(ap)}"
 except:pass
 return ""

def prod_price_min_text(c,p,ag=None):
 vs=c.execute("SELECT * FROM variants WHERE product_id=?",(p['id'],)).fetchall()
 if vs:
  prices=[resolve_item_price(v,v['price'],ag) for v in vs]
  lo,hi=min(prices),max(prices)
  if lo!=hi:return f"เริ่ม <strong>฿{fp(lo)}</strong>"
  return f"<strong>฿{fp(lo)}</strong>"
 return f"<strong>฿{fp(resolve_item_price(p,p['price'],ag))}</strong>"

def render_prod_card(c,p,ag=None,st=None):
 cnt=prod_stock_count(c,p['id'])
 sold_cnt=prod_sold_count(c,p['name'])
 st_badge=str(sf(p,'status_badge','safe') or 'safe').lower()
 is_upd=(int(sf(p,'is_updating',0) or 0)==1) or (st_badge=='updating')
 is_pop=(int(sf(p,'is_popular',1) or 0)==1)
 is_out=(cnt<=0 and not is_upd)
 pr_html=prod_price_min_text(c,p,ag)
 ag_txt=prod_agent_badge_text(c,p) if ag else ""
 im=sf(p,'img','')
 promo_active=is_store_promo_active(st)
 promo_tag_txt=sf(st,'disc_label','จัดโปรโมชั่น') if promo_active else ""

 hot_badge=""
 if is_upd:
  hot_badge="<div class='badge-hot' style='background:#d97706'><i data-lucide='refresh-cw' size='11'></i> กำลังอัปเดต</div>"
 elif st_badge=='safe':
  hot_badge="<div class='badge-hot' style='background:#16a34a'><i data-lucide='shield-check' size='11'></i> ปลอดภัย</div>"
 elif promo_active and promo_tag_txt:
  hot_badge=f"<div class='badge-hot'><i data-lucide='tag' size='11'></i> {promo_tag_txt}</div>"
 elif is_pop and not is_out:
  hot_badge="<div class='badge-hot'><i data-lucide='flame' size='11'></i> ยอดนิยม</div>"

 img_filter="filter:grayscale(1) brightness(0.38);" if (is_out or is_upd) else ""
 img_el=f"<img src='/uploads/{im}' alt='{p['name']}' style='{img_filter}'>" if im else f"<div style='width:100%;height:100%;display:flex;align-items:center;justify-content:center;color:var(--text-muted);{img_filter}'><i data-lucide='package' size='34'></i></div>"

 overlay_el=""
 if is_upd:
  overlay_el="""
  <div class='thumb-overlay'>
   <i data-lucide='refresh-cw' size='26' style='color:#f59e0b'></i>
   <div style='font-size:13.5px;font-weight:600;color:#f59e0b'>กำลังอัปเดต</div>
   <div style='font-size:11px;color:#a1a1aa'>โปรดรอสักครู่</div>
  </div>
  """
 elif is_out:
  overlay_el="""
  <div class='thumb-overlay'>
   <i data-lucide='package-x' size='26' style='color:var(--primary)'></i>
   <div style='font-size:13.5px;font-weight:600;color:var(--primary)'>สินค้าหมด</div>
   <div style='font-size:11px;color:#a1a1aa'>รอเติมสต็อก</div>
  </div>
  """

 ag_badge=f"<div class='ag-chip'><span>ตัวแทน</span><b>{ag_txt}</b></div>" if ag_txt else ""

 if is_upd:
  btn_html="<button type='button' class='btn-detail disabled'><i data-lucide='refresh-cw' size='13'></i> กำลังอัปเดต</button>"
 elif is_out:
  btn_html="<button type='button' class='btn-detail disabled'><i data-lucide='package-x' size='13'></i> สินค้าหมด</button>"
 else:
  btn_html=f"<a href='/product/{p['id']}' class='btn-detail'>รายละเอียด <i data-lucide='chevron-right' size='14'></i></a>"

 return f"""
 <div class='product-card'>
  {hot_badge}
  <div class='product-thumb'>
   {img_el}
   {overlay_el}
  </div>
  <div class='product-name'>{p['name']}</div>
  <div class='product-price'>{pr_html}</div>
  {ag_badge}
  <div class='product-stock'>คงเหลือ {cnt:,} | ขายแล้ว <span class='sold'>{sold_cnt:,}</span></div>
  {btn_html}
 </div>
 """

def time_ago_th(dt_str):
 try:
  s=str(dt_str or '').strip().replace('T',' ')[:19]
  dt=datetime.datetime.fromisoformat(s)
  diff=max(1,int((datetime.datetime.now()-dt).total_seconds()))
  if diff<60:return f"เมื่อ {diff} วินาทีที่แล้ว"
  if diff<3600:return f"เมื่อ {diff//60} นาทีที่แล้ว"
  if diff<86400:return f"เมื่อ {diff//3600} ชั่วโมงที่แล้ว"
  return f"เมื่อ {diff//86400} วันที่แล้ว"
 except:return "เมื่อสักครู่"

def mask_user(un):
 s=str(un or 'user').strip()
 if len(s)<=2:return s+"***"
 return s[:3]+"***"

EFFECT_HTML_JS = """
<canvas id='fxCanvas' style='position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:9999'></canvas>
<script>
(function(){
 const cv = document.getElementById('fxCanvas');
 if(!cv) return;
 const ctx = cv.getContext('2d');
 let W = cv.width = window.innerWidth;
 let H = cv.height = window.innerHeight;
 window.addEventListener('resize', () => {
  W = cv.width = window.innerWidth;
  H = cv.height = window.innerHeight;
 });

 const sakuraSvg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">
  <defs>
   <radialGradient id="sg" cx="50%" cy="50%" r="50%">
    <stop offset="0%" stop-color="#f472b6"/>
    <stop offset="45%" stop-color="#f9a8d4"/>
    <stop offset="100%" stop-color="#fbcfe8"/>
   </radialGradient>
  </defs>
  <g transform="translate(50,50)">
   <g transform="rotate(0)"><path d="M0,-6 C-12,-22 -22,-38 -8,-46 C-3,-49 -1,-43 0,-39 C1,-43 3,-49 8,-46 C22,-38 12,-22 0,-6 Z" fill="url(#sg)"/></g>
   <g transform="rotate(72)"><path d="M0,-6 C-12,-22 -22,-38 -8,-46 C-3,-49 -1,-43 0,-39 C1,-43 3,-49 8,-46 C22,-38 12,-22 0,-6 Z" fill="url(#sg)"/></g>
   <g transform="rotate(144)"><path d="M0,-6 C-12,-22 -22,-38 -8,-46 C-3,-49 -1,-43 0,-39 C1,-43 3,-49 8,-46 C22,-38 12,-22 0,-6 Z" fill="url(#sg)"/></g>
   <g transform="rotate(216)"><path d="M0,-6 C-12,-22 -22,-38 -8,-46 C-3,-49 -1,-43 0,-39 C1,-43 3,-49 8,-46 C22,-38 12,-22 0,-6 Z" fill="url(#sg)"/></g>
   <g transform="rotate(288)"><path d="M0,-6 C-12,-22 -22,-38 -8,-46 C-3,-49 -1,-43 0,-39 C1,-43 3,-49 8,-46 C22,-38 12,-22 0,-6 Z" fill="url(#sg)"/></g>
   <circle cx="0" cy="0" r="6" fill="#be185d" opacity="0.75"/>
   <g stroke="#be185d" stroke-width="1.3" stroke-linecap="round">
    <line x1="0" y1="0" x2="0" y2="-13"/><circle cx="0" cy="-14" r="1.4" fill="#be185d"/>
    <line x1="0" y1="0" x2="12" y2="-4"/><circle cx="13" cy="-4" r="1.4" fill="#be185d"/>
    <line x1="0" y1="0" x2="8" y2="11"/><circle cx="8" cy="12" r="1.4" fill="#be185d"/>
    <line x1="0" y1="0" x2="-8" y2="11"/><circle cx="-8" cy="12" r="1.4" fill="#be185d"/>
    <line x1="0" y1="0" x2="-12" y2="-4"/><circle cx="-13" cy="-4" r="1.4" fill="#be185d"/>
   </g>
  </g>
 </svg>`;
 const sakuraImg = new Image();
 sakuraImg.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(sakuraSvg);

 let mode = localStorage.getItem('tim_fx_mode') || 'sakura';
 let particles = [];

 function spawn(initY){
  if(mode === 'snow'){
   return {
    x: Math.random() * W,
    y: initY ? Math.random() * H : -15,
    r: 1.8 + Math.random() * 3.4,
    vy: 0.7 + Math.random() * 1.4,
    vx: (Math.random() - 0.5) * 0.5,
    sway: Math.random() * Math.PI * 2,
    swaySpd: 0.015 + Math.random() * 0.02,
    alpha: 0.55 + Math.random() * 0.45
   };
  }
  return {
   x: Math.random() * W,
   y: initY ? Math.random() * H : -30,
   size: 16 + Math.random() * 14,
   vy: 0.85 + Math.random() * 1.25,
   vx: -0.35 + Math.random() * 0.7,
   rot: Math.random() * Math.PI * 2,
   vrot: (Math.random() - 0.5) * 0.035,
   sway: Math.random() * Math.PI * 2,
   swaySpd: 0.018 + Math.random() * 0.02,
   alpha: 0.78 + Math.random() * 0.22
  };
 }

 function rebuild(){
  particles = [];
  if(mode === 'off'){
   ctx.clearRect(0, 0, W, H);
   return;
  }
  const count = mode === 'snow' ? 65 : 26;
  for(let i = 0; i < count; i++) particles.push(spawn(true));
 }

 function loop(){
  if(mode !== 'off'){
   ctx.clearRect(0, 0, W, H);
   for(let i = 0; i < particles.length; i++){
    const p = particles[i];
    p.sway += p.swaySpd;
    p.y += p.vy;
    p.x += p.vx + Math.sin(p.sway) * 0.65;
    if(p.y > H + 35 || p.x < -40 || p.x > W + 40){
     particles[i] = spawn(false);
     continue;
    }
    ctx.save();
    ctx.globalAlpha = p.alpha;
    if(mode === 'snow'){
     ctx.beginPath();
     ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
     ctx.fillStyle = '#ffffff';
     ctx.shadowColor = 'rgba(255,255,255,0.8)';
     ctx.shadowBlur = 6;
     ctx.fill();
    } else if(sakuraImg.complete){
     p.rot += p.vrot;
     ctx.translate(p.x, p.y);
     ctx.rotate(p.rot);
     ctx.drawImage(sakuraImg, -p.size / 2, -p.size / 2, p.size, p.size);
    }
    ctx.restore();
   }
  }
  requestAnimationFrame(loop);
 }

 rebuild();
 loop();
})();
</script>
"""

def base(body, active_nav="home"):
 u=cur();st=stg();sn=sf(st,'shop_name','tim SHOP');lg=sf(st,'logo','');news_im=sf(st,'news_img','')
 lh=f"<img src='/uploads/{lg}' alt='Logo'>" if lg else "<div class='logo-fallback'>TS</div>"
 if u:
  c_ag=db();ag_side=active_agent(c_ag,u);c_ag.close()
  av=sf(u,'avatar','')
  ah=f"<img src='/uploads/{av}' style='width:44px;height:44px;border-radius:50%;object-fit:cover;border:2px solid var(--primary)'>" if av else "<div style='width:44px;height:44px;border-radius:50%;background:var(--primary-soft);border:1px solid var(--primary);display:flex;align-items:center;justify-content:center;color:var(--primary)'><i data-lucide='user' size='20'></i></div>"
  top_user_pill=f"<a href='/profile' class='coin-pill'><i data-lucide='wallet' size='14' style='color:var(--primary)'></i><span>฿{fp(u['coin'])}</span></a>"
  ag_side_row=f"<div class='side-ag-bar'><span><i data-lucide='users' size='12'></i> ตัวแทน</span>{agent_countdown_html(ag_side)}</div>" if ag_side else ""
  su=f"""
  <div class='side-user-card'>
   {ah}
   <div style='flex:1;min-width:0'>
    <div style='font-weight:700;font-size:15px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{u['username'].upper()}</div>
    {user_badges_html(u,ag_side)}
    {ag_side_row}
   </div>
  </div>
  <div class='side-bal-card'>
   <div>
    <div style='font-size:11px;color:var(--text-muted)'>ยอดเงินคงเหลือ</div>
    <div style='font-size:20px;font-weight:700;color:var(--primary)'>฿{float(u['coin']):.2f}</div>
   </div>
   <a href='/topup' class='btn-red' style='padding:8px 12px;font-size:12.5px'><i data-lucide='plus' size='14'></i> เติมเงิน</a>
  </div>
  """
 else:
  top_user_pill="<a href='/login' class='coin-pill' style='border-color:var(--primary);color:var(--primary)'><i data-lucide='log-in' size='14'></i><span>เข้าสู่ระบบ</span></a>"
  su="<div class='side-user-card'><div style='font-size:13.5px;color:var(--text-muted)'>ยังไม่ได้เข้าสู่ระบบ<br><a href='/login' style='color:var(--primary);font-weight:600'>เข้าสู่ระบบ</a> · <a href='/register' style='color:var(--text-main);font-weight:600'>สมัครสมาชิก</a></div></div>"

 bell="";admin_menu=""
 if is_admin(u):
  n=unread()
  badge=f"<span id='bell-badge' class='noti-dot'>{n}</span>" if n>0 else "<span id='bell-badge' class='noti-dot' style='display:none'>0</span>"
  bell=f"<a href='/notifications' class='icon-btn' style='position:relative' title='แจ้งเตือน'><i data-lucide='bell' size='17'></i>{badge}</a>"
  admin_menu="<a class='m-card active-red' href='/admin'><div class='m-ico'><i data-lucide='shield' size='17'></i></div><div><div class='m-t'>แผงผู้ดูแลระบบ</div><div class='m-s'>จัดการสินค้า สต็อก และตั้งค่าร้าน</div></div></a><a class='m-card' href='/notifications'><div class='m-ico'><i data-lucide='bell' size='17'></i></div><div><div class='m-t'>แจ้งเตือนระบบ</div><div class='m-s'>รายการสั่งซื้อและเติมเงินใหม่</div></div></a>"

 maint_banner="<div class='alert-bar warn'><i data-lucide='alert-triangle' size='15'></i> โหมดปิดปรับปรุงเว็บไซต์กำลังเปิดอยู่ (แอดมินเห็นได้คนเดียว)</div>" if (is_admin(u) and sf(st,'maintenance_on',0)==1) else ""
 disc=disc_label()
 disc_bar=f"<div class='alert-bar promo'><i data-lucide='tag' size='15'></i> {disc}</div>" if disc else ""

 news_modal_html=""
 if active_nav=="home" and news_im:
  news_modal_html=f"""
  <div class='modal-backdrop open' id='newsModal' style='align-items:center;padding:16px' onclick="if(event.target===this)closeNewsModal()">
   <div class='modal-sheet' style='border-radius:18px;max-width:420px'>
    <div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:12px'>
     <div style='display:flex;align-items:center;gap:8px;font-weight:600;font-size:15px'>
      <span class='section-icon'><i data-lucide='megaphone' size='15'></i></span>
      <span>ข่าวสารและกิจกรรม</span>
     </div>
     <button type='button' class='icon-btn' onclick='closeNewsModal()'><i data-lucide='x' size='17'></i></button>
    </div>
    <div style='border-radius:12px;overflow:hidden;border:1px solid var(--border);margin-bottom:14px;background:#09090b'>
     <img src='/uploads/{news_im}' alt='News' style='width:100%;max-height:360px;object-fit:contain;display:block;margin:0 auto'>
    </div>
    <label style='display:flex;align-items:center;gap:8px;font-size:13px;color:var(--text-muted);margin-bottom:12px;cursor:pointer'>
     <input type='checkbox' id='hideNews1h' style='width:16px;height:16px;margin:0;accent-color:var(--primary)'>
     <span>ไม่แสดงอีก 1 ชั่วโมง</span>
    </label>
    <button type='button' class='btn-outline' style='width:100%;padding:11px;font-size:14px' onclick='closeNewsModal()'>ปิดหน้าต่าง</button>
   </div>
  </div>
  """

 return f"""<!DOCTYPE html>
<html lang='th' data-theme='dark'>
<head>
<meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no'>
<title>{sn}</title>
<link href='https://fonts.googleapis.com/css2?family=Kanit:wght@300;400;500;600;700&display=swap' rel='stylesheet'>
<script src='https://unpkg.com/lucide@latest'></script>
<style>
:root {{
  --primary: #dc2626;
  --primary-hover: #b91c1c;
  --primary-soft: rgba(220, 38, 38, 0.14);
  --bg-body: #09090b;
  --bg-card: #121216;
  --bg-card-2: #18181d;
  --border: #24242b;
  --text-main: #f4f4f5;
  --text-muted: #8e8e98;
  --nav-bg: rgba(14, 14, 18, 0.95);
}}
[data-theme="light"] {{
  --bg-body: #f5f5f7;
  --bg-card: #ffffff;
  --bg-card-2: #f9fafb;
  --border: #e4e4e7;
  --text-main: #18181b;
  --text-muted: #71717a;
  --nav-bg: rgba(255, 255, 255, 0.96);
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Kanit', sans-serif; -webkit-tap-highlight-color: transparent; }}
body {{ background: var(--bg-body); color: var(--text-main); padding-bottom: 84px; overflow-x: hidden; transition: background .2s, color .2s; }}
a {{ color: var(--primary); text-decoration: none; }}
.container {{ max-width: 540px; margin: 0 auto; padding: 0 14px; }}
.topbar {{ position: sticky; top: 0; z-index: 90; background: var(--nav-bg); backdrop-filter: blur(12px); border-bottom: 1px solid var(--border); padding: 10px 14px; }}
.topbar-inner {{ max-width: 540px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
.brand {{ display: flex; align-items: center; gap: 10px; color: var(--text-main); font-weight: 700; font-size: 17px; }}
.brand img {{ width: 34px; height: 34px; border-radius: 9px; object-fit: cover; border: 1px solid var(--border); }}
.logo-fallback {{ width: 34px; height: 34px; border-radius: 9px; background: var(--primary-soft); border: 1px solid var(--primary); color: var(--primary); display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 13px; }}
.top-actions {{ display: flex; align-items: center; gap: 7px; }}
.icon-btn {{ background: var(--bg-card); border: 1px solid var(--border); color: var(--text-main); width: 35px; height: 35px; border-radius: 10px; display: inline-flex; align-items: center; justify-content: center; cursor: pointer; padding: 0; margin: 0; }}
.coin-pill {{ display: inline-flex; align-items: center; gap: 6px; background: var(--bg-card); border: 1px solid var(--border); color: var(--text-main); padding: 6px 11px; border-radius: 10px; font-size: 13px; font-weight: 600; }}
.noti-dot {{ position: absolute; top: -5px; right: -5px; background: var(--primary); color: #fff; font-size: 10px; font-weight: 700; padding: 1px 5px; border-radius: 99px; }}
.marquee-bar {{ background: var(--bg-card); border-bottom: 1px solid var(--border); padding: 7px 0; font-size: 12.5px; color: var(--text-muted); overflow: hidden; white-space: nowrap; }}
.marquee-track {{ display: inline-flex; align-items: center; gap: 36px; animation: marquee 20s linear infinite; padding-left: 100%; }}
.marquee-item {{ display: inline-flex; align-items: center; gap: 6px; }}
@keyframes marquee {{ 0% {{ transform: translateX(0); }} 100% {{ transform: translateX(-100%); }} }}
.sidebar {{ position: fixed; top: 0; right: -320px; width: 295px; max-width: 86vw; height: 100vh; background: var(--bg-body); z-index: 200; transition: .25s; padding: 16px; border-left: 1px solid var(--border); overflow-y: auto; }}
.sidebar.open {{ right: 0; }}
.overlay {{ position: fixed; inset: 0; background: rgba(0,0,0,.72); display: none; z-index: 150; }}
.overlay.show {{ display: block; }}
.side-user-card {{ display: flex; align-items: center; gap: 12px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 12px; margin: 12px 0; }}
.side-ag-bar {{ display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-top: 6px; background: var(--primary-soft); border: 1px solid rgba(220,38,38,.35); border-radius: 8px; padding: 3px 8px; font-size: 11px; color: var(--primary); }}
.badge-row {{ display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-top: 4px; }}
.role-pill, .agent-pill {{ display: inline-flex; align-items: center; gap: 4px; background: var(--primary-soft); color: var(--primary); border: 1px solid rgba(220,38,38,.35); font-size: 11px; font-weight: 500; padding: 2px 8px; border-radius: 99px; }}
.side-bal-card {{ display: flex; justify-content: space-between; align-items: center; background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 12px; margin-bottom: 12px; }}
.m-card {{ display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 12px; color: var(--text-main); margin: 6px 0; background: var(--bg-card); border: 1px solid var(--border); }}
.m-card.active-red {{ background: var(--primary-soft); border-color: var(--primary); }}
.m-ico {{ width: 34px; height: 34px; border-radius: 9px; background: var(--bg-card-2); color: var(--primary); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }}
.m-t {{ font-size: 13.5px; font-weight: 600; }}
.m-s {{ font-size: 11px; color: var(--text-muted); }}
.alert-bar {{ display: flex; align-items: center; justify-content: center; gap: 8px; padding: 9px 12px; border-radius: 12px; font-size: 13px; font-weight: 500; margin-top: 12px; }}
.alert-bar.warn {{ background: rgba(245,158,11,.14); border: 1px solid #f59e0b; color: #fbbf24; }}
.alert-bar.promo {{ background: var(--primary); color: #fff; }}
.hero-banner {{ margin-top: 14px; border-radius: 16px; overflow: hidden; border: 1px solid var(--border); background: #111; }}
.hero-banner img {{ width: 100%; height: auto; max-height: 260px; object-fit: cover; display: block; }}
.welcome-card {{ margin-top: 12px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; padding: 16px; }}
.pill-tag {{ display: inline-flex; align-items: center; gap: 6px; padding: 3px 10px; border-radius: 99px; border: 1px solid var(--border); font-size: 11px; font-weight: 600; color: var(--text-muted); margin-bottom: 8px; }}
.dot-red {{ width: 6px; height: 6px; border-radius: 50%; background: var(--primary); display: inline-block; }}
.welcome-card h2 {{ font-size: 20px; font-weight: 600; margin-bottom: 4px; }}
.welcome-card h2 span {{ color: var(--primary); }}
.trust-row {{ display: flex; flex-wrap: wrap; gap: 12px; font-size: 12px; color: var(--text-muted); margin: 10px 0 14px; }}
.trust-row span {{ display: inline-flex; align-items: center; gap: 4px; }}
.quick-btns {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
.btn-red {{ background: var(--primary); color: #fff; border: none; border-radius: 11px; padding: 11px 14px; font-size: 13.5px; font-weight: 500; display: inline-flex; align-items: center; justify-content: center; gap: 6px; cursor: pointer; }}
.btn-red:hover {{ background: var(--primary-hover); }}
.btn-outline {{ background: var(--bg-card-2); color: var(--text-main); border: 1px solid var(--border); border-radius: 11px; padding: 11px 14px; font-size: 13.5px; font-weight: 500; display: inline-flex; align-items: center; justify-content: center; gap: 6px; cursor: pointer; }}
button {{ background: var(--primary); color: #fff; border: none; padding: 11px 14px; border-radius: 11px; font-weight: 500; font-size: 14px; cursor: pointer; width: 100%; margin-top: 6px; display: inline-flex; align-items: center; justify-content: center; gap: 6px; }}
input, select, textarea {{ width: 100%; padding: 11px 12px; background: var(--bg-card-2); border: 1px solid var(--border); color: var(--text-main); border-radius: 11px; margin: 6px 0; font-size: 14px; outline: none; }}
input:focus, select:focus, textarea:focus {{ border-color: var(--primary); }}
.stats-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 12px; }}
.stat-box {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 12px 14px; }}
.stat-label {{ display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-muted); margin-bottom: 4px; }}
.stat-label i {{ color: var(--primary); }}
.stat-val {{ font-size: 20px; font-weight: 600; }}
.stat-val small {{ font-size: 12px; font-weight: 400; color: var(--text-muted); margin-left: 3px; }}
.recent-order-box {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 10px 12px; display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 12px; }}
.recent-left {{ display: flex; align-items: center; gap: 7px; font-size: 12.5px; font-weight: 500; white-space: nowrap; }}
.recent-item {{ display: flex; align-items: center; gap: 8px; background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 10px; padding: 6px 10px; font-size: 11.5px; flex: 1; overflow: hidden; }}
.recent-item img {{ width: 32px; height: 32px; border-radius: 7px; object-fit: cover; flex-shrink: 0; }}
.section-head {{ display: flex; align-items: center; justify-content: space-between; margin: 20px 0 12px; }}
.section-title {{ display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; }}
.section-icon {{ width: 28px; height: 28px; border-radius: 8px; background: var(--primary-soft); color: var(--primary); display: inline-flex; align-items: center; justify-content: center; }}
.view-all {{ font-size: 12.5px; color: var(--primary); display: inline-flex; align-items: center; gap: 2px; }}
.cat-card {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; overflow: hidden; margin-bottom: 10px; display: block; color: var(--text-main); }}
.cat-card img {{ width: 100%; aspect-ratio: 21 / 9; object-fit: cover; display: block; background: #000; }}
.cat-footer {{ padding: 12px 14px; display: flex; align-items: center; justify-content: space-between; }}
.cat-footer h3 {{ font-size: 15px; font-weight: 600; }}
.cat-footer p {{ font-size: 12px; color: var(--text-muted); }}
.product-grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }}
.product-card {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 8px; display: flex; flex-direction: column; position: relative; min-width: 0; }}
.badge-hot {{ position: absolute; top: 14px; left: 14px; z-index: 2; background: var(--primary); color: #fff; font-size: 10.5px; font-weight: 500; padding: 2px 8px; border-radius: 99px; display: inline-flex; align-items: center; gap: 3px; }}
.product-thumb {{ width: 100%; aspect-ratio: 1 / 1; border-radius: 10px; overflow: hidden; background: var(--bg-card-2); margin-bottom: 8px; position: relative; }}
.product-thumb img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
.thumb-overlay {{ position: absolute; inset: 0; background: rgba(9,9,11,0.68); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; text-align: center; padding: 8px; }}
.product-name {{ font-size: 14px; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow:ellipsis; margin-bottom: 3px; }}
.product-price {{ font-size: 12px; color: var(--text-muted); margin-bottom: 2px; }}
.product-price strong {{ font-size: 16px; color: var(--primary); font-weight: 600; margin-left: 2px; }}
.ag-chip {{ display: inline-flex; align-items: center; gap: 4px; background: rgba(16,185,129,0.14); border: 1px solid rgba(16,185,129,0.4); color: #34d399; font-size: 10.5px; padding: 1px 6px; border-radius: 6px; margin-bottom: 4px; width: fit-content; }}
.product-stock {{ font-size: 11px; color: var(--text-muted); margin-bottom: 8px; }}
.product-stock span.sold {{ color: var(--primary); }}
.btn-detail {{ margin-top: auto; width: 100%; background: var(--primary); color: #fff; border: none; border-radius: 9px; padding: 8px; font-size: 12.5px; font-weight: 500; display: flex; align-items: center; justify-content: center; gap: 4px; cursor: pointer; }}
.btn-detail.disabled {{ background: var(--bg-card-2); color: var(--text-muted); border: 1px solid var(--border); cursor: not-allowed; }}
.why-card {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 14px; display: flex; gap: 12px; margin-bottom: 10px; }}
.why-icon {{ width: 42px; height: 42px; border-radius: 11px; background: var(--primary-soft); color: var(--primary); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }}
.why-card h4 {{ font-size: 14.5px; font-weight: 600; margin-bottom: 2px; }}
.why-card p {{ font-size: 12px; color: var(--text-muted); line-height: 1.45; }}
.toast-order {{ position: fixed; bottom: 74px; left: 12px; right: 12px; max-width: 340px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px; padding: 9px 12px; display: flex; align-items: center; gap: 10px; box-shadow: 0 10px 25px rgba(0,0,0,0.45); z-index: 45; transition: opacity .3s, transform .3s; }}
.toast-order.hidden {{ opacity: 0; pointer-events: none; transform: translateY(10px); }}
.toast-order img {{ width: 38px; height: 38px; border-radius: 8px; object-fit: cover; flex-shrink: 0; }}
.modal-backdrop, .how-modal {{ position: fixed; inset: 0; background: rgba(0,0,0,0.75); z-index: 260; display: none; align-items: flex-end; justify-content: center; }}
.modal-backdrop.open, .how-modal.show {{ display: flex; }}
.modal-sheet, .tp-sheet {{ background: var(--bg-body); border: 1px solid var(--border); border-radius: 20px 20px 0 0; width: 100%; max-width: 520px; padding: 18px 16px 24px; max-height: 90vh; overflow-y: auto; }}
.box {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; padding: 16px; margin: 12px 0; }}
.variant-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 10px 0 14px; }}
.variant-opt {{ background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 12px; padding: 10px 12px; cursor: pointer; display: flex; flex-direction: column; gap: 4px; }}
.variant-opt.active {{ border-color: var(--primary); background: var(--primary-soft); }}
.variant-opt.disabled {{ opacity: 0.45; cursor: not-allowed; }}
.qty-box {{ display: inline-flex; align-items: center; background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; margin: 6px 0; }}
.qty-btn {{ width: 36px; height: 36px; margin: 0; border-radius: 0; background: transparent; color: var(--text-main); font-size: 16px; padding: 0; }}
.qty-inp {{ width: 52px; height: 36px; margin: 0; border: none; background: transparent; text-align: center; font-weight: 600; padding: 0; }}
.live-total-box {{ display: flex; justify-content: space-between; align-items: center; background: var(--primary-soft); border: 1px solid rgba(220,38,38,0.4); border-radius: 12px; padding: 12px 14px; margin: 12px 0; }}
.coupon-row {{ display: flex; gap: 8px; align-items: center; margin: 6px 0; }}
.coupon-row input {{ margin: 0; flex: 1; }}
.coupon-row button {{ width: auto; margin: 0; padding: 11px 14px; white-space: nowrap; }}
.agent-box {{ background: var(--primary-soft); border: 1px solid rgba(220,38,38,0.4); border-radius: 12px; padding: 12px; margin: 10px 0; }}
.agent-title {{ display: flex; align-items: center; gap: 6px; color: var(--primary); font-weight: 600; font-size: 13.5px; }}
.agent-sub {{ color: var(--text-muted); font-size: 12px; margin-top: 3px; }}
.cf-card {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 18px; padding: 16px; margin: 12px 0; }}
.cf-top {{ display: flex; justify-content: space-between; align-items: center; padding-bottom: 12px; border-bottom: 1px solid var(--border); }}
.cf-prod {{ display: flex; align-items: center; gap: 12px; background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 14px; padding: 12px; margin: 12px 0; }}
.cf-pill {{ display: inline-block; margin-top: 4px; background: var(--primary-soft); border: 1px solid rgba(220,38,38,0.4); color: var(--primary); font-size: 11px; font-weight: 600; padding: 2px 9px; border-radius: 7px; }}
.cf-tbl {{ background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; margin: 10px 0; }}
.cf-row {{ display: flex; justify-content: space-between; align-items: center; padding: 11px 14px; border-bottom: 1px solid var(--border); font-size: 13.5px; }}
.cf-row:last-child {{ border-bottom: none; }}
.cf-total {{ display: flex; justify-content: space-between; align-items: center; background: var(--primary-soft); border: 1px solid rgba(220,38,38,0.4); border-radius: 14px; padding: 14px; margin: 12px 0; }}
.cf-warn {{ background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 12px; padding: 11px 13px; color: var(--text-muted); font-size: 12px; line-height: 1.5; margin: 10px 0; display: flex; gap: 8px; }}
.cf-btns {{ display: grid; grid-template-columns: 1fr 1.5fr; gap: 10px; margin-top: 12px; }}
.pay-row {{ display: flex; align-items: center; gap: 14px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; padding: 14px; margin: 10px 0; color: var(--text-main); }}
.pay-badge {{ width: 48px; height: 48px; border-radius: 13px; background: var(--primary-soft); color: var(--primary); border: 1px solid rgba(220,38,38,0.3); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }}
.tp-hdr {{ display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; padding-bottom: 12px; border-bottom: 1px solid var(--border); }}
.tp-warn {{ background: var(--primary-soft); border: 1px solid rgba(220,38,38,0.4); border-radius: 12px; padding: 11px 13px; margin: 10px 0; }}
.tp-link-row {{ display: flex; gap: 8px; align-items: center; margin: 8px 0 12px; }}
.tp-link-row input {{ margin: 0; flex: 1; padding-left: 36px; }}
.tp-paste-btn {{ width: auto; margin: 0; background: var(--bg-card-2); border: 1px solid var(--border); color: var(--text-main); padding: 11px 14px; border-radius: 11px; white-space: nowrap; }}
.tp-guide {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 13px; margin: 10px 0; }}
.tp-step {{ display: flex; gap: 10px; align-items: flex-start; margin: 8px 0; font-size: 12.5px; color: var(--text-muted); line-height: 1.5; }}
.tp-num {{ width: 20px; height: 20px; border-radius: 50%; background: var(--primary-soft); color: var(--primary); font-size: 11px; font-weight: 600; display: flex; align-items: center; justify-content: center; flex-shrink: 0; margin-top: 1px; }}
.tp-bank-box {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; overflow: hidden; margin: 12px 0; }}
.tp-bank-row {{ display: flex; justify-content: space-between; align-items: center; padding: 12px 14px; border-bottom: 1px solid var(--border); font-size: 13.5px; gap: 8px; }}
.tp-bank-row:last-child {{ border-bottom: none; }}
.tp-drop {{ display: block; border: 1px dashed var(--border); background: var(--bg-card); border-radius: 14px; padding: 20px 14px; text-align: center; cursor: pointer; margin: 12px 0; }}
.tp-amber {{ background: rgba(245,158,11,.1); border: 1px solid rgba(245,158,11,.35); color: #fbbf24; border-radius: 11px; padding: 10px 12px; font-size: 12.5px; display: flex; align-items: center; gap: 8px; margin: 10px 0; }}
.tp-foot {{ display: grid; grid-template-columns: 1fr 1.5fr; gap: 10px; margin-top: 12px; }}
.tab-bar {{ display: grid; grid-template-columns: repeat(4,1fr); gap: 6px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 6px; margin: 12px 0; }}
.tab-btn {{ padding: 9px 4px; text-align: center; border-radius: 10px; font-size: 12.5px; font-weight: 500; color: var(--text-muted); display: flex; flex-direction: column; align-items: center; gap: 3px; }}
.tab-btn.active {{ background: var(--primary); color: #fff; }}
.lnk-card {{ display: flex; align-items: center; gap: 12px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px; padding: 13px 14px; margin: 9px 0; color: var(--text-main); }}
.lnk-ico {{ width: 40px; height: 40px; border-radius: 11px; background: var(--primary-soft); color: var(--primary); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }}
.acc-row {{ display: flex; justify-content: space-between; align-items: center; padding: 13px 0; border-bottom: 1px solid var(--border); gap: 12px; font-size: 13.5px; }}
.acc-row:last-child {{ border-bottom: none; }}
.auth-card {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 20px; padding: 22px 18px; margin: 18px 0; }}
.auth-tabs {{ display: grid; grid-template-columns: 1fr 1fr; border-bottom: 1px solid var(--border); margin: 14px 0; }}
.auth-tab {{ text-align: center; padding: 10px; font-weight: 600; color: var(--text-muted); border-bottom: 2px solid transparent; }}
.auth-tab.active {{ color: var(--primary); border-bottom-color: var(--primary); }}
.inp-wrap {{ position: relative; margin: 8px 0; }}
.inp-wrap input {{ margin: 0; padding-left: 38px; padding-right: 38px; }}
.inp-ico {{ position: absolute; left: 12px; top: 50%; transform: translateY(-50%); color: var(--text-muted); pointer-events: none; display: flex; }}
.eye-btn {{ position: absolute; right: 12px; top: 50%; transform: translateY(-50%); color: var(--text-muted); cursor: pointer; display: flex; }}
.verify-box {{ display: flex; justify-content: space-between; align-items: center; background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 12px; padding: 12px; margin: 12px 0; }}
.ord-card {{ background: var(--bg-card); border: 1px solid var(--border); border-radius: 16px; padding: 14px; margin: 10px 0; }}
.ord-top {{ display: flex; align-items: center; gap: 12px; padding-bottom: 12px; border-bottom: 1px solid var(--border); }}
.ord-thumb {{ width: 58px; height: 58px; border-radius: 12px; background: var(--bg-card-2); border: 1px solid var(--border); display: flex; align-items: center; justify-content: center; flex-shrink: 0; color: var(--primary); }}
.ord-pill {{ display: inline-block; margin-top: 4px; background: var(--primary-soft); color: var(--primary); font-size: 11px; font-weight: 500; padding: 2px 8px; border-radius: 6px; }}
.ord-foot {{ display: flex; justify-content: space-between; align-items: center; padding-top: 10px; gap: 10px; }}
.ord-btn {{ width: auto; margin: 0; padding: 8px 14px; background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 10px; color: var(--text-main); font-size: 12.5px; font-weight: 500; }}
.env-box {{ background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 10px; padding: 9px 11px; margin: 8px 0; display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }}
.copy-env-btn {{ width: auto; margin: 0; padding: 6px 10px; background: var(--bg-card); border: 1px solid var(--border); border-radius: 8px; font-size: 12px; color: var(--text-main); }}
.promo-type-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 6px 0 12px; }}
.promo-type-opt {{ background: var(--bg-card-2); border: 1px solid var(--border); border-radius: 11px; padding: 11px; text-align: center; cursor: pointer; font-size: 13.5px; font-weight: 500; color: var(--text-muted); }}
.promo-type-opt.active {{ background: var(--primary-soft); border-color: var(--primary); color: var(--primary); }}
.bottom-nav {{ position: fixed; bottom: 0; left: 0; right: 0; z-index: 95; background: var(--nav-bg); backdrop-filter: blur(12px); border-top: 1px solid var(--border); height: 64px; }}
.bottom-nav-inner {{ max-width: 540px; margin: 0 auto; height: 100%; display: grid; grid-template-columns: repeat(5, 1fr); }}
.nav-item {{ display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; color: var(--text-muted); font-size: 11px; position: relative; cursor: pointer; background: none; border: none; margin: 0; padding: 0; width: 100%; }}
.nav-item.active {{ color: var(--primary); font-weight: 500; }}
.nav-item.active::after {{ content: ""; width: 4px; height: 4px; border-radius: 50%; background: var(--primary); position: absolute; bottom: 5px; }}
</style>
</head>
<body>

<header class='topbar'>
 <div class='topbar-inner'>
  <a href='/?enter=1' class='brand'>{lh}<span>{sn}</span></a>
  <div class='top-actions'>
   {bell}
   {top_user_pill}
   <button type='button' class='icon-btn' onclick='toggleTheme()' title='สลับโหมดสี'><i data-lucide='sun-moon' size='17'></i></button>
   <button type='button' class='icon-btn' onclick='openDrawer()' title='เมนู'><i data-lucide='menu' size='18'></i></button>
  </div>
 </div>
</header>

<div class='marquee-bar'>
 <div class='marquee-track'>
  <span class='marquee-item'><i data-lucide='bell' size='13'></i> เติมเงินซื้อสินค้าแล้ว ไม่มีนโยบายคืนเงินทุกกรณี</span>
  <span class='marquee-item'><i data-lucide='zap' size='13'></i> ระบบจัดส่งอัตโนมัติ 24 ชั่วโมง รับสินค้าทันทีหลังชำระเงิน</span>
  <span class='marquee-item'><i data-lucide='shield-check' size='13'></i> ยินดีต้อนรับสู่ {sn} สินค้าคุณภาพ ราคาถูก</span>
 </div>
</div>

<div class='sidebar' id='side'>
 <div style='display:flex;justify-content:space-between;align-items:center'>
  <div class='brand'>{lh}<span>{sn}</span></div>
  <button type='button' class='icon-btn' onclick='closeDrawer()'><i data-lucide='x' size='17'></i></button>
 </div>
 {su}
 <a class='m-card' href='/welcome'><div class='m-ico'><i data-lucide='sparkles' size='17'></i></div><div><div class='m-t'>หน้าต้อนรับ</div><div class='m-s'>ค้นหาสินค้าและเข้าสู่ระบบ</div></div></a>
 <a class='m-card {"active-red" if active_nav=="home" else ""}' href='/?enter=1'><div class='m-ico'><i data-lucide='home' size='17'></i></div><div><div class='m-t'>หน้าแรก</div><div class='m-s'>หน้าหลักร้านค้า</div></div></a>
 <a class='m-card {"active-red" if active_nav=="products" else ""}' href='/?enter=1#products'><div class='m-ico'><i data-lucide='box' size='17'></i></div><div><div class='m-t'>สินค้าทั้งหมด</div><div class='m-s'>เลือกซื้อสินค้าและแพ็กเกจ</div></div></a>
 <a class='m-card {"active-red" if active_nav=="topup" else ""}' href='/topup'><div class='m-ico'><i data-lucide='credit-card' size='17'></i></div><div><div class='m-t'>เติมเงิน</div><div class='m-s'>โอนธนาคาร / ซองอั่งเปา / โค้ด</div></div></a>
 <a class='m-card {"active-red" if active_nav=="history" else ""}' href='/history'><div class='m-ico'><i data-lucide='history' size='17'></i></div><div><div class='m-t'>คำสั่งซื้อ</div><div class='m-s'>ประวัติการซื้อและรับคีย์</div></div></a>
 <a class='m-card' href='/profile'><div class='m-ico'><i data-lucide='user' size='17'></i></div><div><div class='m-t'>โปรไฟล์</div><div class='m-s'>บัญชี รหัสผ่าน และระบบตัวแทน</div></div></a>
 {admin_menu}
 {'<a class="m-card" href="/logout" style="border-color:rgba(220,38,38,.35)"><div class="m-ico"><i data-lucide="log-out" size="17"></i></div><div><div class="m-t" style="color:var(--primary)">ออกจากระบบ</div><div class="m-s">ออกจากบัญชีปัจจุบัน</div></div></a>' if u else ''}
</div>
<div class='overlay' id='ov' onclick='closeDrawer()'></div>

{news_modal_html}

<div class='how-modal' id='key_modal' style='align-items:center;padding:16px' onclick="if(event.target===this)this.classList.remove('show')">
 <div class='modal-sheet' style='border-radius:18px;max-width:440px'>
  <div style='display:flex;justify-content:space-between;align-items:center'>
   <h3 style='margin:0;font-size:16px;display:flex;align-items:center;gap:6px'><i data-lucide='key' size='17' style='color:var(--primary)'></i><span id='km_title'>คีย์ใช้งาน</span></h3>
   <button type='button' class='icon-btn' onclick="document.getElementById('key_modal').classList.remove('show')"><i data-lucide='x' size='17'></i></button>
  </div>
  <div style='color:var(--text-muted);font-size:12px;margin-top:6px' id='km_meta'></div>
  <textarea id='km_codes' rows='4' readonly style='margin-top:10px'></textarea>
  <button type='button' onclick="copyText(document.getElementById('km_codes').value,this)"><i data-lucide='copy' size='15'></i> คัดลอกคีย์ทั้งหมด</button>
 </div>
</div>

<div class='container'>
 {maint_banner}{disc_bar}{body}
 <div style='margin:24px 0 12px;padding:16px;background:var(--bg-card);border:1px solid var(--border);border-radius:16px'>
  <div style='display:flex;align-items:center;justify-content:space-between'>
   <div class='brand'>{lh}<span>{sn}</span></div>
   <span style='font-size:11.5px;color:#22c55e;display:inline-flex;align-items:center;gap:5px'><span style='width:7px;height:7px;border-radius:50%;background:#22c55e'></span>ONLINE 24/7</span>
  </div>
  <div style='color:var(--text-muted);font-size:12px;margin-top:8px'>© 2026 {sn} — ระบบจำหน่ายสินค้าดิจิทัลอัตโนมัติ</div>
 </div>
</div>

<nav class='bottom-nav'>
 <div class='bottom-nav-inner'>
  <a href='/?enter=1' class='nav-item {"active" if active_nav=="home" else ""}'><i data-lucide='home' size='19'></i><span>หน้าแรก</span></a>
  <a href='/?enter=1#products' class='nav-item {"active" if active_nav=="products" else ""}'><i data-lucide='box' size='19'></i><span>สินค้า</span></a>
  <a href='/topup' class='nav-item {"active" if active_nav=="topup" else ""}'><i data-lucide='credit-card' size='19'></i><span>เติมเงิน</span></a>
  <a href='/history' class='nav-item {"active" if active_nav=="history" else ""}'><i data-lucide='history' size='19'></i><span>คำสั่งซื้อ</span></a>
  <button type='button' class='nav-item' onclick='openDrawer()'><i data-lucide='menu' size='19'></i><span>เมนูทั้งหมด</span></button>
 </div>
</nav>

{EFFECT_HTML_JS}

<script>
lucide.createIcons();
(function(){{
 const saved = localStorage.getItem('tim_theme');
 if(saved) document.documentElement.setAttribute('data-theme', saved);
}})();
function toggleTheme(){{
 const html = document.documentElement;
 const next = html.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
 html.setAttribute('data-theme', next);
 localStorage.setItem('tim_theme', next);
}}
function openDrawer(){{
 document.getElementById('side').classList.add('open');
 document.getElementById('ov').classList.add('show');
 tickAgentCountdowns();
}}
function closeDrawer(){{
 document.getElementById('side').classList.remove('open');
 document.getElementById('ov').classList.remove('show');
}}
function closeNewsModal(){{
 const cb = document.getElementById('hideNews1h');
 if(cb && cb.checked) localStorage.setItem('tim_news_hide_until', Date.now() + 3600000);
 const m = document.getElementById('newsModal');
 if(m) m.classList.remove('open');
}}
window.addEventListener('DOMContentLoaded', () => {{
 const hideUntil = Number(localStorage.getItem('tim_news_hide_until') || 0);
 const m = document.getElementById('newsModal');
 if(m && Date.now() < hideUntil) m.classList.remove('open');
 tickAgentCountdowns();
}});
function fmtMoney(n){{
 let num=Number(n)||0;
 return '฿'+num.toLocaleString('en-US',{{minimumFractionDigits:2,maximumFractionDigits:2}});
}}
function updateProdTotal(){{
 let totEl=document.getElementById('live_total');
 let qtyEl=document.getElementById('qty_inp');
 let buyBtn=document.getElementById('buy_submit_btn');
 if(!totEl||!qtyEl)return;
 let checked=document.querySelector('input[name="variant_id"]:checked:not(:disabled)');
 let unitPrice=checked ? parseFloat(checked.dataset.price||'0') : parseFloat(totEl.dataset.basePrice||'0');
 let maxStock=checked ? parseInt(checked.dataset.stock||'0',10) : parseInt(totEl.dataset.baseStock||'0',10);
 if(isNaN(maxStock)||maxStock<0)maxStock=0;
 let q=parseInt(qtyEl.value,10);
 if(maxStock<=0){{
  q=0;qtyEl.value=0;qtyEl.min=0;qtyEl.max=0;qtyEl.disabled=true;
  if(buyBtn){{buyBtn.disabled=true;buyBtn.style.opacity='0.5';buyBtn.style.cursor='not-allowed';}}
  totEl.innerText=fmtMoney(0);
  return;
 }}
 qtyEl.disabled=false;qtyEl.min=1;qtyEl.max=maxStock;
 if(isNaN(q)||q<1)q=1;
 if(q>maxStock)q=maxStock;
 qtyEl.value=q;
 if(buyBtn){{buyBtn.disabled=false;buyBtn.style.opacity='1';buyBtn.style.cursor='pointer';}}
 totEl.innerText=fmtMoney(unitPrice*q);
}}
function setVar(el){{
 let inp=el.querySelector('input[name="variant_id"]');
 if(!inp||inp.disabled)return;
 document.querySelectorAll('.variant-opt').forEach(e=>e.classList.remove('active'));
 el.classList.add('active');
 inp.checked=true;
 let qtyEl=document.getElementById('qty_inp');
 let st=parseInt(inp.dataset.stock||'0',10)||0;
 if(qtyEl)qtyEl.value=st>0?1:0;
 updateProdTotal();
}}
function chgQty(d){{
 let i=document.getElementById('qty_inp');
 if(!i||i.disabled)return;
 let maxS=parseInt(i.max||'0',10)||0;
 if(maxS<=0){{updateProdTotal();return;}}
 let v=(parseInt(i.value,10)||1)+d;
 if(v<1)v=1;
 if(v>maxS)v=maxS;
 i.value=v;
 updateProdTotal();
}}
function tickAgentCountdowns(){{
 document.querySelectorAll('.agent-countdown').forEach(el=>{{
  let raw=(el.dataset.expire||'').trim().replace(' ','T');
  if(!raw)return;
  let expMs=Date.parse(raw);
  if(isNaN(expMs))return;
  let remSec=Math.max(0,Math.floor((expMs-Date.now())/1000));
  let days=Math.floor(remSec/86400);
  let hrs=Math.floor((remSec%86400)/3600);
  let mins=Math.floor((remSec%3600)/60);
  let secs=remSec%60;
  if(remSec<=0) el.innerText='0 วัน 0 ชม. 0 น. 0 วิ';
  else if(days>0) el.innerText=days+' วัน '+hrs+' ชม. '+mins+' น. '+secs+' วิ';
  else el.innerText=hrs+' ชม. '+mins+' น. '+secs+' วิ';
 }});
}}
function toggleEye(id){{let i=document.getElementById(id);if(i)i.type=(i.type==='password'?'text':'password');}}
function openKeyModal(title,meta,codes){{document.getElementById('km_title').innerText=title;document.getElementById('km_meta').innerText=meta;document.getElementById('km_codes').value=codes||'ไม่มีข้อมูลคีย์';document.getElementById('key_modal').classList.add('show');}}
function filterOrders(q){{q=(q||'').toLowerCase().trim();document.querySelectorAll('.ord-card').forEach(el=>{{el.style.display=(!q||el.dataset.search.includes(q))?'':'none';}});}}
function copyText(txt,btn){{if(!txt)return;const done=()=>{{if(btn){{const old=btn.innerHTML;btn.innerText='คัดลอกแล้ว';setTimeout(()=>btn.innerHTML=old,1500);}}}};if(navigator.clipboard&&navigator.clipboard.writeText){{navigator.clipboard.writeText(txt).then(done).catch(()=>{{fallbackCopy(txt);done();}});}}else{{fallbackCopy(txt);done();}}}}
function fallbackCopy(txt){{const ta=document.createElement('textarea');ta.value=txt;document.body.appendChild(ta);ta.select();document.execCommand('copy');ta.remove();}}
updateProdTotal();
tickAgentCountdowns();
setInterval(tickAgentCountdowns,1000);
setInterval(()=>{{fetch('/api/unread').then(r=>r.json()).then(d=>{{let b=document.getElementById('bell-badge');if(!b)return;if(d.unread>0){{b.style.display='inline';b.innerText=d.unread;}}else{{b.style.display='none';}}}})}},15000);
</script>
</body>
</html>"""

@app.route('/uploads/<path:f>')
def uploads(f):return send_from_directory(UPLOAD_FOLDER,f)

@app.route('/reset-admin-tim123')
def reset_admin():
 c=db();c.execute("INSERT OR REPLACE INTO users(username,email,password,coin,role,last_login,date) VALUES(?,?,?,999999,'owner',?,?)",(ADMIN_USER,"",ADMIN_PASS,str(datetime.datetime.now()),str(datetime.datetime.now())));c.execute("UPDATE users SET role='user' WHERE username!=? AND role IN ('admin','owner')",(ADMIN_USER,));c.commit();c.close();return f"รีเซ็ตแล้ว! ชื่อ: {ADMIN_USER} รหัส: {ADMIN_PASS} <a href='/login'>ไปล็อกอิน</a>"

@app.route('/welcome')
def welcome():
 session['seen_welcome']=1
 st=stg();sn=sf(st,'shop_name','tim SHOP');lg=sf(st,'logo','')
 lh=f"<img src='/uploads/{lg}' alt='Logo'>" if lg else f"<div style='width:100%;height:100%;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:22px;color:#dc2626'>{sn}</div>"
 return f"""<!DOCTYPE html>
<html lang='th'>
<head>
<meta charset='UTF-8'>
<meta name='viewport' content='width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no'>
<title>Welcome to {sn}</title>
<link href='https://fonts.googleapis.com/css2?family=Kanit:wght@400;500;600;700&display=swap' rel='stylesheet'>
<script src='https://unpkg.com/lucide@latest'></script>
<style>
* {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'Kanit', sans-serif; }}
body {{ background: #ffffff; color: #111827; min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 24px 16px; text-align: center; }}
.wrap {{ width: 100%; max-width: 420px; display: flex; flex-direction: column; align-items: center; }}
.logo-box {{ width: 110px; height: 110px; border-radius: 16px; overflow: hidden; margin-bottom: 22px; box-shadow: 0 8px 22px rgba(0,0,0,0.12); background: #111; }}
.logo-box img {{ width: 100%; height: 100%; object-fit: cover; }}
.badge {{ display: inline-flex; align-items: center; gap: 8px; padding: 6px 16px; border: 1px solid #e5e7eb; border-radius: 999px; font-size: 11.5px; font-weight: 600; letter-spacing: 1px; color: #6b7280; background: #fafafa; margin-bottom: 16px; text-transform: uppercase; }}
.badge-dot {{ width: 7px; height: 7px; background: #dc2626; border-radius: 50%; }}
h1 {{ font-size: 28px; font-weight: 700; line-height: 1.28; color: #111827; margin-bottom: 8px; }}
.sub {{ font-size: 14px; color: #6b7280; margin-bottom: 24px; }}
.search-box {{ width: 100%; display: flex; align-items: center; background: #fff; border: 1px solid #e5e7eb; border-radius: 14px; padding: 6px 6px 6px 14px; box-shadow: 0 2px 8px rgba(0,0,0,0.04); margin-bottom: 20px; }}
.search-box input {{ border: none; outline: none; width: 100%; padding: 8px 10px; font-size: 14px; color: #111827; background: transparent; }}
.search-box button {{ background: #dc2626; color: #fff; border: none; border-radius: 10px; padding: 9px 18px; font-size: 14px; font-weight: 500; cursor: pointer; white-space: nowrap; }}
.btns {{ display: flex; gap: 12px; width: 100%; justify-content: center; margin-bottom: 34px; }}
.btn {{ flex: 1; max-width: 175px; display: inline-flex; align-items: center; justify-content: center; gap: 7px; padding: 12px 14px; border-radius: 12px; font-size: 14px; font-weight: 500; text-decoration: none; }}
.btn-p {{ background: #dc2626; color: #fff; box-shadow: 0 4px 12px rgba(220,38,38,0.25); }}
.btn-s {{ background: #fff; color: #111827; border: 1px solid #e5e7eb; }}
.feats {{ display: flex; flex-wrap: wrap; justify-content: center; gap: 14px; font-size: 12px; color: #4b5563; margin-bottom: 8px; }}
.feat {{ display: inline-flex; align-items: center; gap: 6px; }}
.fdot {{ width: 6px; height: 6px; background: #dc2626; border-radius: 50%; }}
.copy {{ font-size: 12px; color: #9ca3af; }}
</style>
</head>
<body>
<div class='wrap'>
 <div class='logo-box'>{lh}</div>
 <div class='badge'><span class='badge-dot'></span><span>WELCOME TO {sn}</span></div>
 <h1>ยินดีต้อนรับสู่<br>{sn}</h1>
 <p class='sub'>ร้านขายสินค้าดิจิทัลและบริการครบวงจร ราคาถูก</p>
 <form class='search-box' action='/' method='GET'>
  <input type='hidden' name='enter' value='1'>
  <i data-lucide='search' size='18' style='color:#9ca3af;flex-shrink:0'></i>
  <input type='text' name='q' placeholder='ค้นหาสินค้า...'>
  <button type='submit'>ค้นหา</button>
 </form>
 <div class='btns'>
  <a href='/?enter=1' class='btn btn-p'><span>เข้าสู่เว็บไซต์</span><i data-lucide='arrow-right' size='16'></i></a>
  <a href='/login' class='btn btn-s'><i data-lucide='log-in' size='16'></i><span>เข้าสู่ระบบ</span></a>
 </div>
 <div class='feats'>
  <div class='feat'><span class='fdot'></span><span>เปิดบริการ 24 ชม.</span></div>
  <div class='feat'><span class='fdot'></span><span>ปลอดภัย 100%</span></div>
  <div class='feat'><span class='fdot'></span><span>จัดส่งอัตโนมัติ</span></div>
 </div>
 <div class='copy'>© 2026 {sn} — All rights reserved.</div>
</div>
{EFFECT_HTML_JS}
<script>lucide.createIcons();</script>
</body>
</html>"""

@app.route('/')
def index():
 if request.args.get('enter')=='1':
  session['seen_welcome']=1
 elif not session.get('seen_welcome') and not request.args.get('q') and not request.args.get('zone') and not request.args.get('cat'):
  return redirect('/welcome')
 c=db();u=cur();ag=active_agent(c,u);st=stg()
 zones=c.execute("SELECT * FROM zones ORDER BY order_num, id").fetchall()
 cats=c.execute("SELECT * FROM categories ORDER BY order_num, id").fetchall()
 bn=sf(st,'banner','');sn=sf(st,'shop_name','tim SHOP')
 u_cnt=c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
 p_cnt=c.execute("SELECT COUNT(*) FROM products").fetchone()[0]
 o_sum=c.execute("SELECT COALESCE(SUM(qty),0) FROM orders").fetchone()[0]
 stk_sum=0
 for r in c.execute("SELECT stock FROM products").fetchall():
  stk_sum+=len([x for x in sf(r,'stock','').split(NL) if x.strip()])
 for r in c.execute("SELECT stock FROM variants").fetchall():
  stk_sum+=len([x for x in sf(r,'stock','').split(NL) if x.strip()])

 latest_ord=c.execute("SELECT * FROM orders ORDER BY id DESC LIMIT 1").fetchone()
 q_search=request.args.get('q','').strip()

 b=""
 if bn:
  b+=f"<div class='hero-banner'><img src='/uploads/{bn}' alt='Banner'></div>"

 b+=f"""
 <div class='welcome-card'>
  <div class='pill-tag'><span class='dot-red'></span> {sn}</div>
  <h2>ยินดีต้อนรับสู่ <span>{sn}</span></h2>
  <p style='font-size:13px;color:var(--text-muted)'>ร้านบริการจำหน่ายสินค้าดิจิทัลและโปรแกรมคุณภาพ ราคาถูก และปลอดภัย</p>
  <div class='trust-row'>
   <span><i data-lucide='star' size='13' style='color:var(--primary)'></i> สินค้าคุณภาพสูง</span>
   <span><i data-lucide='shield-check' size='13' style='color:var(--primary)'></i> ความปลอดภัยสูง ตรวจสอบได้</span>
   <span><i data-lucide='headphones' size='13' style='color:var(--primary)'></i> บริการซัพพอร์ตตลอดการใช้งาน</span>
  </div>
  <div class='quick-btns'>
   <a href='#products' class='btn-red'><i data-lucide='shopping-bag' size='15'></i> เลือกดูสินค้า <i data-lucide='arrow-right' size='14'></i></a>
   <a href='/topup' class='btn-outline'><i data-lucide='wallet' size='15'></i> เติมเงินเข้ากระเป๋า</a>
  </div>
 </div>

 <div class='stats-grid'>
  <div class='stat-box'><div class='stat-label'><i data-lucide='users' size='14'></i> สมาชิกทั้งหมด</div><div class='stat-val'>{u_cnt:,}<small>คน</small></div></div>
  <div class='stat-box'><div class='stat-label'><i data-lucide='layers' size='14'></i> รายการสินค้า</div><div class='stat-val'>{p_cnt:,}<small>รายการ</small></div></div>
  <div class='stat-box'><div class='stat-label'><i data-lucide='package' size='14'></i> สินค้าพร้อมส่ง</div><div class='stat-val'>{stk_sum:,}<small>ชิ้น</small></div></div>
  <div class='stat-box'><div class='stat-label'><i data-lucide='check-circle-2' size='14'></i> ขายแล้ว</div><div class='stat-val'>{int(o_sum):,}<small>ชิ้น</small></div></div>
 </div>
 """

 if latest_ord:
  lo_im=sf(latest_ord,'product_img','')
  lo_th=f"<img src='/uploads/{lo_im}' alt=''>" if lo_im else "<div style='width:32px;height:32px;border-radius:7px;background:var(--primary-soft);color:var(--primary);display:flex;align-items:center;justify-content:center;flex-shrink:0'><i data-lucide='package' size='16'></i></div>"
  b+=f"""
  <div class='recent-order-box'>
   <div class='recent-left'><span class='dot-red' style='width:7px;height:7px'></span> รายการสั่งซื้อล่าสุด</div>
   <div class='recent-item'>
    {lo_th}
    <div style='overflow:hidden'>
     <div style='color:var(--text-muted);font-size:10.5px'>คุณ {mask_user(latest_ord['username'])} เพิ่งสั่งซื้อ</div>
     <div style='font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{latest_ord['product_name']} x{latest_ord['qty']}</div>
    </div>
   </div>
  </div>
  """

 zid=request.args.get('zone','');cid=request.args.get('cat','')
 if zones:
  b+=f"""
  <div class='section-head'>
   <div class='section-title'><div class='section-icon'><i data-lucide='tag' size='15'></i></div><span>หมวดหมู่แนะนำ</span></div>
   <a href='/?enter=1' class='view-all'>ดูทั้งหมด <i data-lucide='chevron-right' size='14'></i></a>
  </div>
  """
  for z in zones:
   z_cnt=c.execute("SELECT COUNT(*) FROM products WHERE zone_id=?",(z['id'],)).fetchone()[0]
   im=sf(z,'img','')
   ih=f"<img src='/uploads/{im}' alt='{z['name']}'>" if im else ""
   b+=f"""
   <a href='/?zone={z['id']}#products' class='cat-card'>
    {ih}
    <div class='cat-footer'>
     <div><h3>{z['name']}</h3><p>{z_cnt} สินค้าในหมวดหมู่นี้</p></div>
     <span class='icon-btn'><i data-lucide='chevron-right' size='17'></i></span>
    </div>
   </a>
   """

 b+="<div id='products'></div>"
 if q_search:
  prods=c.execute("SELECT * FROM products WHERE name LIKE ? OR desc LIKE ? ORDER BY id DESC",(f"%{q_search}%",f"%{q_search}%")).fetchall()
  b+=f"<div class='section-head'><div class='section-title'><div class='section-icon'><i data-lucide='search' size='15'></i></div><span>ผลการค้นหา: {q_search}</span></div><a href='/?enter=1' class='view-all'>ล้างค้นหา</a></div><div class='product-grid'>"
  for p in prods:b+=render_prod_card(c,p,ag=ag,st=st)
  if not prods:b+="<div class='box' style='grid-column:1/-1;color:var(--text-muted);text-align:center'>ไม่พบสินค้าที่ค้นหา</div>"
  b+="</div>"
 elif zid or cid:
  if zid and cid:prods=c.execute("SELECT * FROM products WHERE zone_id=? AND category_id=? ORDER BY id DESC",(zid,cid)).fetchall()
  elif zid:prods=c.execute("SELECT * FROM products WHERE zone_id=? ORDER BY id DESC",(zid,)).fetchall()
  else:prods=c.execute("SELECT * FROM products WHERE category_id=? ORDER BY id DESC",(cid,)).fetchall()
  b+="<div class='section-head'><div class='section-title'><div class='section-icon'><i data-lucide='box' size='15'></i></div><span>สินค้าในหมวดหมู่</span></div><a href='/?enter=1' class='view-all'>ดูทั้งหมด <i data-lucide='chevron-right' size='14'></i></a></div><div class='product-grid'>"
  for p in prods:b+=render_prod_card(c,p,ag=ag,st=st)
  if not prods:b+="<div class='box' style='grid-column:1/-1;color:var(--text-muted);text-align:center'>ยังไม่มีสินค้าในหมวดหมู่นี้</div>"
  b+="</div>"
 else:
  for ct in cats:
   cprods=c.execute("SELECT * FROM products WHERE category_id=? ORDER BY id DESC",(ct['id'],)).fetchall()
   if not cprods:continue
   b+=f"<div class='section-head'><div class='section-title'><div class='section-icon'><i data-lucide='box' size='15'></i></div><span>{ct['name']}</span></div><a href='/?cat={ct['id']}#products' class='view-all'>ดูทั้งหมด <i data-lucide='chevron-right' size='14'></i></a></div><div class='product-grid'>"
   for p in cprods:b+=render_prod_card(c,p,ag=ag,st=st)
   b+="</div>"
  un_prods=c.execute("SELECT * FROM products WHERE category_id=0 OR category_id IS NULL ORDER BY id DESC").fetchall()
  if un_prods:
   b+="<div class='section-head'><div class='section-title'><div class='section-icon'><i data-lucide='box' size='15'></i></div><span>สินค้าทั่วไป</span></div><a href='/?enter=1#products' class='view-all'>ดูทั้งหมด <i data-lucide='chevron-right' size='14'></i></a></div><div class='product-grid'>"
   for p in un_prods:b+=render_prod_card(c,p,ag=ag,st=st)
   b+="</div>"

 b+=f"""
 <div style='margin:22px 0 12px;font-size:17px;font-weight:600'>ทำไมต้องเลือก <span style='color:var(--primary)'>{sn}</span></div>
 <div class='why-card'>
  <div class='why-icon'><i data-lucide='shield' size='20'></i></div>
  <div><h4>ปลอดภัย รวดเร็ว</h4><p>ระบบอัตโนมัติจัดส่งสินค้ารวดเร็ว แม่นยำ ได้รับสินค้าทันทีหลังชำระเงิน มั่นใจได้ตลอด 24 ชั่วโมง</p></div>
 </div>
 <div class='why-card'>
  <div class='why-icon'><i data-lucide='headphones' size='20'></i></div>
  <div><h4>บริการลูกค้า</h4><p>มีทีมงานคอยให้คำแนะนำ ตอบกลับไว และพร้อมช่วยเหลือดูแลทุกปัญหาตลอด 24 ชั่วโมง</p></div>
 </div>
 """

 if latest_ord:
  lo_im=sf(latest_ord,'product_img','')
  lo_th=f"<img src='/uploads/{lo_im}' alt=''>" if lo_im else "<div style='width:38px;height:38px;border-radius:8px;background:var(--primary-soft);color:var(--primary);display:flex;align-items:center;justify-content:center;flex-shrink:0'><i data-lucide='shopping-bag' size='18'></i></div>"
  b+=f"""
  <div class='toast-order' id='toastOrder'>
   {lo_th}
   <div style='flex:1;font-size:12px;min-width:0'>
    <div style='display:flex;align-items:center;gap:5px'>
     <span style='width:7px;height:7px;border-radius:50%;background:#22c55e'></span>
     <span style='color:var(--text-muted)'>คุณ {mask_user(latest_ord['username'])} เพิ่งสั่งซื้อ</span>
    </div>
    <div style='font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{latest_ord['product_name']}</div>
    <div style='font-size:11px;color:#22c55e'>{time_ago_th(latest_ord['date'])} · ยืนยันแล้ว</div>
   </div>
   <button type='button' onclick="document.getElementById('toastOrder').classList.add('hidden')" style='background:none;border:none;color:var(--text-muted);width:auto;margin:0;padding:4px'><i data-lucide='x' size='16'></i></button>
  </div>
  """

 c.close();return base(b, active_nav="home")

@app.route('/product/<int:pid>',methods=['GET','POST'])
def product(pid):
 c=db();u=cur();ag=active_agent(c,u);p=c.execute("SELECT * FROM products WHERE id=?",(pid,)).fetchone()
 if not p:c.close();return base("<div class='box'>ไม่พบสินค้านี้</div>", active_nav="products")
 st_badge=str(sf(p,'status_badge','safe') or 'safe').lower()
 is_upd=(int(sf(p,'is_updating',0) or 0)==1) or (st_badge=='updating')
 if is_upd:
  c.close();return base("<div class='box' style='text-align:center'><h3>สินค้านี้กำลังอัปเดต</h3><p style='color:var(--text-muted);margin:8px 0'>โปรดรอสักครู่ แอดมินกำลังอัปเดตเวอร์ชันใหม่</p><a href='/?enter=1' class='btn-red'>กลับหน้าหลัก</a></div>", active_nav="products")
 p_img_fn=sf(p,'img','')
 if request.method=='POST':
  if not u:c.close();return redirect('/login')
  vid=request.form.get('variant_id','');qty=int(float(request.form.get('qty',1) or 1));ccode="" if ag else request.form.get('coupon_code','').strip().upper();step=request.form.get('step','confirm')
  if vid:
   v=c.execute("SELECT * FROM variants WHERE id=?",(vid,)).fetchone()
   if not v:c.close();return base("<div class='box'>ไม่พบตัวเลือกสินค้านี้</div>", active_nav="products")
   upr=resolve_item_price(v,v['price'],ag);vlabel=v['name'];unm=f"{p['name']} - {v['name']}";stk=[x for x in sf(v,'stock','').split(NL) if x.strip()]
  else:upr=resolve_item_price(p,p['price'],ag);vlabel="มาตรฐาน";unm=p['name'];stk=[x for x in sf(p,'stock','').split(NL) if x.strip()]
  if len(stk)<=0:c.close();return base("<div class='box'>สินค้าหมด ไม่สามารถสั่งซื้อได้</div>", active_nav="products")
  if qty<1:qty=1
  if qty>len(stk):qty=len(stk)
  total=upr*qty;disc=0
  if ccode and not ag:
   cp=c.execute("SELECT * FROM coupons WHERE code=? AND active=1",(ccode,)).fetchone()
   if not cp:c.close();return base("<div class='box'>โค้ดส่วนลดไม่ถูกต้อง</div>", active_nav="products")
   if cp['max_use']>0 and cp['used']>=cp['max_use']:c.close();return base("<div class='box'>โค้ดส่วนลดถูกใช้ครบจำนวนแล้ว</div>", active_nav="products")
   disc=total*cp['value']/100 if cp['type']=='percent' else cp['value'];total=max(0,total-disc)
  if step!='pay':
   st=stg();sn=sf(st,'shop_name','tim SHOP');lg=sf(st,'logo','')
   lh=f"<img src='/uploads/{lg}' style='width:40px;height:40px;border-radius:10px;object-fit:cover'>" if lg else "<div class='logo-fallback'>TS</div>"
   cat_row=c.execute("SELECT name FROM categories WHERE id=?",(sf(p,'category_id',0),)).fetchone()
   cat_nm=cat_row['name'] if cat_row else "สินค้าทั่วไป"
   pih=f"<img src='/uploads/{p_img_fn}' style='width:58px;height:58px;border-radius:10px;object-fit:cover'>" if p_img_fn else "<div class='ord-thumb'><i data-lucide='package' size='24'></i></div>"
   disc_row=f"<div class='cf-row'><span style='color:var(--text-muted)'>ส่วนลด ({ccode})</span><b style='color:#22c55e'>-฿{float(disc):.2f}</b></div>" if disc>0 else ""
   ag_cf="<div class='agent-box'><div class='agent-title'><i data-lucide='check-circle' size='15'></i><span>คุณได้รับราคาตัวแทนจำหน่ายแล้ว</span></div><div class='agent-sub'>ระบบล็อกราคาพิเศษแล้ว ไม่สามารถใช้คูปองร่วมได้</div></div>" if ag else ""
   c.close()
   return base(f"""
   <div class='cf-card'>
    <div class='cf-top'>
     <div style='display:flex;align-items:center;gap:10px'>
      {lh}
      <div>
       <div style='font-weight:700;font-size:16px'>{sn}</div>
       <div style='font-size:11.5px;color:var(--text-muted)'>ยืนยันคำสั่งซื้อ · ตรวจสอบข้อมูลก่อนชำระเงิน</div>
      </div>
     </div>
     <a href='/product/{pid}' class='icon-btn'><i data-lucide='x' size='16'></i></a>
    </div>
    <div class='cf-prod'>
     {pih}
     <div style='min-width:0;flex:1'>
      <div style='font-weight:600;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{p['name']}</div>
      <span class='cf-pill'>{vlabel}</span>
     </div>
    </div>
    {ag_cf}
    <div style='font-size:12px;color:var(--text-muted);margin:8px 0 4px'>สรุปรายละเอียด</div>
    <div class='cf-tbl'>
     <div class='cf-row'><span style='color:var(--text-muted)'>หมวดหมู่</span><b>{cat_nm}</b></div>
     <div class='cf-row'><span style='color:var(--text-muted)'>ตัวเลือก</span><b>{vlabel}</b></div>
     <div class='cf-row'><span style='color:var(--text-muted)'>ราคาต่อชิ้น</span><b>฿{float(upr):.2f}</b></div>
     <div class='cf-row'><span style='color:var(--text-muted)'>จำนวนสั่งซื้อ</span><b>{qty} ชิ้น</b></div>
     {disc_row}
    </div>
    <div class='cf-total'>
     <span style='font-weight:500'>ยอดชำระเงินทั้งหมด</span>
     <b style='font-size:22px;font-weight:700;color:var(--primary)'>฿{float(total):.2f}</b>
    </div>
    <div class='cf-warn'><i data-lucide='alert-circle' size='16' style='color:var(--primary);flex-shrink:0'></i><span>โปรดตรวจสอบข้อมูลสินค้าให้ถูกต้องก่อนกดยืนยันคำสั่งซื้อ เมื่อทำรายการสำเร็จแล้วไม่สามารถเปลี่ยนคืนได้</span></div>
    <form method='post'>
     <input type='hidden' name='step' value='pay'>
     <input type='hidden' name='variant_id' value='{vid}'>
     <input type='hidden' name='qty' value='{qty}'>
     <input type='hidden' name='coupon_code' value='{ccode}'>
     <div class='cf-btns'>
      <a href='/product/{pid}' class='btn-outline'>ยกเลิก</a>
      <button style='margin:0'><i data-lucide='shopping-cart' size='16'></i> ยืนยันชำระเงิน</button>
     </div>
    </form>
   </div>
   """, active_nav="products")
  if u['coin']<total:c.close();return base("<div class='box' style='text-align:center'><h3>ยอดเงินคงเหลือไม่เพียงพอ</h3><p style='color:var(--text-muted);margin:8px 0'>กรุณาเติมเงินเข้าระบบก่อนทำรายการ</p><a href='/topup' class='btn-red'>ไปหน้าเติมเงิน</a></div>", active_nav="products")
  codes=stk[:qty];rest=NL.join(stk[qty:])
  c.execute("UPDATE users SET coin=coin-? WHERE id=?",(total,u['id']))
  if vid:c.execute("UPDATE variants SET stock=? WHERE id=?",(rest,vid))
  else:c.execute("UPDATE products SET stock=? WHERE id=?",(rest,pid))
  if ccode and not ag:c.execute("UPDATE coupons SET used=used+1 WHERE code=?",(ccode,))
  c.execute("INSERT INTO orders(username,product_name,product_img,qty,total,codes,date) VALUES(?,?,?,?,?,?,?)",(u['username'],unm,p_img_fn,qty,total,NL.join(codes),str(datetime.datetime.now())));c.commit();c.close()
  noti('order',u['username'],total,f"สั่งซื้อสำเร็จ {unm} x{qty}",f"ยอด {int(total)} ลด {int(disc)}")
  return base(f"<div class='box'><h3>สั่งซื้อสำเร็จ</h3><p style='color:var(--text-muted);font-size:13px;margin:6px 0'>ชำระเงิน ฿{float(total):.2f} เรียบร้อยแล้ว คัดลอกคีย์ด้านล่างไปใช้งานได้ทันที</p><textarea rows='4' readonly>{NL.join(codes)}</textarea><a href='/history' class='btn-red' style='width:100%;margin-top:8px'>ดูประวัติคำสั่งซื้อ</a></div>", active_nav="products")

 vs=c.execute("SELECT * FROM variants WHERE product_id=?",(pid,)).fetchall()
 sold_cnt=prod_sold_count(c,p['name'])
 ih=f"<img src='/uploads/{p_img_fn}' style='width:100%;border-radius:12px;max-height:280px;object-fit:contain;display:block;background:#09090b'>" if p_img_fn else ""
 vh=""
 first_price=0.0
 first_stock=0
 if vs:
  picked_first=False
  vh+="<div style='display:flex;justify-content:space-between;font-size:13px;font-weight:500;margin-top:12px'><span style='display:flex;align-items:center;gap:5px'><i data-lucide='layers' size='15' style='color:var(--primary)'></i> เลือกตัวเลือก</span><span style='color:var(--text-muted);font-size:12px'>"+str(len(vs))+" ตัวเลือก</span></div><div class='variant-grid'>"
  for v in vs:
   left=len([x for x in sf(v,'stock','').split(NL) if x.strip()])
   is_v_out=(left<=0)
   ch="";act_cls=""
   if not is_v_out and not picked_first:
    ch="checked";act_cls=" active";picked_first=True
    first_price=resolve_item_price(v,v['price'],ag)
    first_stock=left
   np=resolve_item_price(v,v['price'],ag)
   rem_txt="<span style='color:var(--text-muted);font-size:11.5px'>หมด</span>" if is_v_out else f"<span style='color:var(--text-muted);font-size:11.5px'>เหลือ {left} ชิ้น</span>"
   dis_attr="disabled" if is_v_out else ""
   dis_cls=" disabled" if is_v_out else ""
   vh+=f"""
   <label class='variant-opt{act_cls}{dis_cls}' onclick='setVar(this)'>
    <input type='radio' name='variant_id' value='{v['id']}' data-price='{np}' data-stock='{left}' {ch} {dis_attr} onchange='updateProdTotal()' style='display:none'>
    <div style='display:flex;justify-content:space-between;align-items:center'>
     <span style='font-size:13.5px;font-weight:500'>{v['name']}</span>
     <i data-lucide='check-circle-2' size='14' style='color:var(--primary)'></i>
    </div>
    <div style='display:flex;justify-content:space-between;align-items:center;margin-top:4px'>
     <b style='color:var(--primary);font-size:14.5px'>฿{fp(np)}</b>
     {rem_txt}
    </div>
   </label>
   """
  vh+="</div>"
  if not picked_first:
   first_price=resolve_item_price(vs[0],vs[0]['price'],ag)
   first_stock=0
 else:
  left=len([x for x in sf(p,'stock','').split(NL) if x.strip()])
  first_stock=left
  np=resolve_item_price(p,p['price'],ag);first_price=np
  old=f"<span style='text-decoration:line-through;color:var(--text-muted);font-size:13px'>฿{fp(p['price'])}</span> " if np!=float(p['price']) else ""
  rem_p_txt="<span style='color:var(--primary);font-size:12px;font-weight:600'>· สินค้าหมด</span>" if left<=0 else f"<span style='color:var(--text-muted);font-size:12px'>· คงเหลือ {left} ชิ้น</span>"
  vh=f"<p style='margin:8px 0'>ราคาต่อชิ้น: {old}<b style='color:var(--primary);font-size:18px'>฿{float(np):.2f}</b> {rem_p_txt}</p>"

 init_qty=1 if first_stock>0 else 0
 init_total=float(first_price)*init_qty
 if ag:
  side_ctl="<div class='agent-box'><div class='agent-title'><i data-lucide='check-circle' size='15'></i><span>คุณได้รับราคาตัวแทนจำหน่ายแล้ว</span></div><div class='agent-sub'>ระบบล็อกราคาพิเศษแล้ว ไม่สามารถใช้คูปองร่วมได้</div></div>"
 else:
  side_ctl="<div style='margin-top:8px'><div class='coupon-row'><input name='coupon_code' placeholder='โค้ดส่วนลด (ถ้ามี)'><button type='button' class='btn-outline' onclick='this.previousElementSibling.focus()'>ตรวจสอบ</button></div></div>"

 status_pill="<span class='pill-tag' style='margin:0;color:#4ade80;border-color:rgba(34,197,94,.45)'>ปลอดภัย</span>" if st_badge=='safe' else ""
 c.close();return base(f"""
 <div class='box'>{ih}
  <div style='display:flex;justify-content:space-between;align-items:center;gap:8px;margin-top:12px'>
   <h2 style='margin:0;font-size:19px'>{p['name']}</h2>
   <div style='display:flex;gap:6px;align-items:center'>{status_pill}<span class='pill-tag' style='margin:0;color:var(--primary);border-color:rgba(220,38,38,.4)'>ขายแล้ว {sold_cnt:,} ชิ้น</span></div>
  </div>
  <div style='margin-top:10px;padding-top:10px;border-top:1px solid var(--border)'>
   <div style='display:flex;align-items:center;gap:6px;font-size:13.5px;font-weight:600;margin-bottom:4px'><i data-lucide='file-text' size='15' style='color:var(--primary)'></i><span>รายละเอียดสินค้า</span></div>
   <p style='color:var(--text-muted);font-size:13px;white-space:pre-line;line-height:1.55'>{sf(p,'desc','สินค้าลิขสิทธิ์แท้ จัดส่งอัตโนมัติผ่านระบบ 24 ชม.')}</p>
  </div>
  <form method='post'>
   <input type='hidden' name='step' value='confirm'>
   {vh}
   <div style='display:flex;justify-content:space-between;align-items:center;margin-top:8px'>
    <span style='font-size:13.5px'>จำนวน</span>
    <div class='qty-box'><button type='button' class='qty-btn' onclick='chgQty(-1)'>-</button><input id='qty_inp' class='qty-inp' type='number' name='qty' value='{init_qty}' min='{1 if first_stock>0 else 0}' max='{first_stock}' oninput='updateProdTotal()'><button type='button' class='qty-btn' onclick='chgQty(1)'>+</button></div>
   </div>
   {side_ctl}
   <div class='live-total-box'>
    <span style='font-size:14px;font-weight:500'>ราคารวมทั้งสิ้น</span>
    <b id='live_total' data-base-price='{first_price}' data-base-stock='{first_stock}' style='font-size:21px;font-weight:700;color:var(--primary)'>฿{init_total:.2f}</b>
   </div>
   <button id='buy_submit_btn' style='padding:13px;font-size:15px'><i data-lucide='shopping-cart' size='17'></i> สั่งซื้อสินค้าทันที</button>
  </form>
 </div>
 """, active_nav="products")

def auth_shell(mode,sn,lg,err_msg=""):
 lh=f"<img src='/uploads/{lg}' style='width:68px;height:68px;border-radius:16px;object-fit:cover;display:block;margin:0 auto 10px;border:1px solid var(--border)'>" if lg else "<div style='width:68px;height:68px;border-radius:16px;background:var(--primary-soft);border:1px solid var(--primary);display:flex;align-items:center;justify-content:center;font-weight:700;font-size:22px;color:var(--primary);margin:0 auto 10px'>TS</div>"
 err_html=f"<div class='alert-bar warn' style='margin-bottom:12px'>{err_msg}</div>" if err_msg else ""
 t_in="active" if mode=="login" else "";t_up="active" if mode=="register" else ""
 if mode=="register":
  form_html="""
  <form method='post'>
   <div class='inp-wrap'><span class='inp-ico'><i data-lucide='user' size='16'></i></span><input name='username' placeholder='ชื่อผู้ใช้ (อย่างน้อย 4 ตัว)' required></div>
   <div class='inp-wrap'><span class='inp-ico'><i data-lucide='mail' size='16'></i></span><input name='email' type='email' placeholder='อีเมล (ไม่บังคับ)'></div>
   <div class='inp-wrap'><span class='inp-ico'><i data-lucide='lock' size='16'></i></span><input id='reg_pw' name='password' type='password' placeholder='รหัสผ่าน (อย่างน้อย 4 ตัว)' required><span class='eye-btn' onclick="toggleEye('reg_pw')"><i data-lucide='eye' size='16'></i></span></div>
   <div class='inp-wrap'><span class='inp-ico'><i data-lucide='lock' size='16'></i></span><input id='reg_pw2' name='password2' type='password' placeholder='ยืนยันรหัสผ่าน' required><span class='eye-btn' onclick="toggleEye('reg_pw2')"><i data-lucide='eye' size='16'></i></span></div>
   <div class='verify-box'>
    <div style='display:flex;align-items:center;gap:10px'>
     <input type='checkbox' id='chk_human' required style='width:18px;height:18px;margin:0;accent-color:var(--primary)'>
     <label for='chk_human' style='font-size:13px;cursor:pointer'>ยืนยันตัวตนก่อนสมัครสมาชิก</label>
    </div>
    <span style='font-size:11px;font-weight:600;color:var(--primary)'>SECURITY</span>
   </div>
   <button style='padding:12px;font-size:15px'>สมัครสมาชิก <i data-lucide='arrow-right' size='16'></i></button>
  </form>
  """
  title_txt="สร้างบัญชีใหม่";sub_txt=f"เริ่มต้นใช้งาน {sn}";badge_txt="สมัครสมาชิก"
 else:
  form_html="""
  <form method='post'>
   <div class='inp-wrap'><span class='inp-ico'><i data-lucide='user' size='16'></i></span><input name='username' placeholder='ชื่อผู้ใช้หรืออีเมล' required></div>
   <div class='inp-wrap'><span class='inp-ico'><i data-lucide='lock' size='16'></i></span><input id='log_pw' name='password' type='password' placeholder='รหัสผ่าน' required><span class='eye-btn' onclick="toggleEye('log_pw')"><i data-lucide='eye' size='16'></i></span></div>
   <div class='verify-box'>
    <div style='display:flex;align-items:center;gap:10px'>
     <input type='checkbox' id='chk_login' required style='width:18px;height:18px;margin:0;accent-color:var(--primary)'>
     <label for='chk_login' style='font-size:13px;cursor:pointer'>ยืนยันตัวตนก่อนเข้าสู่ระบบ</label>
    </div>
    <span style='font-size:11px;font-weight:600;color:var(--primary)'>SECURITY</span>
   </div>
   <button style='padding:12px;font-size:15px'>เข้าสู่ระบบ <i data-lucide='arrow-right' size='16'></i></button>
  </form>
  """
  title_txt="ยินดีต้อนรับกลับมา";sub_txt=f"ลงชื่อเข้าใช้ {sn}";badge_txt="เข้าสู่ระบบ"
 return base(f"""
 <div class='auth-card'>
  <div style='text-align:right'><a href='/?enter=1' class='icon-btn'><i data-lucide='x' size='16'></i></a></div>
  {lh}
  <div style='text-align:center;color:var(--primary);font-size:12px;font-weight:600'>{badge_txt}</div>
  <h2 style='text-align:center;margin:4px 0;font-size:22px'>{title_txt}</h2>
  <div style='text-align:center;color:var(--text-muted);font-size:13px'>{sub_txt}</div>
  <div class='auth-tabs'>
   <a href='/login' class='auth-tab {t_in}'>เข้าสู่ระบบ</a>
   <a href='/register' class='auth-tab {t_up}'>สมัครสมาชิก</a>
  </div>
  {err_html}
  {form_html}
 </div>
 """, active_nav="home")

@app.route('/register',methods=['GET','POST'])
def register():
 st=stg();lg=sf(st,'logo','');sn=sf(st,'shop_name','tim SHOP')
 if request.method=='POST':
  un=request.form.get('username','').strip();em=request.form.get('email','').strip();pw=request.form.get('password','').strip();pw2=request.form.get('password2','').strip()
  if not un or not pw:return auth_shell("register",sn,lg,"กรุณากรอกข้อมูลให้ครบ")
  if ' ' in un or len(un)<4:return auth_shell("register",sn,lg,"ชื่อผู้ใช้ต้องอย่างน้อย 4 ตัวอักษรและห้ามมีช่องว่าง")
  if len(pw)<4:return auth_shell("register",sn,lg,"รหัสผ่านต้องอย่างน้อย 4 ตัวอักษร")
  if pw!=pw2:return auth_shell("register",sn,lg,"รหัสผ่านและการยืนยันรหัสผ่านไม่ตรงกัน")
  c=db()
  if c.execute("SELECT * FROM users WHERE username=?",(un,)).fetchone():c.close();return auth_shell("register",sn,lg,f"ชื่อผู้ใช้ {un} มีอยู่ในระบบแล้ว")
  now_s=str(datetime.datetime.now())
  cur_=c.execute("INSERT INTO users(username,email,password,coin,role,avatar,last_login,date) VALUES(?,?,?,0,'user','',?,?)",(un,em,pw,now_s,now_s));c.commit();uid=cur_.lastrowid;c.close();noti('register',un,0,f"สมัครสมาชิกใหม่ {un}",f"อีเมล: {em or '-'}");session.permanent=True;session['uid']=uid;session['seen_welcome']=1
  return redirect('/?enter=1')
 return auth_shell("register",sn,lg)

@app.route('/login',methods=['GET','POST'])
def login():
 st=stg();lg=sf(st,'logo','');sn=sf(st,'shop_name','tim SHOP')
 if request.method=='POST':
  ident=request.form.get('username','').strip();pw=request.form.get('password','').strip()
  c=db();u=c.execute("SELECT * FROM users WHERE (username=? OR (email!='' AND email=?)) AND password=?",(ident,ident,pw)).fetchone()
  if u:
   c.execute("UPDATE users SET last_login=? WHERE id=?",(str(datetime.datetime.now()),u['id']));c.commit();c.close()
   session.permanent=True;session['uid']=u['id'];session['seen_welcome']=1;return redirect('/?enter=1')
  c.close()
  return auth_shell("login",sn,lg,"ชื่อผู้ใช้ อีเมล หรือรหัสผ่านไม่ถูกต้อง")
 return auth_shell("login",sn,lg)

@app.route('/logout')
def logout():session.pop('uid',None);return redirect('/?enter=1')

@app.route('/topup',methods=['GET','POST'])
def topup_page():
 u=cur()
 if not u:return redirect('/login')
 c=db()
 if request.method=='POST':
  act=request.form.get('act','topup')
  if act=='redeem_code':
   code=request.form.get('code','').strip()
   cc=c.execute("SELECT * FROM credit_codes WHERE code=? AND used=0",(code,)).fetchone()
   if cc:
    c.execute("UPDATE users SET coin=coin+? WHERE id=?",(cc['amount'],u['id']))
    c.execute("UPDATE credit_codes SET used=1, used_by=? WHERE code=?",(u['username'],code))
    c.commit();c.close()
    noti('credit',u['username'],cc['amount'],f"กรอกโค้ดฟรี {code}",f"ได้ {int(cc['amount'])} บาท")
    return base(f"<div class='box' style='text-align:center'><h3>รับเครดิตสำเร็จ</h3><p style='margin:8px 0'>ได้รับเงิน <b>฿{float(cc['amount']):.2f}</b> เข้าบัญชีแล้ว</p><a href='/topup' class='btn-red'>กลับหน้าเติมเงิน</a></div>", active_nav="topup")
   cp=c.execute("SELECT * FROM coupons WHERE code=? AND active=1",(code.upper(),)).fetchone()
   if cp and (cp['max_use']==0 or cp['used']<cp['max_use']) and cp['type']=='baht':
    c.execute("UPDATE users SET coin=coin+? WHERE id=?",(cp['value'],u['id']))
    c.execute("UPDATE coupons SET used=used+1 WHERE id=?",(cp['id'],))
    c.commit();c.close()
    noti('credit',u['username'],cp['value'],f"ใช้โค้ด {cp['code']}",f"ได้ {int(cp['value'])} บาท")
    return base(f"<div class='box' style='text-align:center'><h3>รับเครดิตสำเร็จ</h3><p style='margin:8px 0'>ได้รับเงิน <b>฿{float(cp['value']):.2f}</b> เข้าบัญชีแล้ว</p><a href='/topup' class='btn-red'>กลับหน้าเติมเงิน</a></div>", active_nav="topup")
   c.close()
   return base("<div class='box' style='text-align:center'><h3>โค้ดไม่ถูกต้องหรือถูกใช้งานไปแล้ว</h3><a href='/topup' class='btn-red' style='margin-top:10px'>ลองใหม่อีกครั้ง</a></div>", active_nav="topup")
  if act=='envelope':
   env=request.form.get('envelope_link','').strip()
   amt=float(request.form.get('amount',0) or 0)
   if not is_valid_tm_envelope(env):
    c.close()
    return base("<div class='box' style='text-align:center'><h3>ลิงก์ซองไม่ถูกต้อง</h3><p style='color:var(--text-muted);margin:8px 0'>ต้องเป็นลิงก์ซองอั่งเปา TrueMoney (gift.truemoney.com) เท่านั้น</p><a href='/topup' class='btn-red'>กลับหน้าเติมเงิน</a></div>", active_nav="topup")
   if amt<10:
    c.close()
    return base("<div class='box' style='text-align:center'><h3>จำนวนเงินขั้นต่ำ 10 บาท</h3><a href='/topup' class='btn-red'>กลับหน้าเติมเงิน</a></div>", active_nav="topup")
   if c.execute("SELECT 1 FROM topups WHERE envelope_link=?",(env,)).fetchone():
    c.close()
    return base("<div class='box' style='text-align:center'><h3>ลิงก์ซองนี้ถูกใช้งานไปแล้ว</h3><a href='/topup' class='btn-red'>กลับหน้าเติมเงิน</a></div>", active_nav="topup")
   net_amt=round(amt*(1-0.029),2)
   now_s=str(datetime.datetime.now())
   c.execute("UPDATE users SET coin=coin+? WHERE id=?",(net_amt,u['id']))
   c.execute("INSERT INTO topups(username,amount,method,slip,envelope_link,phone,status,date) VALUES(?,?,?,?,?,?, 'approved',?)",(u['username'],net_amt,'ซองอั่งเปา TrueMoney','',env,sf(stg(),'truemoney_phone',''),now_s))
   c.commit()
   renewed=check_auto_renew_agent(c,u['username'])
   c.close()
   noti('envelope',u['username'],net_amt,f"รับซองอัตโนมัติ {u['username']} (+฿{net_amt:.2f})",env,"/notifications")
   if renewed:
    noti('agent',u['username'],7,f"ต่ออายุตัวแทนอัตโนมัติ +7 วัน {u['username']}","ทำยอดครบ 50.00 บาท ในรอบ 7 วัน")
   return base(f"<div class='box' style='text-align:center'><h3>เติมเงินสำเร็จ</h3><p style='margin:8px 0'>ยอดซอง <b>฿{amt:.2f}</b> (หัก 2.9% เข้าบัญชี <b>฿{net_amt:.2f}</b>)</p><a href='/topup' class='btn-red'>กลับหน้าเติมเงิน</a></div>", active_nav="topup")
  amt=float(request.form.get('amount',0) or 0)
  slip_fn=up(request.files.get('slip'))
  if amt<=0 and slip_fn:amt=10
  if amt<=0:c.close();return base("<div class='box'>กรุณาระบุจำนวนเงินหรือแนบสลิปก่อน</div><a href='/topup' class='btn-red'>กลับ</a>", active_nav="topup")
  method=request.form.get('method','โอนผ่านธนาคาร')
  env_link=request.form.get('envelope_link','').strip()
  c.execute("INSERT INTO topups(username,amount,method,slip,envelope_link,phone,status,date) VALUES(?,?,?,?,?,?, 'pending',?)",(u['username'],amt,method,slip_fn,env_link,request.form.get('phone',''),str(datetime.datetime.now())))
  c.commit();c.close()
  detail_txt=env_link if env_link else "รอตรวจ"
  noti('envelope' if env_link else 'topup',u['username'],amt,f"เติมเงิน {amt} ({method})",detail_txt,"/notifications")
  return base("<div class='box' style='text-align:center'><h3>ยืนยันรายการเรียบร้อย</h3><p style='color:var(--text-muted);margin:8px 0'>ส่งข้อมูลให้แอดมินตรวจสอบแล้ว</p><a href='/topup' class='btn-red'>กลับหน้าเติมเงิน</a></div>", active_nav="topup")

 st=c.execute("SELECT * FROM settings WHERE id=1").fetchone();c.close()
 bank_nm=sf(st,'bank_name','ธนาคารกสิกรไทย')
 acc_nm=sf(st,'bank_acc_name','แอดมิน tim SHOP')
 acc_no=sf(st,'bank_acc_no','') or sf(st,'promptpay','ยังไม่ได้ตั้งค่าเลขบัญชี')
 tm_ph=sf(st,'truemoney_phone','-')
 paste_js="navigator.clipboard&&navigator.clipboard.readText().then(t=>{if(t)document.getElementById('env_inp').value=t}).catch(()=>document.getElementById('env_inp').focus())"
 copy_js="copyText(document.getElementById('copy_acc_txt').innerText,this)"
 return base(f"""
 <div style='text-align:center;margin:18px 0 14px'>
  <div style='font-size:24px;font-weight:700'>เติมเงิน<span style='color:var(--primary)'>เข้าระบบ</span></div>
  <div style='font-size:13px;color:var(--text-muted);margin-top:4px'>เลือกช่องทางที่สะดวก · ยอดเข้าทันที · อัตโนมัติ 24 ชม.</div>
 </div>
 <a href='javascript:void(0)' onclick="document.getElementById('modal_bank').classList.add('show')" class='pay-row'><div class='pay-badge'><i data-lucide='landmark' size='22'></i></div><div style='flex:1'><div style='font-size:11px;color:var(--primary);letter-spacing:1px'>BANK TRANSFER</div><div style='font-size:16px;font-weight:600'>โอนผ่านธนาคาร</div><div style='font-size:12.5px;color:var(--text-muted)'>บัญชี: {acc_no} · แนบสลิปตรวจสอบ</div></div><i data-lucide='chevron-right' size='18' style='color:var(--text-muted)'></i></a>
 <a href='javascript:void(0)' onclick="document.getElementById('modal_tm').classList.add('show')" class='pay-row'><div class='pay-badge' style='font-weight:700;font-size:15px'>TM</div><div style='flex:1'><div style='font-size:11px;color:var(--primary);letter-spacing:1px'>TRUEMONEY</div><div style='font-size:16px;font-weight:600'>ซองอั่งเปา / ทรูมันนี่</div><div style='font-size:12.5px;color:var(--text-muted)'>เบอร์: {tm_ph} · วางลิงก์ซองของขวัญ</div></div><i data-lucide='chevron-right' size='18' style='color:var(--text-muted)'></i></a>
 <a href='javascript:void(0)' onclick="document.getElementById('modal_code').classList.add('show')" class='pay-row'><div class='pay-badge'><i data-lucide='ticket' size='22'></i></div><div style='flex:1'><div style='font-size:11px;color:var(--primary);letter-spacing:1px'>REDEEM</div><div style='font-size:16px;font-weight:600'>กรอกโค้ดฟรี</div><div style='font-size:12.5px;color:var(--text-muted)'>กรอกโค้ดเพื่อรับเครดิตทันที</div></div><i data-lucide='chevron-right' size='18' style='color:var(--text-muted)'></i></a>
 <div class='box' style='border-color:rgba(220,38,38,.35)'>
  <div style='display:flex;align-items:center;gap:12px'>
   <div class='why-icon'><i data-lucide='alert-triangle' size='20'></i></div>
   <div><div style='font-weight:600;color:var(--primary);font-size:14px'>ไม่มีนโยบายคืนเงิน</div><div style='font-size:12px;color:var(--text-muted)'>ตรวจสอบยอดให้ถูกต้องก่อนเติม · ระบบไม่สามารถคืนเงินได้ทุกกรณี</div></div>
  </div>
 </div>

 <div class='how-modal' id='modal_tm' onclick="if(event.target===this)this.classList.remove('show')">
  <div class='tp-sheet'>
   <div class='tp-hdr'>
    <div style='display:flex;align-items:center;gap:12px'>
     <div class='pay-badge' style='font-weight:700'>TM</div>
     <div><div style='font-size:17px;font-weight:700'>ซองอั่งเปา TrueMoney</div><div style='font-size:12px;color:var(--text-muted)'>วางลิงก์ซองจาก TrueMoney Wallet</div></div>
    </div>
    <button type='button' class='icon-btn' onclick="document.getElementById('modal_tm').classList.remove('show')"><i data-lucide='x' size='16'></i></button>
   </div>
   <form method='post'>
    <input type='hidden' name='act' value='envelope'>
    <div style='font-size:13px;margin-top:12px'>จำนวนเงินในซอง (ขั้นต่ำ 10 บาท)</div>
    <input name='amount' type='number' step='0.01' min='10' placeholder='กรอกยอดเงินในซอง (เช่น 50)' required>
    <div style='font-size:13px;margin-top:8px'>ลิงก์ซองของขวัญ</div>
    <div class='tp-warn'>
     <div style='font-weight:600;color:var(--primary);font-size:13px'>ช่องทางนี้มีค่าธรรมเนียม 2.9%</div>
     <div style='font-size:12px;color:var(--text-muted);margin-top:2px'>ต้องเป็นลิงก์ซอง TrueMoney เท่านั้น · ยอดเงินจะถูกหัก 2.9% อัตโนมัติหลังเติมสำเร็จ</div>
    </div>
    <div class='tp-link-row'>
     <div style='position:relative;flex:1'>
      <span style='position:absolute;left:12px;top:50%;transform:translateY(-50%);color:var(--text-muted);display:flex'><i data-lucide='link' size='15'></i></span>
      <input id='env_inp' name='envelope_link' placeholder='https://gift.truemoney.com/campaign/?v=...' required>
     </div>
     <button type='button' class='tp-paste-btn' onclick="{paste_js}">วาง</button>
    </div>
    <div class='tp-guide'>
     <div style='font-weight:600;color:var(--primary);font-size:13px;margin-bottom:6px'>วิธีเติมผ่านซองอั่งเปา</div>
     <div class='tp-step'><span class='tp-num'>1</span><span>เปิดแอป TrueMoney Wallet แล้วสร้างซองตามยอดที่ต้องการ</span></div>
     <div class='tp-step'><span class='tp-num'>2</span><span>กดแชร์ซอง · คัดลอกลิงก์ · กด <b>วาง</b> ในช่องด้านบน</span></div>
     <div class='tp-step'><span class='tp-num'>3</span><span>กรอกยอดเงินในซองแล้วกด <b>เติมเงิน</b> ยอดเข้าบัญชีทันที</span></div>
    </div>
    <div class='tp-foot'>
     <button type='button' class='btn-outline' style='margin:0' onclick="document.getElementById('modal_tm').classList.remove('show')">ยกเลิก</button>
     <button type='submit' style='margin:0'>เติมเงิน <i data-lucide='arrow-right' size='15'></i></button>
    </div>
   </form>
  </div>
 </div>

 <div class='how-modal' id='modal_bank' onclick="if(event.target===this)this.classList.remove('show')">
  <div class='tp-sheet'>
   <div class='tp-hdr'>
    <div style='display:flex;align-items:center;gap:12px'>
     <div class='pay-badge'><i data-lucide='landmark' size='20'></i></div>
     <div><div style='font-size:17px;font-weight:700'>โอนผ่านธนาคาร</div><div style='font-size:12px;color:var(--text-muted)'>โอนเงินแล้วอัปโหลดสลิปตรวจสอบ</div></div>
    </div>
    <button type='button' class='icon-btn' onclick="document.getElementById('modal_bank').classList.remove('show')"><i data-lucide='x' size='16'></i></button>
   </div>
   <form method='post' enctype='multipart/form-data'>
    <input type='hidden' name='act' value='topup'>
    <input type='hidden' name='method' value='โอนผ่านธนาคาร'>
    <div class='tp-bank-box'>
     <div class='tp-bank-row'><span style='color:var(--text-muted)'>ชื่อบัญชี</span><b style='text-align:right'>{acc_nm}</b></div>
     <div class='tp-bank-row'><span style='color:var(--text-muted)'>เลขบัญชีธนาคาร</span><span style='display:flex;align-items:center;gap:8px'><b id='copy_acc_txt'>{acc_no}</b><button type='button' class='copy-env-btn' onclick="{copy_js}">คัดลอก</button></span></div>
     <div class='tp-bank-row'><span style='color:var(--text-muted)'>ธนาคาร</span><b>{bank_nm}</b></div>
    </div>
    <input name='amount' type='number' step='0.01' placeholder='จำนวนเงินที่โอน (เช่น 100)' required>
    <label class='tp-drop' for='slip_file_inp'>
     <i data-lucide='upload-cloud' size='26' style='color:var(--primary)'></i>
     <div id='slip_file_lbl' style='font-size:14px;font-weight:600;margin-top:6px'>คลิกเพื่อเลือกไฟล์สลิป</div>
     <div style='font-size:11px;color:var(--text-muted);margin-top:3px'>JPG PNG WEBP · ให้เห็นข้อมูลชัดเจน</div>
     <input id='slip_file_inp' type='file' name='slip' accept='image/*' style='display:none' onchange="document.getElementById('slip_file_lbl').innerText=this.files[0]?this.files[0].name:'คลิกเพื่อเลือกไฟล์สลิป'">
    </label>
    <div class='tp-amber'><i data-lucide='clock' size='15'></i><span><b>โปรดแนบสลิปภายใน 1 ชั่วโมง</b> หลังโอน</span></div>
    <div class='tp-foot'>
     <button type='button' class='btn-outline' style='margin:0' onclick="document.getElementById('modal_bank').classList.remove('show')">ยกเลิก</button>
     <button type='submit' style='margin:0'>ยืนยันสลิป <i data-lucide='arrow-right' size='15'></i></button>
    </div>
   </form>
  </div>
 </div>

 <div class='how-modal' id='modal_code' onclick="if(event.target===this)this.classList.remove('show')">
  <div class='tp-sheet'>
   <div class='tp-hdr'>
    <div style='display:flex;align-items:center;gap:12px'>
     <div class='pay-badge'><i data-lucide='ticket' size='20'></i></div>
     <div><div style='font-size:17px;font-weight:700'>กรอกโค้ดฟรี</div><div style='font-size:12px;color:var(--text-muted)'>กรอกโค้ดเพื่อรับเครดิตทันที ไม่ต้องโอนเงิน</div></div>
    </div>
    <button type='button' class='icon-btn' onclick="document.getElementById('modal_code').classList.remove('show')"><i data-lucide='x' size='16'></i></button>
   </div>
   <form method='post'>
    <input type='hidden' name='act' value='redeem_code'>
    <div style='font-size:13px;margin:14px 0 4px'>โค้ดคูปอง</div>
    <input name='code' placeholder='กรอกโค้ดคูปองที่นี่' required>
    <div class='tp-foot'>
     <button type='button' class='btn-outline' style='margin:0' onclick="document.getElementById('modal_code').classList.remove('show')">ยกเลิก</button>
     <button type='submit' style='margin:0'>ยืนยันโค้ด <i data-lucide='arrow-right' size='15'></i></button>
    </div>
   </form>
  </div>
 </div>
 """, active_nav="topup")

def admin_html(u):
 c=db();td=str(datetime.datetime.now().date());tu=c.execute("SELECT COUNT(*) FROM users").fetchone()[0];to=c.execute("SELECT COUNT(*) FROM orders").fetchone()[0];ts=c.execute("SELECT COALESCE(SUM(total),0) FROM orders").fetchone()[0];tst=c.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE date LIKE ?",(f"%{td}%",)).fetchone()[0];st=c.execute("SELECT * FROM settings WHERE id=1").fetchone();ch="checked" if sf(st,'auto_check',1)==1 else ""
 m_on="checked" if sf(st,'maintenance_on',0)==1 else ""
 m_msg=sf(st,'maintenance_msg','กำลังปิดปรับปรุงระบบและอัปเดตเว็บไซต์ชั่วคราว ขออภัยในความไม่สะดวกครับ')
 d_type=sf(st,'disc_type','percent')
 d_lbl=sf(st,'disc_label','จัดโปรโมชั่น') or 'จัดโปรโมชั่น'
 d_start=sf(st,'disc_start','')
 d_end=sf(st,'disc_end','')
 saved_bar="<div class='alert-bar' style='background:rgba(34,197,94,.15);border:1px solid #22c55e;color:#4ade80'>บันทึกการตั้งค่าและอัปเดตไฟล์สำรองเรียบร้อยแล้ว</div>" if request.args.get('saved')=='1' else ""
 lp=f"<img src='/uploads/{sf(st,'logo','')}' style='width:64px;height:64px;border-radius:14px;object-fit:cover;margin:6px 0'>" if sf(st,'logo','') else "<span style='color:var(--text-muted);font-size:12px'>ยังไม่มีโลโก้</span>"
 bp=f"<img src='/uploads/{sf(st,'banner','')}' style='width:100%;max-height:110px;object-fit:cover;border-radius:12px;margin:6px 0'>" if sf(st,'banner','') else "<span style='color:var(--text-muted);font-size:12px'>ยังไม่มีแบนเนอร์</span>"
 np_img=f"<img src='/uploads/{sf(st,'news_img','')}' style='width:120px;height:120px;object-fit:cover;border-radius:12px;margin:6px 0'>" if sf(st,'news_img','') else "<span style='color:var(--text-muted);font-size:12px'>ยังไม่มีรูปป๊อปอัปข่าวสาร</span>"

 b="<div class='box' style='border-color:var(--primary)'><div style='display:flex;justify-content:space-between;align-items:center;gap:10px'><div><h2 style='margin:0;font-size:19px'>แผงผู้ดูแลระบบ</h2><div style='color:var(--text-muted);font-size:12px;margin-top:2px'>จัดการร้านค้า สินค้า โปรโมชั่น และสมาชิก</div></div><a href='/profile' class='btn-outline' style='padding:8px 12px;font-size:12.5px'>โปรไฟล์</a></div></div>"
 b+=saved_bar+f"<div class='box'><h3 style='font-size:15px;margin-bottom:6px'>ภาพรวมร้านค้า</h3><p style='font-size:13px;color:var(--text-muted)'>สมาชิก {tu} คน · ออเดอร์ {to} รายการ · ยอดขายรวม ฿{int(ts):,} · วันนี้ ฿{int(tst):,}</p></div>"

 b+=f"""
 <div class='box' style='border-color:var(--primary)'>
  <form method='post' action='/admin'>
   <input type='hidden' name='act' value='set_discount'>
   <div style='display:flex;align-items:center;gap:8px;margin-bottom:12px'>
    <span class='tp-num' style='width:22px;height:22px'>1</span>
    <h3 style='margin:0;font-size:16px'>ส่วนลด</h3>
   </div>
   <div style='font-size:12.5px;color:var(--text-muted)'>ชื่อป้าย (บนการ์ดสินค้า)</div>
   <input name='disc_label' value='{d_lbl}' placeholder='จัดโปรโมชั่น'>
   <div style='font-size:12.5px;color:var(--text-muted);margin-top:6px'>ลดเป็น</div>
   <input type='hidden' name='disc_type' id='admin_disc_type' value='{d_type}'>
   <div class='promo-type-grid'>
    <div class='promo-type-opt {"active" if d_type=="percent" else ""}' onclick="setPromoType('percent',this)">% เปอร์เซ็นต์</div>
    <div class='promo-type-opt {"active" if d_type=="baht" else ""}' onclick="setPromoType('baht',this)">฿ บาท</div>
   </div>
   <div style='font-size:12.5px;color:var(--text-muted)'>ลดเท่าไหร่</div>
   <input name='disc_val' type='number' step='0.01' value='{fp(sf(st,'disc_val',0))}' placeholder='เช่น 40'>
   <div style='display:flex;align-items:center;gap:8px;margin:14px 0 8px'>
    <span class='tp-num' style='width:22px;height:22px'>2</span>
    <h3 style='margin:0;font-size:16px'>ช่วงเวลา <span style='font-size:12px;font-weight:400;color:var(--text-muted)'>· ไม่บังคับ</span></h3>
   </div>
   <div style='font-size:12.5px;color:var(--text-muted)'>เริ่ม (เว้นว่าง = เริ่มทันทีที่บันทึก)</div>
   <input type='datetime-local' name='disc_start' value='{d_start}'>
   <div style='font-size:12.5px;color:var(--text-muted);margin-top:4px'>สิ้นสุด</div>
   <input type='datetime-local' name='disc_end' value='{d_end}'>
   <label style='display:flex;align-items:center;gap:8px;font-size:13.5px;margin:10px 0;cursor:pointer'>
    <input type='checkbox' name='disc_on' {'checked' if sf(st,'disc_on',0)==1 else ''} style='width:17px;height:17px;margin:0;accent-color:var(--primary)'>
    <span>เปิดใช้งานโปรโมชั่นส่วนลดนี้</span>
   </label>
   <button type='submit'>บันทึกโปรโมชั่นส่วนลด</button>
  </form>
 </div>
 <script>
 function setPromoType(t,el){{
  document.getElementById('admin_disc_type').value=t;
  document.querySelectorAll('.promo-type-opt').forEach(x=>x.classList.remove('active'));
  el.classList.add('active');
 }}
 </script>
 """

 b+=f"""
 <form method='post' action='/admin' enctype='multipart/form-data'>
  <input type='hidden' name='act' value='save_all'>
  <div class='box'>
   <h3 style='font-size:16px;margin-bottom:10px'>ตั้งค่าร้านค้า & รูปภาพ</h3>
   <div style='font-size:12px;color:var(--text-muted)'>โลโก้ร้าน:</div>{lp}
   <div style='font-size:12px;color:var(--text-muted)'>แบนเนอร์หน้าแรก:</div>{bp}
   <div style='font-size:12px;color:var(--text-muted)'>รูปป๊อปอัปข่าวสารและกิจกรรม:</div>{np_img}
   ชื่อร้าน <input name='shop_name' value='{sf(st,'shop_name','tim SHOP')}'>
   ธนาคาร <input name='bank_name' value='{sf(st,'bank_name','ธนาคารกสิกรไทย')}'>
   ชื่อบัญชีธนาคาร <input name='bank_acc_name' value='{sf(st,'bank_acc_name','')}'>
   เลขบัญชีธนาคาร <input name='bank_acc_no' value='{sf(st,'bank_acc_no','')}'>
   พร้อมเพย์ <input name='promptpay' value='{sf(st,'promptpay','')}'>
   ทรูมันนี่ <input name='truemoney_phone' value='{sf(st,'truemoney_phone','')}'>
   <label style='display:flex;align-items:center;gap:8px;font-size:13px;margin:8px 0'><input type='checkbox' name='auto_check' {ch} style='width:16px;height:16px;margin:0'> ตรวจเงินอัตโนมัติ</label>
   อัปโหลดโลโก้ <input type='file' name='logo'>
   อัปโหลดแบนเนอร์ <input type='file' name='banner'>
   อัปโหลดรูปป๊อปอัปข่าวสาร <input type='file' name='news_img'>
   <button type='submit'>บันทึกตั้งค่าร้าน</button>
  </div>
 </form>
 """

 b+=f"""
 <div class='box'>
  <h3 style='font-size:16px;margin-bottom:8px'>ระบบปิดปรับปรุงเว็บไซต์</h3>
  <form method='post' action='/admin'>
   <input type='hidden' name='act' value='set_maintenance'>
   <label style='display:flex;align-items:center;gap:8px;font-size:13px;margin-bottom:8px'><input type='checkbox' name='maintenance_on' {m_on} style='width:16px;height:16px;margin:0'> เปิดโหมดปิดปรับปรุง (เข้าได้เฉพาะแอดมิน)</label>
   <textarea name='maintenance_msg' rows='2' placeholder='ข้อความแจ้งเตือน'>{m_msg}</textarea>
   <button class='btn-outline'>บันทึกสถานะปิดปรับปรุง</button>
  </form>
 </div>
 """

 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:8px'>จัดการหมวดหมู่</h3><form method='post' action='/admin'><input type='hidden' name='act' value='add_cat'><input name='cat_name' placeholder='ชื่อหมวดหมู่'><input name='cat_order' type='number' placeholder='ลำดับ (เช่น 1)'><button>เพิ่มหมวดหมู่</button></form>"
 for ct in c.execute("SELECT * FROM categories ORDER BY order_num, id").fetchall():
  b+=f"<div style='display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-top:1px solid var(--border);margin-top:8px'><b>{ct['name']}</b><form method='post' action='/admin' style='margin:0'><input type='hidden' name='act' value='del_cat'><input type='hidden' name='cat_id' value='{ct['id']}'><button style='width:auto;padding:5px 10px;margin:0;font-size:12px'>ลบ</button></form></div>"
 b+="</div>"

 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:8px'>เพิ่มหมวดหมู่แนะนำ (แบนเนอร์ใหญ่)</h3><form method='post' action='/admin' enctype='multipart/form-data'><input type='hidden' name='act' value='add_zone'><input name='zone_name' placeholder='ชื่อหมวดหมู่แนะนำ'><input name='zone_order' type='number' placeholder='ลำดับ'><input type='file' name='zone_img' accept='image/*'><button>เพิ่มหมวดหมู่แนะนำ</button></form>"
 for z in c.execute("SELECT * FROM zones ORDER BY order_num, id").fetchall():
  zim=sf(z,'img','')
  z_prev=f"<img src='/uploads/{zim}' alt='{z['name']}' style='width:100%;max-height:110px;object-fit:cover;border-radius:10px;margin:6px 0;border:1px solid var(--border)'>" if zim else "<div style='color:var(--text-muted);font-size:12px;margin:4px 0'>ยังไม่มีรูปภาพ</div>"
  b+=f"""
  <div style='padding:10px 0;border-top:1px solid var(--border);margin-top:8px'>
   <b>#{z['id']} · {z['name']}</b>
   {z_prev}
   <form method='post' action='/admin' enctype='multipart/form-data'>
    <input type='hidden' name='act' value='edit_zone'>
    <input type='hidden' name='zone_id' value='{z['id']}'>
    <input name='zone_name' value='{z['name']}' placeholder='ชื่อหมวดหมู่แนะนำ'>
    <input name='zone_order' type='number' value='{z['order_num']}' placeholder='ลำดับ'>
    <input type='file' name='zone_img' accept='image/*'>
    <button type='submit' class='btn-outline'>บันทึก/เปลี่ยนรูป</button>
   </form>
   <form method='post' action='/admin' style='margin-top:6px'>
    <input type='hidden' name='act' value='del_zone'>
    <input type='hidden' name='zone_id' value='{z['id']}'>
    <button type='submit'>ลบ</button>
   </form>
  </div>
  """
 b+="</div>"

 cat_opts="".join([f"<option value='{ct['id']}'>{ct['name']}</option>" for ct in c.execute("SELECT * FROM categories ORDER BY order_num, id").fetchall()])
 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:8px'>เพิ่มสินค้าใหม่</h3><form method='post' action='/admin' enctype='multipart/form-data'><input type='hidden' name='act' value='add_product'><select name='zone_id'><option value='0'>-- เลือกหมวดหมู่แนะนำ --</option>"+"".join([f"<option value='{z['id']}'>{z['name']}</option>" for z in c.execute("SELECT * FROM zones").fetchall()])+"</select><select name='category_id'><option value='0'>-- เลือกหมวดหมู่ --</option>"+cat_opts+"</select><input name='pname' placeholder='ชื่อสินค้า' required><input name='price' placeholder='ราคาเริ่มต้น (บาท)' required><input name='agent_price' placeholder='ราคาตัวแทน (ว่าง = ใช้ส่วนลดคีย์)'><textarea name='desc' placeholder='รายละเอียดสินค้า'></textarea><textarea name='stock' placeholder='สต็อก 1 บรรทัด = 1 โค้ด (ว่างได้ถ้าใช้ตัวเลือกย่อย)'></textarea><input type='file' name='pimg'><button>เพิ่มสินค้า</button></form></div>"

 for p in c.execute("SELECT * FROM products ORDER BY id DESC").fetchall():
  p_ap=float(sf(p,'agent_price',0) or 0)
  st_badge=str(sf(p,'status_badge','safe') or 'safe').lower()
  is_upd=(int(sf(p,'is_updating',0) or 0)==1) or (st_badge=='updating')
  is_pop=(int(sf(p,'is_popular',1) or 0)==1)
  cur_st_val='updating' if is_upd else ('safe' if st_badge=='safe' else 'normal')
  b+=f"""
  <div class='box'>
   <div style='display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px'>
    <b>{p['name']} · ฿{fp(p['price'])}</b>
    <span class='pill-tag' style='margin:0;color:{"#f59e0b" if is_upd else ("#4ade80" if cur_st_val=="safe" else "var(--text-muted)")}'>{'กำลังอัปเดต' if is_upd else ('ปลอดภัย' if cur_st_val=='safe' else 'ปกติ')}</span>
   </div>
   <form method='post' action='/admin' style='margin:8px 0'>
    <input type='hidden' name='act' value='save_prod_status'>
    <input type='hidden' name='pid' value='{p['id']}'>
    <div style='display:grid;grid-template-columns:1fr 1fr;gap:6px'>
     <input name='agent_price' type='number' step='0.01' value='{fp(p_ap) if p_ap>0 else ""}' placeholder='ราคาตัวแทน (0=ปิด)' style='margin:0'>
     <select name='prod_status' style='margin:0'>
      <option value='safe' {'selected' if cur_st_val=='safe' else ''}>ปลอดภัย</option>
      <option value='updating' {'selected' if cur_st_val=='updating' else ''}>กำลังอัปเดต</option>
      <option value='normal' {'selected' if cur_st_val=='normal' else ''}>ปกติ</option>
     </select>
    </div>
    <label style='display:flex;align-items:center;gap:8px;font-size:13px;margin:8px 0;cursor:pointer'>
     <input type='checkbox' name='is_popular' {'checked' if is_pop else ''} style='width:16px;height:16px;margin:0;accent-color:var(--primary)'>
     <span>ติดป้ายยอดนิยม (เมื่อไม่ติดสถานะปลอดภัย/อัปเดต)</span>
    </label>
    <button type='submit' style='background:#16a34a;margin:0'>บันทึกสถานะ/ราคาตัวแทน</button>
   </form>
   <form method='post' action='/admin'>
    <input type='hidden' name='act' value='add_variant'>
    <input type='hidden' name='pid' value='{p['id']}'>
    <input name='vname' placeholder='ชื่อตัวเลือก เช่น 1 ชม. / 1 วัน / 7 วัน / 30 วัน'>
    <input name='vprice' placeholder='ราคาปกติ'>
    <input name='vagent_price' placeholder='ราคาตัวแทนตัวเลือก (ว่าง=ไม่ตั้ง)'>
    <textarea name='vstock' placeholder='สต็อกตัวเลือกนี้ (1 บรรทัด = 1 ชิ้น)'></textarea>
    <button class='btn-outline'>เพิ่มตัวเลือกแพ็กเกจ</button>
   </form>
  """
  for v in c.execute("SELECT * FROM variants WHERE product_id=?",(p['id'],)).fetchall():
   v_cnt=len([x for x in sf(v,'stock','').split(NL) if x.strip()])
   b+=f"<div style='display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-top:1px solid var(--border);margin-top:6px;font-size:13px'><span>{v['name']} · ฿{fp(v['price'])} (เหลือ {v_cnt})</span><form method='post' action='/admin' style='margin:0'><input type='hidden' name='act' value='del_variant'><input type='hidden' name='vid' value='{v['id']}'><button style='width:auto;margin:0;padding:4px 9px;font-size:11.5px'>ลบ</button></form></div>"
  b+=f"<form method='post' action='/admin' style='margin-top:8px'><input type='hidden' name='act' value='del_product'><input type='hidden' name='pid' value='{p['id']}'><button style='background:#27272a'>ลบสินค้านี้</button></form></div>"

 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:8px'>เติมสต็อกสินค้า</h3><form method='post' action='/admin'><input type='hidden' name='act' value='add_stock_all'><select name='item_id' onchange=\"document.getElementById('rk').value=this.options[this.selectedIndex].dataset.kind\">"
 for p in c.execute("SELECT * FROM products").fetchall():b+=f"<option value='{p['id']}' data-kind='product'>{p['name']} (เหลือ {len([x for x in sf(p,'stock','').split(NL) if x.strip()])})</option>"
 for v in c.execute("SELECT variants.*, products.name as pname FROM variants JOIN products ON variants.product_id=products.id").fetchall():b+=f"<option value='{v['id']}' data-kind='variant'>{v['pname']} - {v['name']} (เหลือ {len([x for x in sf(v,'stock','').split(NL) if x.strip()])})</option>"
 b+="</select><input type='hidden' name='kind' id='rk' value='product'><textarea name='add_stock' placeholder='ใส่คีย์/สต็อก 1 บรรทัด = 1 ชิ้น'></textarea><button>เติมสต็อก</button></form></div>"

 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:8px'>รายการเติมเงินรอตรวจสอบ</h3>"
 pendings=c.execute("SELECT * FROM topups WHERE status='pending' ORDER BY id DESC").fetchall()
 for t in pendings:
  slip=f"<a href='/uploads/{t['slip']}' target='_blank'>ดูสลิป</a>" if t['slip'] else ""
  env_raw=sf(t,'envelope_link','')
  env_js=json.dumps(env_raw)
  env=f"<div class='env-box'><span style='color:var(--primary);font-size:12px;word-break:break-all'>{env_raw}</span><button type='button' class='copy-env-btn' onclick='copyText({env_js},this)'>คัดลอก</button></div>" if env_raw else ""
  b+=f"<div style='border-bottom:1px solid var(--border);padding:8px 0'><p style='font-size:13.5px'><b>{t['username']}</b> · ฿{fp(t['amount'])} ({t['method']}) {slip}</p>{env}<div style='display:flex;gap:8px;margin-top:6px'><form method='post' action='/admin' style='margin:0'><input type='hidden' name='act' value='topup_action'><input type='hidden' name='tid' value='{t['id']}'><input type='hidden' name='action' value='approve'><button style='width:auto;margin:0;padding:6px 12px;background:#16a34a'>อนุมัติ</button></form><form method='post' action='/admin' style='margin:0'><input type='hidden' name='act' value='topup_action'><input type='hidden' name='tid' value='{t['id']}'><input type='hidden' name='action' value='reject'><button style='width:auto;margin:0;padding:6px 12px'>ปฏิเสธ</button></form></div></div>"
 if not pendings:b+="<p style='color:var(--text-muted);font-size:13px'>ไม่มีรายการรอตรวจสอบ</p>"
 b+="</div>"

 b+="""<div class='box'><h3 style='font-size:16px;margin-bottom:6px'>สร้างคีย์ตัวแทนจำหน่าย</h3><form method='post' action='/admin'><input type='hidden' name='act' value='add_agent_key'><input name='code' placeholder='คีย์ (ว่าง = สุ่มอัตโนมัติ)'><input name='discount' type='number' placeholder='ส่วนลดสำรอง % (ว่าง = ใช้ราคาตัวแทนรายชิ้น)'><input name='days' type='number' placeholder='จำนวนวัน (ว่าง = 30 วัน)'><button>สร้างคีย์ตัวแทน</button></form>"""
 for ak in c.execute("SELECT * FROM agent_keys ORDER BY id DESC").fetchall():
  b+=f"<div style='display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-top:1px solid var(--border);margin-top:6px;font-size:13px'><span><b>{ak['code']}</b> · {ak['days']} วัน · {'ใช้แล้ว' if ak['used'] else 'ว่าง'}</span><form method='post' action='/admin' style='margin:0'><input type='hidden' name='act' value='del_agent_key'><input type='hidden' name='kid' value='{ak['id']}'><button style='width:auto;margin:0;padding:4px 9px;font-size:11.5px'>ลบ</button></form></div>"
 b+="</div>"

 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:6px'>โค้ดเครดิต & คูปองส่วนลด</h3><form method='post' action='/admin'><input type='hidden' name='act' value='add_credit'><input name='code' placeholder='โค้ดเติมเงินฟรี'><input name='amount' placeholder='จำนวนเงิน (บาท)'><button class='btn-outline'>สร้างโค้ดเครดิต</button></form><form method='post' action='/admin' style='margin-top:10px'><input type='hidden' name='act' value='add_coupon'><input name='coupon_code' placeholder='โค้ดคูปอง เช่น TIM10'><select name='coupon_type'><option value='percent'>ลดเป็น %</option><option value='baht'>ลดเป็น บาท</option></select><input name='coupon_value' type='number' value='10'><input name='coupon_max_use' type='number' value='0' placeholder='จำกัดจำนวนครั้ง (0=ไม่จำกัด)'><button>สร้างคูปองส่วนลด</button></form>"
 for cc in c.execute("SELECT * FROM credit_codes ORDER BY id DESC").fetchall():
  b+=f"<div style='display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-top:1px solid var(--border);margin-top:6px;font-size:13px'><span>เครดิต: <b>{cc['code']}</b> = ฿{fp(cc['amount'])}</span><form method='post' action='/admin' style='margin:0'><input type='hidden' name='act' value='del_credit'><input type='hidden' name='cid' value='{cc['id']}'><button style='width:auto;margin:0;padding:4px 9px;font-size:11.5px'>ลบ</button></form></div>"
 for cp in c.execute("SELECT * FROM coupons ORDER BY id DESC").fetchall():
  lb=f"{int(cp['value'])}%" if cp['type']=='percent' else f"฿{int(cp['value'])}";b+=f"<div style='display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-top:1px solid var(--border);margin-top:6px;font-size:13px'><span>คูปอง: <b>{cp['code']}</b> (-{lb})</span><form method='post' action='/admin' style='margin:0'><input type='hidden' name='act' value='del_coupon'><input type='hidden' name='coupon_id' value='{cp['id']}'><button style='width:auto;margin:0;padding:4px 9px;font-size:11.5px'>ลบ</button></form></div>"
 b+="</div>"

 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:8px'>จัดการสมาชิก</h3>"
 for us in c.execute("SELECT * FROM users ORDER BY id DESC").fetchall():
  b+=f"<form method='post' action='/admin' style='padding-bottom:10px;border-bottom:1px solid var(--border);margin-bottom:10px'><input type='hidden' name='act' value='edit_user'><input type='hidden' name='uid' value='{us['id']}'><b>{us['username']}</b> · ฿{fp(us['coin'])} · {role_th(us['role'])}<input name='new_username' value='{us['username']}'><input name='new_password' value='{us['password']}'><input name='new_coin' type='number' value='{int(us['coin'])}'><select name='new_role'><option value='user' {'selected' if us['role']=='user' else ''}>สมาชิก</option><option value='admin' {'selected' if us['role']=='admin' else ''}>แอดมิน</option><option value='owner' {'selected' if us['role']=='owner' else ''}>เจ้าของร้าน</option><option value='agent' {'selected' if us['role']=='agent' else ''}>ตัวแทน</option></select><button class='btn-outline'>บันทึกสมาชิก</button></form>"
 b+="</div>"

 b+="<div class='box'><h3 style='font-size:16px;margin-bottom:6px'>สำรอง / กู้คืนข้อมูล</h3><a href='/backup' class='btn-red' style='width:100%'>ดาวน์โหลดไฟล์สำรองข้อมูล (.json)</a><form method='post' action='/admin' enctype='multipart/form-data' style='margin-top:8px'><input type='hidden' name='act' value='restore_all'><input type='file' name='backup_file' accept='.json'><button class='btn-outline'>กู้ข้อมูลจากไฟล์</button></form></div>"

 c.close();return b

@app.route('/profile',methods=['GET','POST'])
def profile():
 u=cur()
 if not u:return redirect('/login')
 c=db();msg_html=""
 if request.method=='POST':
  act=request.form.get('act')
  if act=='redeem_credit':
   code=request.form.get('code','').strip();cc=c.execute("SELECT * FROM credit_codes WHERE code=? AND used=0",(code,)).fetchone()
   if not cc:c.close();return base("<div class='box'>โค้ดไม่ถูกต้องหรือถูกใช้งานแล้ว</div>")
   c.execute("UPDATE users SET coin=coin+? WHERE id=?",(cc['amount'],u['id']));c.execute("UPDATE credit_codes SET used=1, used_by=? WHERE code=?",(u['username'],code));c.commit();c.close();return base(f"<div class='box'>ได้รับ ฿{fp(cc['amount'])} เข้าบัญชีแล้ว</div>")
  if act=='use_agent_key':
   code=request.form.get('code','').strip();ak=c.execute("SELECT * FROM agent_keys WHERE code=?",(code,)).fetchone()
   if not ak or ak['used']==1:
    c.close()
    return base("<div class='box' style='text-align:center'><h3>คีย์ไม่ถูกต้องหรือถูกใช้งานแล้ว</h3><a href='/profile?tab=agent' class='btn-red' style='margin-top:10px'>กลับไปลองใหม่</a></div>")
   days_val=int(ak['days'] or 30);disc_val=int(ak['discount'] or 0)
   exp=str(datetime.datetime.now()+datetime.timedelta(days=days_val))
   c.execute("INSERT OR REPLACE INTO agents(username,discount,expire,renewed_cycle,date) VALUES(?,?,?,'',?)",(u['username'],disc_val,exp,str(datetime.datetime.now())))
   c.execute("UPDATE agent_keys SET used=1, used_by=? WHERE id=?",(u['username'],ak['id']))
   if not is_admin(u):c.execute("UPDATE users SET role='agent' WHERE id=?",(u['id'],))
   c.commit();c.close();return redirect('/profile?tab=agent&activated=1')
  if act=='change_pw':
   cur_pw=request.form.get('cur_pw','').strip();new_pw=request.form.get('new_pw','').strip();new_pw2=request.form.get('new_pw2','').strip()
   if cur_pw!=str(sf(u,'password','')):msg_html="<div class='alert-bar warn'>รหัสผ่านปัจจุบันไม่ถูกต้อง</div>"
   elif len(new_pw)<4:msg_html="<div class='alert-bar warn'>รหัสผ่านใหม่ต้องอย่างน้อย 4 ตัวอักษร</div>"
   elif new_pw!=new_pw2:msg_html="<div class='alert-bar warn'>ยืนยันรหัสผ่านใหม่ไม่ตรงกัน</div>"
   else:
    c.execute("UPDATE users SET password=? WHERE id=?",(new_pw,u['id']));c.commit()
    u=c.execute("SELECT * FROM users WHERE id=?",(u['id'],)).fetchone()
    msg_html="<div class='alert-bar' style='background:rgba(34,197,94,.15);border:1px solid #22c55e;color:#4ade80'>เปลี่ยนรหัสผ่านเรียบร้อยแล้ว</div>"
  if act=='avatar':
   fn=up(request.files.get('avatar'))
   if fn:c.execute("UPDATE users SET avatar=? WHERE id=?",(fn,u['id']));c.commit()
   c.close();return redirect('/profile')

 tab=request.args.get('tab','summary')
 my=c.execute("SELECT * FROM topups WHERE username=? ORDER BY id DESC",(u['username'],)).fetchall()
 ord_cnt=c.execute("SELECT COUNT(*) FROM orders WHERE username=?",(u['username'],)).fetchone()[0]
 ord_sum=c.execute("SELECT COALESCE(SUM(total),0) FROM orders WHERE username=?",(u['username'],)).fetchone()[0]
 ag_info=active_agent(c,u)
 u=c.execute("SELECT * FROM users WHERE id=?",(u['id'],)).fetchone()
 top7=agent_7d_topup(c,u['username'])
 c.close()

 av=sf(u,'avatar','')
 cam_btn="<label for='pro_av_inp' style='position:absolute;right:0;bottom:0;width:28px;height:28px;border-radius:50%;background:var(--primary);color:#fff;display:flex;align-items:center;justify-content:center;cursor:pointer;border:2px solid var(--bg-card)'><i data-lucide='camera' size='13'></i></label><form id='pro_av_frm' method='post' enctype='multipart/form-data' style='display:none'><input type='hidden' name='act' value='avatar'><input id='pro_av_inp' type='file' name='avatar' accept='image/*' onchange='this.form.submit()'></form>"
 ah_inner=f"<img src='/uploads/{av}' style='width:88px;height:88px;border-radius:50%;object-fit:cover;border:2px solid var(--primary);display:block'>" if av else "<div style='width:88px;height:88px;border-radius:50%;background:var(--primary-soft);border:1px solid var(--primary);display:flex;align-items:center;justify-content:center;color:var(--primary)'><i data-lucide='user' size='38'></i></div>"
 ah=f"<div style='position:relative;width:88px;height:88px;margin:0 auto'>{ah_inner}{cam_btn}</div>"

 head_card=f"""
 <div class='box' style='text-align:center;padding:22px 16px'>
  {ah}
  <h2 style='margin:12px 0 6px;font-size:21px'>{u['username'].upper()}</h2>
  <div style='display:flex;justify-content:center'>{user_badges_html(u,ag_info)}</div>
 </div>
 <div class='tab-bar'>
  <a href='/profile?tab=summary' class='tab-btn {"active" if tab=="summary" else ""}'><i data-lucide='home' size='16'></i><span>สรุป</span></a>
  <a href='/profile?tab=account' class='tab-btn {"active" if tab=="account" else ""}'><i data-lucide='user' size='16'></i><span>บัญชี</span></a>
  <a href='/profile?tab=security' class='tab-btn {"active" if tab=="security" else ""}'><i data-lucide='lock' size='16'></i><span>รหัสผ่าน</span></a>
  <a href='/profile?tab=agent' class='tab-btn {"active" if tab=="agent" else ""}'><i data-lucide='users' size='16'></i><span>ตัวแทน</span></a>
 </div>
 """
 if tab=='agent':
  if ag_info:
   pct_ag=int(sf(ag_info,'discount',0) or 0)
   pct_bar=min(100,int((top7/50.0)*100)) if top7>0 else 0
   cd_box=agent_countdown_html(ag_info, style='font-size:17px;font-weight:700;display:block;margin-top:3px')
   body_tab=f"""
   <div class='box'>
    <div style='font-size:18px;font-weight:700'>ระบบตัวแทนจำหน่าย</div>
    <div style='color:var(--text-muted);font-size:12.5px;margin-top:3px'>สถานะโควต้าและสิทธิ์ราคาพิเศษ {f'(ลดราคาสินค้า {pct_ag}%)' if pct_ag>0 else ''}</div>
    <div class='live-total-box' style='margin:14px 0'>
     <div><div style='color:var(--text-muted);font-size:12px'>สถานะ</div><div style='color:var(--primary);font-size:21px;font-weight:700'>Active</div></div>
     <div style='text-align:right'><div style='color:var(--text-muted);font-size:12px'>เหลือเวลา</div>{cd_box}</div>
    </div>
    <div style='display:flex;justify-content:space-between;font-size:12.5px'>
     <span style='color:var(--text-muted)'>ยอดเติมในรอบ 7 วัน</span>
     <b>{top7:.2f} / 50.00 ฿</b>
    </div>
    <div style='width:100%;height:7px;background:var(--bg-card-2);border-radius:99px;overflow:hidden;margin:8px 0'><div style='height:100%;background:var(--primary);width:{pct_bar}%'></div></div>
    <div class='tp-amber'><i data-lucide='alert-triangle' size='15'></i><span>ทำยอดให้ถึง <b>50.00 ฿</b> ก่อนหมดเวลาเพื่อต่ออายุอัตโนมัติ</span></div>
   </div>
   """
  else:
   body_tab="""
   <div class='box'>
    <div style='font-size:18px;font-weight:700'>ระบบตัวแทนจำหน่าย</div>
    <div style='color:var(--text-muted);font-size:12.5px;margin-top:3px'>กรอกคีย์ตัวแทนเพื่อปลดล็อกราคาพิเศษ</div>
    <form method='post' style='margin-top:14px'>
     <input type='hidden' name='act' value='use_agent_key'>
     <input name='code' placeholder='กรอกคีย์ตัวแทนที่นี่' required>
     <button style='margin-top:8px'>เปิดใช้งานตัวแทน</button>
    </form>
   </div>
   """
 elif tab=='account':
  em_txt=sf(u,'email','') or "ยังไม่ได้เชื่อมต่อ"
  reg_txt=fmt_th_date(sf(u,'date',''))
  last_txt=fmt_th_date(sf(u,'last_login','') or sf(u,'date',''))
  body_tab=f"""
  <div class='box'>
   <div style='font-size:17px;font-weight:700;margin-bottom:6px'>ข้อมูลบัญชี</div>
   <div class='acc-row'><span style='color:var(--text-muted)'>ชื่อผู้ใช้</span><b>{u['username']}</b></div>
   <div class='acc-row'><span style='color:var(--text-muted)'>อีเมล</span><b>{em_txt}</b></div>
   <div class='acc-row'><span style='color:var(--text-muted)'>สมัครเมื่อ</span><b>{reg_txt}</b></div>
   <div class='acc-row'><span style='color:var(--text-muted)'>เข้าสู่ระบบล่าสุด</span><b>{last_txt}</b></div>
  </div>
  <div class='box'><h3 style='font-size:15px;margin-bottom:6px'>กรอกโค้ดรับเครดิต</h3><form method='post'><input type='hidden' name='act' value='redeem_credit'><input name='code' placeholder='กรอกโค้ดเครดิต'><button>รับเครดิตทันที</button></form></div>
  """
 elif tab=='security':
  body_tab=f"""
  {msg_html}
  <div class='box'>
   <div style='font-size:17px;font-weight:700;margin-bottom:10px'>เปลี่ยนรหัสผ่าน</div>
   <form method='post'>
    <input type='hidden' name='act' value='change_pw'>
    <div style='font-size:12.5px;color:var(--text-muted)'>รหัสผ่านปัจจุบัน</div>
    <div class='inp-wrap'><span class='inp-ico'><i data-lucide='lock' size='15'></i></span><input id='cpw1' type='password' name='cur_pw' placeholder='รหัสผ่านปัจจุบัน' required><span class='eye-btn' onclick="toggleEye('cpw1')"><i data-lucide='eye' size='15'></i></span></div>
    <div style='font-size:12.5px;color:var(--text-muted)'>รหัสผ่านใหม่</div>
    <div class='inp-wrap'><span class='inp-ico'><i data-lucide='lock' size='15'></i></span><input id='cpw2' type='password' name='new_pw' placeholder='รหัสผ่านใหม่' required><span class='eye-btn' onclick="toggleEye('cpw2')"><i data-lucide='eye' size='15'></i></span></div>
    <div style='font-size:12.5px;color:var(--text-muted)'>ยืนยันรหัสผ่านใหม่</div>
    <div class='inp-wrap'><span class='inp-ico'><i data-lucide='lock' size='15'></i></span><input id='cpw3' type='password' name='new_pw2' placeholder='ยืนยันรหัสผ่านใหม่' required><span class='eye-btn' onclick="toggleEye('cpw3')"><i data-lucide='eye' size='15'></i></span></div>
    <button style='margin-top:10px'>บันทึกรหัสผ่านใหม่</button>
   </form>
  </div>
  """
 elif tab=='topups':
  body_tab="<div class='box'><h3 style='font-size:16px;margin-bottom:8px'>ประวัติการเติมเงิน</h3>"
  for t in my:body_tab+=f"<div class='acc-row'><span>฿{fp(t['amount'])} · {t['method']}</span><b>{t['status']}</b></div>"
  if not my:body_tab+="<p style='color:var(--text-muted);font-size:13px'>ยังไม่มีรายการเติมเงิน</p>"
  body_tab+="</div>"
 else:
  ag_sub_txt=f"Active · เหลือ {agent_countdown_html(ag_info)}" if ag_info else "จัดการสิทธิ์และรับราคาตัวแทน"
  adm_lnk="<a href='/admin' class='lnk-card' style='border-color:var(--primary)'><div class='lnk-ico'><i data-lucide='shield' size='19'></i></div><div style='flex:1'><div style='font-weight:600;font-size:15px'>แผงผู้ดูแลระบบ</div><div style='color:var(--text-muted);font-size:12px'>จัดการสินค้า สต็อก และตั้งค่าร้าน</div></div><i data-lucide='chevron-right' size='17' style='color:var(--text-muted)'></i></a>" if is_admin(u) else ""
  body_tab=f"""
  <div class='box'>
   <div style='color:var(--text-muted);font-size:12.5px'>ยอดเงินคงเหลือ</div>
   <div style='display:flex;justify-content:space-between;align-items:center;margin-top:6px'>
    <div style='font-size:28px;font-weight:700;color:var(--primary)'>฿{float(u['coin']):.2f}</div>
    <a href='/topup' class='btn-red' style='padding:9px 14px'><i data-lucide='plus' size='15'></i> เติมเงิน</a>
   </div>
  </div>
  <div class='stats-grid'>
   <div class='stat-box'><div class='stat-label'><i data-lucide='shopping-bag' size='14'></i> คำสั่งซื้อ</div><div class='stat-val'>{ord_cnt}<small>รายการ</small></div></div>
   <div class='stat-box'><div class='stat-label'><i data-lucide='wallet' size='14'></i> ยอดซื้อรวม</div><div class='stat-val' style='color:var(--primary)'>฿{fp(ord_sum)}</div></div>
  </div>
  {adm_lnk}
  <a href='/history' class='lnk-card'><div class='lnk-ico'><i data-lucide='history' size='19'></i></div><div style='flex:1'><div style='font-weight:600;font-size:15px'>ประวัติการซื้อ</div><div style='color:var(--text-muted);font-size:12px'>ดูคำสั่งซื้อและคีย์ทั้งหมด</div></div><i data-lucide='chevron-right' size='17' style='color:var(--text-muted)'></i></a>
  <a href='/profile?tab=topups' class='lnk-card'><div class='lnk-ico'><i data-lucide='receipt' size='19'></i></div><div style='flex:1'><div style='font-weight:600;font-size:15px'>ประวัติการเติมเงิน</div><div style='color:var(--text-muted);font-size:12px'>ตรวจสอบสถานะการเติมเงิน</div></div><i data-lucide='chevron-right' size='17' style='color:var(--text-muted)'></i></a>
  <a href='/profile?tab=agent' class='lnk-card'><div class='lnk-ico'><i data-lucide='users' size='19'></i></div><div style='flex:1'><div style='font-weight:600;font-size:15px'>ระบบตัวแทน</div><div style='color:var(--text-muted);font-size:12px'>{ag_sub_txt}</div></div><i data-lucide='chevron-right' size='17' style='color:var(--text-muted)'></i></a>
  """
 return base(head_card+body_tab, active_nav="home")

@app.route('/history')
def history():
 u=cur()
 if not u:return redirect('/login')
 c=db()
 o=c.execute("SELECT * FROM orders WHERE username=? ORDER BY id DESC",(u['username'],)).fetchall()
 prod_imgs={}
 for p in c.execute("SELECT name, img FROM products").fetchall():
  if sf(p,'img',''):prod_imgs[p['name']]=sf(p,'img','')
 c.close()
 b="""
 <div style='display:flex;align-items:center;gap:12px;margin:16px 0 8px'>
  <div class='lnk-ico'><i data-lucide='history' size='20'></i></div>
  <div>
   <h2 style='margin:0;font-size:21px'>ประวัติ<span style='color:var(--primary)'>การซื้อ</span></h2>
   <div style='color:var(--text-muted);font-size:12px'>ตรวจสอบประวัติรายการและคีย์ใช้งานทั้งหมดของคุณ</div>
  </div>
 </div>
 <input placeholder='ค้นหาชื่อสินค้าหรือรหัสออเดอร์...' oninput='filterOrders(this.value)'>
 """
 for x in o:
  raw_nm=sf(x,'product_name','')
  base_nm=raw_nm.split(' - ')[0].strip() if ' - ' in raw_nm else raw_nm
  var_nm=raw_nm.split(' - ',1)[1].strip() if ' - ' in raw_nm else f"{x['qty']} ชิ้น"
  im=sf(x,'product_img','') or prod_imgs.get(base_nm,'') or prod_imgs.get(raw_nm,'')
  th=f"<img src='/uploads/{im}' class='ord-thumb' style='object-fit:cover'>" if im else "<div class='ord-thumb'><i data-lucide='package' size='24'></i></div>"
  ord_no=f"#ORD{8000+int(x['id'])}"
  dt_s=str(sf(x,'date',''))[:16].replace('T',' ')
  codes_raw=sf(x,'codes','')
  codes_js=json.dumps(codes_raw)
  meta_js=json.dumps(f"{raw_nm} ({x['qty']} ชิ้น) · {ord_no} · {dt_s}")
  title_js=json.dumps(base_nm)
  srch=(raw_nm+" "+ord_no+" "+dt_s).lower().replace("'","")
  b+=f"""
  <div class='ord-card' data-search='{srch}'>
   <div class='ord-top'>
    {th}
    <div style='min-width:0;flex:1'>
     <div style='font-weight:600;font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis'>{base_nm}</div>
     <span class='ord-pill'>{var_nm} · {x['qty']} ชิ้น</span>
     <div style='color:var(--text-muted);font-size:11.5px;margin-top:5px'><b>{ord_no}</b> · {dt_s}</div>
    </div>
   </div>
   <div class='ord-foot'>
    <div>
     <div style='color:var(--text-muted);font-size:11px'>ราคาชำระ</div>
     <div style='color:var(--primary);font-size:18px;font-weight:700'>฿{float(x['total']):.2f}</div>
    </div>
    <button type='button' class='ord-btn' onclick='openKeyModal({title_js},{meta_js},{codes_js})'>ดูคีย์ใช้งาน <i data-lucide='chevron-right' size='14'></i></button>
   </div>
  </div>
  """
 if not o:b+="<div class='box' style='color:var(--text-muted);text-align:center'>ยังไม่มีประวัติการสั่งซื้อ</div>"
 return base(b, active_nav="history")

@app.route('/notifications')
def notifications():
 u=cur()
 if not is_admin(u):return redirect('/?enter=1')
 c=db();ns=c.execute("SELECT * FROM notifications ORDER BY id DESC LIMIT 50").fetchall();c.close()
 b="<div class='box' style='display:flex;justify-content:space-between;align-items:center'><h3 style='margin:0;font-size:17px'>แจ้งเตือนระบบ</h3><form method='post' action='/notifications/read_all' style='margin:0'><button style='width:auto;margin:0;padding:7px 12px;font-size:12.5px'>อ่านทั้งหมดแล้ว</button></form></div>"
 for n in ns:
  det=sf(n,'detail','')
  env_copy=""
  if n['type']=='envelope' or ('gift.truemoney.com' in det) or det.startswith('http'):
   det_js=json.dumps(det)
   env_copy=f"<div class='env-box'><span style='color:var(--primary);font-size:12px;word-break:break-all'>{det}</span><button type='button' class='copy-env-btn' onclick='copyText({det_js},this)'>คัดลอก</button></div>"
  border_c="var(--border)" if n['is_read']==1 else "var(--primary)"
  b+=f"<div class='box' style='border-color:{border_c}'><b>{n['message']}</b>{env_copy}<p style='color:var(--text-muted);font-size:12px;margin:4px 0 8px'>{det} · {n['date']}</p><div style='display:flex;gap:8px'><a href='{n['link']}' class='btn-red' style='padding:7px 12px;font-size:12.5px'>จัดการ</a><form method='post' action='/notifications/read/{n['id']}' style='margin:0'><button class='btn-outline' style='width:auto;margin:0;padding:7px 12px;font-size:12.5px'>อ่านแล้ว</button></form></div></div>"
 if not ns:b+="<div class='box' style='color:var(--text-muted);text-align:center'>ยังไม่มีแจ้งเตือน</div>"
 return base(b, active_nav="home")

@app.route('/notifications/read/<int:nid>',methods=['POST'])
def read_one(nid):
 u=cur()
 if not is_admin(u):return redirect('/?enter=1')
 c=db();c.execute("UPDATE notifications SET is_read=1 WHERE id=?",(nid,));c.commit();c.close();return redirect('/notifications')

@app.route('/notifications/read_all',methods=['POST'])
def read_all():
 u=cur()
 if not is_admin(u):return redirect('/?enter=1')
 c=db();c.execute("UPDATE notifications SET is_read=1");c.commit();c.close();return redirect('/notifications')

@app.route('/api/unread')
def api_unread():
 u=cur()
 if not is_admin(u):return {"unread":0}
 return {"unread":unread()}

@app.route('/admin',methods=['GET','POST'])
def admin():
 u=cur()
 if not is_admin(u):return redirect('/login')
 c=db()
 if request.method=='POST':
  act=request.form.get('act')
  if act=='set_maintenance':
   m_on=1 if request.form.get('maintenance_on') else 0
   m_msg=(request.form.get('maintenance_msg','') or '').strip() or 'กำลังปิดปรับปรุงระบบและอัปเดตเว็บไซต์ชั่วคราว ขออภัยในความไม่สะดวกครับ'
   c.execute("UPDATE settings SET maintenance_on=?, maintenance_msg=? WHERE id=1",(m_on,m_msg))
   c.commit();write_auto_backup(c);c.close();return redirect('/admin?saved=1')
  if act=='save_all':
   c.execute("UPDATE settings SET shop_name=?, promptpay=?, truemoney_phone=?, bank_name=?, bank_acc_name=?, bank_acc_no=?, auto_check=? WHERE id=1",(request.form.get('shop_name','tim SHOP'),request.form.get('promptpay',''),request.form.get('truemoney_phone',''),request.form.get('bank_name','ธนาคารกสิกรไทย'),request.form.get('bank_acc_name',''),request.form.get('bank_acc_no',''),1 if request.form.get('auto_check') else 0))
   for fd in ['logo','banner','news_img']:
    fn=up(request.files.get(fd))
    if fn:c.execute(f"UPDATE settings SET {fd}=? WHERE id=1",(fn,))
   c.commit();write_auto_backup(c);c.close();return redirect('/admin?saved=1')
  if act=='set_discount':
   c.execute("UPDATE settings SET disc_on=?, disc_type=?, disc_val=?, disc_label=?, disc_start=?, disc_end=? WHERE id=1",(1 if request.form.get('disc_on') else 0,request.form.get('disc_type','percent'),float(request.form.get('disc_val',0) or 0),request.form.get('disc_label','จัดโปรโมชั่น').strip() or 'จัดโปรโมชั่น',request.form.get('disc_start','').strip(),request.form.get('disc_end','').strip()))
   c.commit();write_auto_backup(c);c.close();return redirect('/admin?saved=1')
  if act=='save_prod_status':
   st_badge=(request.form.get('prod_status','safe') or 'safe').strip().lower()
   is_upd_val=1 if st_badge=='updating' else 0
   is_pop_val=1 if request.form.get('is_popular') else 0
   ap_val=pp(request.form.get('agent_price','0'))
   c.execute("UPDATE products SET agent_price=?, status_badge=?, is_updating=?, is_popular=? WHERE id=?",(ap_val,st_badge,is_upd_val,is_pop_val,request.form.get('pid')))
   c.commit();write_auto_backup(c);c.close();return redirect('/admin?saved=1')
  if act=='toggle_popular':
   c.execute("UPDATE products SET is_popular=1-COALESCE(is_popular,1) WHERE id=?",(request.form.get('pid'),));c.commit()
  if act=='toggle_updating':
   c.execute("UPDATE products SET is_updating=1-COALESCE(is_updating,0) WHERE id=?",(request.form.get('pid'),));c.commit()
  if act=='add_cat':
   try:c.execute("INSERT INTO categories(name,icon,order_num) VALUES(?,?,?)",(request.form.get('cat_name','').strip(),'box',int(request.form.get('cat_order',0) or 0)));c.commit()
   except:pass
  if act=='del_cat':
   c.execute("DELETE FROM categories WHERE id=?",(request.form.get('cat_id'),));c.execute("UPDATE products SET category_id=0 WHERE category_id=?",(request.form.get('cat_id'),));c.commit()
  if act=='add_zone':
   c.execute("INSERT INTO zones(name,icon,order_num,img) VALUES(?,?,?,?)",(request.form.get('zone_name'),'tag',request.form.get('zone_order',0),up(request.files.get('zone_img'))));c.commit()
  if act=='edit_zone':
   zid_val=request.form.get('zone_id')
   cur_z=c.execute("SELECT * FROM zones WHERE id=?",(zid_val,)).fetchone()
   if cur_z:
    z_name=(request.form.get('zone_name') or sf(cur_z,'name','')).strip() or sf(cur_z,'name','')
    z_ord=int(float(request.form.get('zone_order', sf(cur_z,'order_num',0)) or 0))
    fn=up(request.files.get('zone_img'))
    if fn:
     c.execute("UPDATE zones SET name=?, order_num=?, img=? WHERE id=?",(z_name,z_ord,fn,zid_val))
    else:
     c.execute("UPDATE zones SET name=?, order_num=? WHERE id=?",(z_name,z_ord,zid_val))
    c.commit()
  if act=='del_zone':c.execute("DELETE FROM zones WHERE id=?",(request.form.get('zone_id'),));c.commit()
  if act=='add_product':
   ap_val=pp(request.form.get('agent_price','0'))
   c.execute("INSERT INTO products(zone_id,category_id,name,price,agent_price,desc,img,stock,is_popular,is_updating,status_badge,date) VALUES(?,?,?,?,?,?,?,?,1,0,'safe',?)",(request.form.get('zone_id'),int(request.form.get('category_id',0) or 0),request.form.get('pname'),pp(request.form.get('price')),ap_val,request.form.get('desc',''),up(request.files.get('pimg')),request.form.get('stock',''),str(datetime.datetime.now())));c.commit()
  if act=='set_product_agent_price':
   ap_val=pp(request.form.get('agent_price','0'))
   c.execute("UPDATE products SET agent_price=? WHERE id=?",(ap_val,request.form.get('pid')));c.commit()
  if act=='del_product':c.execute("DELETE FROM products WHERE id=?",(request.form.get('pid'),));c.commit()
  if act=='add_variant':
   vap_val=pp(request.form.get('vagent_price','0'))
   c.execute("INSERT INTO variants(product_id,name,price,agent_price,stock,date) VALUES(?,?,?,?,?,?)",(request.form.get('pid'),request.form.get('vname'),pp(request.form.get('vprice')),vap_val,request.form.get('vstock',''),str(datetime.datetime.now())));c.commit()
  if act=='del_variant':c.execute("DELETE FROM variants WHERE id=?",(request.form.get('vid'),));c.commit()
  if act=='topup_action':
   t=c.execute("SELECT * FROM topups WHERE id=?",(request.form.get('tid'),)).fetchone()
   if t:
    if request.form.get('action')=='approve':
     c.execute("UPDATE users SET coin=coin+? WHERE username=?",(t['amount'],t['username']))
     c.execute("UPDATE topups SET status='approved' WHERE id=?",(t['id'],))
     c.commit()
     if check_auto_renew_agent(c,t['username']):
      noti('agent',t['username'],7,f"ต่ออายุตัวแทนอัตโนมัติ +7 วัน {t['username']}","ทำยอดครบ 50.00 บาท ในรอบ 7 วัน")
    else:
     c.execute("UPDATE topups SET status='rejected' WHERE id=?",(t['id'],))
     c.commit()
  if act=='add_credit':
   try:c.execute("INSERT INTO credit_codes(code,amount) VALUES(?,?)",(request.form.get('code'),pp(request.form.get('amount'))));c.commit()
   except:pass
  if act=='del_credit':c.execute("DELETE FROM credit_codes WHERE id=?",(request.form.get('cid'),));c.commit()
  if act=='add_agent_key':
   code=(request.form.get('code','') or '').strip().upper()
   if not code:code="TIM-"+"".join(random.choices(string.ascii_uppercase+string.digits,k=6))
   d_raw=(request.form.get('discount','') or '').strip()
   days_raw=(request.form.get('days','') or '').strip()
   d_val=int(float(d_raw)) if d_raw else 0
   days_val=int(float(days_raw)) if days_raw else 30
   try:c.execute("INSERT INTO agent_keys(code,discount,days,price,created_by,date) VALUES(?,?,?,0,?,?)",(code,d_val,days_val,u['username'],str(datetime.datetime.now())));c.commit()
   except:pass
  if act=='del_agent_key':c.execute("DELETE FROM agent_keys WHERE id=?",(request.form.get('kid'),));c.commit()
  if act=='add_coupon':
   try:c.execute("INSERT INTO coupons(code,value,type,max_use,used,active) VALUES(?,?,?,?,0,1)",(request.form.get('coupon_code','').strip().upper(),float(request.form.get('coupon_value',0) or 0),request.form.get('coupon_type','percent'),int(request.form.get('coupon_max_use',0) or 0)));c.commit()
   except:pass
  if act=='del_coupon':c.execute("DELETE FROM coupons WHERE id=?",(request.form.get('coupon_id'),));c.commit()
  if act=='add_stock_all':
   kind=request.form.get('kind');sid=request.form.get('item_id');ns=request.form.get('add_stock','').strip()
   if sid and ns:
    tbl='products' if kind=='product' else 'variants';old=c.execute(f"SELECT stock FROM {tbl} WHERE id=?",(sid,)).fetchone()[0] or '';c.execute(f"UPDATE {tbl} SET stock=? WHERE id=?",(old+NL+ns if old else ns,sid));c.commit()
  if act=='edit_user':
   c.execute("UPDATE users SET username=?, password=?, coin=?, role=? WHERE id=?",(request.form.get('new_username'),request.form.get('new_password'),pp(request.form.get('new_coin')),request.form.get('new_role'),request.form.get('uid')))
   c.commit()
  if act=='restore_all':
   bf=request.files.get('backup_file')
   try:
    if bf and bf.filename:
     data=json.loads(bf.read().decode('utf-8'))
    else:
     p='/sdcard/Download/backup_timshop.json' if os.path.exists('/sdcard/Download/backup_timshop.json') else 'backup_timshop.json'
     with open(p,encoding='utf-8') as f:data=json.load(f)
    for fn,b64 in data.get('files',{}).items():
     try:
      with open(os.path.join(UPLOAD_FOLDER,os.path.basename(fn)),'wb') as wf:wf.write(base64.b64decode(b64))
     except:pass
    if data.get('settings'):
     s=data['settings'][0]
     c.execute("UPDATE settings SET logo=?, banner=?, news_img=?, shop_name=?, promptpay=?, truemoney_phone=?, bank_name=?, bank_acc_name=?, bank_acc_no=?, auto_check=?, disc_on=?, disc_type=?, disc_val=?, disc_label=?, disc_start=?, disc_end=?, maintenance_on=?, maintenance_msg=? WHERE id=1",(s.get('logo',''),s.get('banner',''),s.get('news_img',''),s.get('shop_name','tim SHOP'),s.get('promptpay',''),s.get('truemoney_phone',''),s.get('bank_name','ธนาคารกสิกรไทย'),s.get('bank_acc_name',''),s.get('bank_acc_no',''),s.get('auto_check',1),s.get('disc_on',0),s.get('disc_type','percent'),s.get('disc_val',0),s.get('disc_label','จัดโปรโมชั่น'),s.get('disc_start',''),s.get('disc_end',''),s.get('maintenance_on',0),s.get('maintenance_msg','กำลังปิดปรับปรุงระบบและอัปเดตเว็บไซต์ชั่วคราว ขออภัยในความไม่สะดวกครับ')))
    for t in ['categories','zones','products','variants','coupons','credit_codes','agent_keys','agents','topups']:
     if t in data:c.execute(f"DELETE FROM {t}")
    for ct in data.get('categories',[]):c.execute("INSERT OR REPLACE INTO categories(id,name,icon,order_num) VALUES(?,?,?,?)",(ct['id'],ct['name'],ct.get('icon','box'),ct.get('order_num',0)))
    for z in data.get('zones',[]):c.execute("INSERT OR REPLACE INTO zones(id,name,icon,order_num,img) VALUES(?,?,?,?,?)",(z['id'],z['name'],z.get('icon','tag'),z.get('order_num',0),z.get('img','')))
    for pr in data.get('products',[]):c.execute("INSERT OR REPLACE INTO products(id,zone_id,category_id,name,price,agent_price,desc,img,stock,is_popular,is_updating,status_badge,date) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",(pr['id'],pr['zone_id'],pr.get('category_id',0),pr['name'],pr['price'],pr.get('agent_price',0),pr.get('desc',''),pr.get('img',''),pr.get('stock',''),pr.get('is_popular',1),pr.get('is_updating',0),pr.get('status_badge','safe'),pr.get('date','')))
    for v in data.get('variants',[]):c.execute("INSERT OR REPLACE INTO variants(id,product_id,name,price,agent_price,stock,date) VALUES(?,?,?,?,?,?,?)",(v['id'],v['product_id'],v['name'],v['price'],v.get('agent_price',0),v.get('stock',''),v.get('date','')))
    for cp in data.get('coupons',[]):c.execute("INSERT OR REPLACE INTO coupons(id,code,value,type,max_use,used,active) VALUES(?,?,?,?,?,?,?)",(cp['id'],cp['code'],cp['value'],cp['type'],cp['max_use'],cp['used'],cp['active']))
    for cc in data.get('credit_codes',[]):c.execute("INSERT OR REPLACE INTO credit_codes(id,code,amount,used_by,used) VALUES(?,?,?,?,?)",(cc['id'],cc['code'],cc['amount'],cc.get('used_by',''),cc.get('used',0)))
    for ak in data.get('agent_keys',[]):c.execute("INSERT OR REPLACE INTO agent_keys(id,code,discount,days,price,created_by,used_by,used,date) VALUES(?,?,?,?,?,?,?,?,?)",(ak['id'],ak['code'],ak.get('discount',10),ak.get('days',30),ak.get('price',0),ak.get('created_by','admin'),ak.get('used_by',''),ak.get('used',0),ak.get('date','')))
    for ag in data.get('agents',[]):c.execute("INSERT OR REPLACE INTO agents(id,username,discount,expire,renewed_cycle,date) VALUES(?,?,?,?,?,?)",(ag['id'],ag['username'],ag.get('discount',10),ag.get('expire',''),ag.get('renewed_cycle',''),ag.get('date','')))
    for t in data.get('topups',[]):c.execute("INSERT OR REPLACE INTO topups(id,username,amount,method,slip,envelope_link,phone,status,date) VALUES(?,?,?,?,?,?,?,?,?)",(t['id'],t['username'],t['amount'],t.get('method',''),t.get('slip',''),t.get('envelope_link',''),t.get('phone',''),t.get('status','pending'),t.get('date','')))
    c.commit();c.close();return base("<div class='box'><h3>กู้คืนข้อมูลทั้งหมดเรียบร้อยแล้ว</h3><a href='/admin' class='btn-red' style='margin-top:10px'>กลับแผงผู้ดูแล</a></div>")
   except Exception as e:c.close();return base(f"<div class='box'>กู้ข้อมูลไม่สำเร็จ: {e}</div>")
 html=admin_html(u);c.close();return base(html)

@app.route('/backup')
def backup():
 u=cur()
 if not is_admin(u):return redirect('/login')
 js=write_auto_backup()
 return Response(js,mimetype='application/json',headers={'Content-Disposition':'attachment;filename=backup_timshop.json'})

init()
if __name__=='__main__':
 port=int(os.environ.get('PORT',5000))
 app.run(host='0.0.0.0',port=port,debug=False)
