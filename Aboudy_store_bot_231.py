# galaxy_store_bot.py
# Galaxy Store Bot - متجر خيالي متكامل (Telebot) - كامل باللغة العربية
# متطلبات: pip install pyTelegramBotAPI

import telebot
from telebot import types
import json
import os
import time
import uuid
import threading

# ========================= إعدادات - عدلها قبل التشغيل =========================
TOKEN = "8454219687:AAElFIMNH3WnqOOt5eqMqvIor3NJUMte3gY"            # ضع توكن البوت هنا قبل التشغيل
ADMIN_ID = 7696895035                     # ضع آيدي الأدمن هنا (رقم)
DATA_DIR = "data"

# ================ ملفات التخزين ==================
USERS_FILE = os.path.join(DATA_DIR, "users.json")
PRODUCTS_FILE = os.path.join(DATA_DIR, "products.json")
ORDERS_FILE = os.path.join(DATA_DIR, "orders.json")
GIFTS_FILE = os.path.join(DATA_DIR, "gifts.json")
TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
REFERRALS_FILE = os.path.join(DATA_DIR, "referrals.json")
MARKET_FILE = os.path.join(DATA_DIR, "usermarket.json")
BLACKLIST_FILE = os.path.join(DATA_DIR, "blacklist.json")
DISCOUNTS_FILE = os.path.join(DATA_DIR, "discounts.json")
AFFILIATES_FILE = os.path.join(DATA_DIR, "affiliates.json")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# ========================= مساعدات التخزين =========================
def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)

def load_json(path):
    ensure_data_dir()
    if not os.path.exists(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_json(path, data):
    ensure_data_dir()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# init files if not exist
for p in [USERS_FILE, PRODUCTS_FILE, ORDERS_FILE, GIFTS_FILE, TASKS_FILE, REFERRALS_FILE, MARKET_FILE, BLACKLIST_FILE, DISCOUNTS_FILE, AFFILIATES_FILE]:
    if not os.path.exists(p):
        save_json(p, {})

# load memory
users = load_json(USERS_FILE)
products = load_json(PRODUCTS_FILE)
orders = load_json(ORDERS_FILE)
gifts = load_json(GIFTS_FILE)
tasks = load_json(TASKS_FILE)
referrals = load_json(REFERRALS_FILE)
market = load_json(MARKET_FILE)
blacklist = load_json(BLACKLIST_FILE)
discounts = load_json(DISCOUNTS_FILE)
affiliates = load_json(AFFILIATES_FILE)

# ========================= أدوات مساعدة =========================
def now():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())

def is_admin(uid):
    try:
        return int(uid) == int(ADMIN_ID)
    except:
        return False

def ensure_user(user):
    uid = str(user.id if hasattr(user, "id") else user.get("id"))
    if uid in blacklist:
        return False
    if uid not in users:
        users[uid] = {
            "first_name": (user.first_name if hasattr(user, "first_name") else user.get("first_name","")) or "",
            "username": (user.username if hasattr(user, "username") else user.get("username","")) or "",
            "points": 0,
            "joined": now(),
            "level": "Bronze",
            "purchases": 0,
            "spent": 0,
            "referrals": 0
        }
        save_json(USERS_FILE, users)
    else:
        changed = False
        if hasattr(user, "first_name") and user.first_name and users[uid].get("first_name") != user.first_name:
            users[uid]["first_name"] = user.first_name; changed = True
        if hasattr(user, "username") and user.username and users[uid].get("username") != user.username:
            users[uid]["username"] = user.username; changed = True
        if changed:
            save_json(USERS_FILE, users)
    return True

def set_points(uid, amount):
    uid = str(uid)
    ensure_user({"id": uid, "first_name":"", "username":""})
    users[uid]["points"] = int(amount)
    save_json(USERS_FILE, users)

def change_points(uid, delta):
    uid = str(uid)
    ensure_user({"id": uid, "first_name":"", "username":""})
    users[uid]["points"] = users[uid].get("points",0) + int(delta)
    save_json(USERS_FILE, users)

def create_product(name, price, desc="", image="", category="عام", delivery=None, stock=9999):
    pid = "P" + uuid.uuid4().hex[:8]
    products[pid] = {
        "id": pid, "name": name, "price": float(price), "desc": desc, "image": image,
        "category": category, "delivery": delivery, "stock": int(stock), "discount": None
    }
    save_json(PRODUCTS_FILE, products)
    return pid

def update_product(pid, data):
    if pid in products:
        products[pid].update(data)
        save_json(PRODUCTS_FILE, products)
        return True
    return False

def delete_product(pid):
    if pid in products:
        del products[pid]
        save_json(PRODUCTS_FILE, products)
        return True
    return False

def create_order(uid, pid, qty=1, status="pending"):
    oid = "O" + str(int(time.time())) + "_" + uuid.uuid4().hex[:5]
    orders[oid] = {
        "order_id": oid, "user_id": str(uid), "product_id": pid, "quantity": int(qty),
        "status": status, "created_at": now()
    }
    save_json(ORDERS_FILE, orders)
    return oid

def create_gift(points, uses, created_by):
    code = "GIFT_" + uuid.uuid4().hex[:8].upper()
    gifts[code] = {"code":code, "points":int(points), "uses_left":int(uses), "uses_total":int(uses), "created_by":str(created_by), "used_by":[], "created_at": now()}
    save_json(GIFTS_FILE, gifts)
    return code

def redeem_gift(code, uid):
    if code not in gifts:
        return False, "الكود غير موجود."
    g = gifts[code]
    if g.get("uses_left",0) <= 0:
        return False, "انتهت الاستخدامات."
    if str(uid) in g.get("used_by",[]):
        return False, "لقد استخدمت هذا الكود مسبقًا."
    change_points(uid, g["points"])
    g["used_by"].append(str(uid))
    g["uses_left"] = g.get("uses_left",0) - 1
    save_json(GIFTS_FILE, gifts)
    return True, f"حصلت على {g['points']} نقطة."

def apply_discount(code, price):
    d = discounts.get(code)
    if not d:
        return price, None
    if d.get("expires"):
        try:
            exp = time.mktime(time.strptime(d["expires"], "%Y-%m-%d"))
            if time.time() > exp + 86400:
                return price, None
        except:
            pass
    pct = float(d.get("pct", 0))
    new_price = int(price * (1 - pct/100))
    return new_price, pct

def add_referral(user_id, referrer_id):
    uid = str(user_id); rid = str(referrer_id)
    if uid in referrals: return False
    referrals[uid] = rid
    save_json(REFERRALS_FILE, referrals)
    change_points(rid, 10)
    change_points(uid, 5)
    users.setdefault(rid, {}).setdefault("referrals", 0)
    users[rid]["referrals"] = users[rid].get("referrals",0) + 1
    save_json(USERS_FILE, users)
    return True

# ========================= تهيئة المهام الافتراضية =========================
def init_default_tasks():
    if not tasks:
        t1 = {"id":"T1","title":"سجل دخول يومي","points":2,"active":True}
        t2 = {"id":"T2","title":"مشاركة البوت مع صديق","points":2,"active":True}
        t3 = {"id":"T3","title":"تقييم منتج","points":2,"active":True}
        tasks[t1["id"]] = t1; tasks[t2["id"]] = t2; tasks[t3["id"]] = t3
        save_json(TASKS_FILE, tasks)

init_default_tasks()

# ========================= الواجهات الأساسية للمستخدم باللغة العربية =========================
MAIN_MENU = types.ReplyKeyboardMarkup(resize_keyboard=True)
MAIN_MENU.row("🛒 المتجر", "📦 طلباتي")
MAIN_MENU.row("🎁 رصيدي", "💸 كسب نقاط")
MAIN_MENU.row("🛠 الدعم")

@bot.message_handler(commands=["start"])
def cmd_start(m):
    ensure_user(m.from_user)
    kb = MAIN_MENU
    text = f"مرحبًا {m.from_user.first_name or ''} في Aboudy Store🏪 🌌\n للتواصل مع المطور👨🏻‍💻: @aboudy231"
    if is_admin(m.from_user.id):
        kb.row("⚙️ لوحة الأدمن")
    bot.send_message(m.chat.id, text, reply_markup=kb)

# تصفح المتجر حسب الأقسام
@bot.message_handler(func=lambda mm: mm.text == "🛒 المتجر")
def show_store(m):
    if not ensure_user(m.from_user):
        bot.send_message(m.chat.id, "أنت محظور من البوت.")
        return
    if not products:
        bot.send_message(m.chat.id, "لا توجد منتجات الآن.")
        return
    cats = {}
    for pid,p in products.items():
        cats.setdefault(p.get("category","عام"), []).append(pid)
    kb = types.InlineKeyboardMarkup()
    for cat in cats.keys():
        kb.add(types.InlineKeyboardButton(cat, callback_data=f"cat_{cat}"))
    bot.send_message(m.chat.id, "اختر المنتج", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("cat_"))
def show_category(c):
    cat = c.data.split("_",1)[1]
    items = [p for p in products.values() if p.get("category") == cat]
    if not items:
        bot.answer_callback_query(c.id, "لا توجد منتجات في هذا القسم.")
        return
    for p in items:
        caption = f"<b>{p['name']}</b>\n{p.get('desc','')}\n\n💲 السعر: {int(p['price'])} نقطة\nقسم: {p.get('category')}"
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("🛒 اشتري", callback_data=f"buy_{p['id']}"))
        kb.add(types.InlineKeyboardButton("ℹ️ تفاصيل", callback_data=f"info_{p['id']}"))
        try:
            if p.get("image"):
                bot.send_photo(c.message.chat.id, p["image"], caption=caption, parse_mode="HTML", reply_markup=kb)
            else:
                bot.send_message(c.message.chat.id, caption, parse_mode="HTML", reply_markup=kb)
        except Exception:
            bot.send_message(c.message.chat.id, caption, parse_mode="HTML", reply_markup=kb)
    bot.answer_callback_query(c.id)

@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("info_"))
def product_info(c):
    pid = c.data.split("_",1)[1]
    p = products.get(pid)
    if not p:
        bot.answer_callback_query(c.id, "المنتج غير موجود.", show_alert=True)
        return
    txt = f"<b>{p['name']}</b>\n\n{p.get('desc','')}\n\n💲 السعر: {int(p['price'])} نقطة\nقسم: {p.get('category')}\nID: <code>{pid}</code>"
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("🛒 اشتري الآن", callback_data=f"buy_{pid}"))
    bot.send_message(c.message.chat.id, txt, parse_mode="HTML", reply_markup=kb)
    bot.answer_callback_query(c.id)

@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("buy_"))
def buy_start(c):
    pid = c.data.split("_",1)[1]
    p = products.get(pid)
    if not p:
        bot.answer_callback_query(c.id, "المنتج غير موجود.", show_alert=True)
        return
    kb = types.InlineKeyboardMarkup()
    for q in [1,2,3]:
        kb.add(types.InlineKeyboardButton(f"{q} × ({int(p['price']*q)} نقطة)", callback_data=f"confirm_{pid}_{q}"))
    bot.send_message(c.message.chat.id, f"اختر الكمية من {p['name']}:", reply_markup=kb)
    bot.answer_callback_query(c.id)

@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("confirm_"))
def confirm_buy(c):
    parts = c.data.split("_")
    pid = parts[1]; qty = int(parts[2])
    p = products.get(pid)
    if not p:
        bot.answer_callback_query(c.id, "المنتج غير موجود.", show_alert=True); return
    uid = str(c.from_user.id)
    ensure_user(c.from_user)
    price = int(p['price'] * qty)
    if p.get("discount"):
        price, pct = apply_discount(p.get("discount"), price)
    pts = users.get(uid, {}).get("points", 0)
    if pts < price:
        oid = create_order(uid, pid, qty, status="pending")
        bot.send_message(c.message.chat.id, f"رصيدك: {pts} نقطة. السعر: {price} نقطة.\nتم إنشاء طلب #{oid} كـ انتظار. تواصل مع الأدمن لشحن رصيدك.")
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton("وضع كمشحن", callback_data=f"ship_{oid}"), types.InlineKeyboardButton("إلغاء الطلب", callback_data=f"cancel_{oid}"))
        bot.send_message(ADMIN_ID, f"طلب قيد الانتظار #{oid}\nالزبون: {users.get(uid,{}).get('first_name','-')} (id:{uid})\nالمنتج: {p['name']} x{qty}\nالمطلوب: {price} نقطة", reply_markup=kb)
        bot.answer_callback_query(c.id, "رصيد غير كافٍ — تم إنشاء طلب انتظار.")
        return
    change_points(uid, -price)
    oid = create_order(uid, pid, qty, status="delivered")
    users[uid]["purchases"] = users[uid].get("purchases",0) + 1
    users[uid]["spent"] = users[uid].get("spent",0) + price
    save_json(USERS_FILE, users)
    delivery = p.get("delivery")
    if delivery:
        dtype = delivery.get("type")
        val = delivery.get("value")
        if dtype == "link":
            bot.send_message(c.message.chat.id, f"✅ تم الدفع بنجاح! رابط التحميل:\n{val}")
        elif dtype == "file":
            try:
                if isinstance(val, str) and val.startswith("http"):
                    bot.send_message(c.message.chat.id, f"✅ تم الدفع! رابط الملف:\n{val}")
                else:
                    bot.send_document(c.message.chat.id, val, caption=f"ملف المنتج: {p['name']}")
            except Exception as e:
                bot.send_message(c.message.chat.id, f"تم الدفع، لكن حدث خطأ أثناء إرسال الملف. الرجاء التواصل مع الأدمن.\nخطأ: {e}")
        else:
            bot.send_message(c.message.chat.id, "✅ تم الدفع! سيتم التواصل معك لتسليم المنتج.")
    else:
        bot.send_message(c.message.chat.id, "✅ تم الدفع! سيتم التواصل معك لتسليم المنتج.")
    bot.send_message(ADMIN_ID, f"تم بيع #{oid} — {p['name']} x{qty} لِـ {users[uid].get('first_name','-')} (id:{uid}) — {price} نقطة")
    bot.answer_callback_query(c.id, "تم الشراء وتسليم المنتج إن أمكن.")

@bot.message_handler(func=lambda m: m.text == "🎁 رصيدي")
def show_balance(m):
    if not ensure_user(m.from_user):
        bot.send_message(m.chat.id, "أنت محظور من البوت.")
        return
    uid = str(m.from_user.id)
    pts = users.get(uid,{}).get("points",0)
    lvl = users.get(uid,{}).get("level","Bronze")
    bot.send_message(m.chat.id, f"رصيدك: {pts} نقطة\nالمستوى: {lvl}")

@bot.message_handler(func=lambda m: m.text == "💸 كسب نقاط")
def earn_options(m):
    if not ensure_user(m.from_user): bot.send_message(m.chat.id,"محظور"); return
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("دعوة صديق 👥", callback_data="earn_ref"))
    kb.add(types.InlineKeyboardButton("المهام اليومية 🔥", callback_data="earn_tasks"))
    kb.add(types.InlineKeyboardButton("شراء نقاط (بلنجوم)", callback_data="earn_buy"))
    kb.add(types.InlineKeyboardButton("المسابقات والأحداث", callback_data="earn_contest"))
    bot.send_message(m.chat.id, "اختر طريقة لكسب النقاط:", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("earn_"))
def handle_earn(c):
    key = c.data.split("_",1)[1]
    if key == "ref":
        uid = str(c.from_user.id)
        ref_link = f"كود الدعوة الخاص بك: {uid}\nأرسله لصديقك ليستخدمه داخل البوت."
        bot.send_message(c.message.chat.id, ref_link)
    elif key == "tasks":
        txt = "المهام المتاحة:\n"
        for t in tasks.values():
            if t.get("active"):
                txt += f"- {t['id']}: {t['title']} — {t['points']} نقطة\n"
        bot.send_message(c.message.chat.id, txt + "\nأرسل id المهمة لأكملها (مثال: T1)")
    elif key == "buy":
        bot.send_message(c.message.chat.id, "لشراء نقاط تواصل مع المطور:@aboudy231 ")
    elif key == "contest":
        bot.send_message(c.message.chat.id, "المسابقات والأحداث سيتم الإعلان عنها من الأدمن في المجموعات.\nتابع القناة أو المجموعات.")
    elif key == "market":
        bot.send_message(c.message.chat.id, "سوق المستخدمين: يمكنك إضافة عرض وسيتم نشره للموافقة أو الشراء.")

    bot.answer_callback_query(c.id)

@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.strip().upper().startswith("T"))
def do_task(m):
    tid = m.text.strip().upper()
    if tid not in tasks:
        bot.reply_to(m, "مهمة غير موجودة.")
        return
    t = tasks[tid]
    uid = str(m.from_user.id)
    ensure_user(m.from_user)
    done_key = f"task_done_{tid}"
    if users[uid].get(done_key):
        bot.reply_to(m, "لقد قمت بهذه المهمة سابقًا.")
        return
    change_points(uid, t["points"])
    users[uid][done_key] = now()
    save_json(USERS_FILE, users)
    bot.reply_to(m, f"تم إنهاء المهمة! حصلت على {t['points']} نقطة.")

@bot.message_handler(func=lambda m: m.text == "📦 طلباتي")
def my_orders(m):
    uid = str(m.from_user.id)
    u_orders = [o for o in orders.values() if o['user_id'] == uid]
    if not u_orders:
        bot.reply_to(m, "ليس لديك طلبات.")
        return
    for o in sorted(u_orders, key=lambda x:x['created_at'], reverse=True):
        p = products.get(o['product_id'],{})
        bot.send_message(m.chat.id, f"<b>طلب #{o['order_id']}</b>\nالمنتج: {p.get('name','-')}\nالكمية: {o['quantity']}\nالحالة: {o['status']}\nالوقت: {o['created_at']}", parse_mode="HTML")

@bot.message_handler(commands=["refer"])
def cmd_refer(m):
    parts = m.text.split()
    if len(parts) < 2:
        bot.reply_to(m, "استخدام: /refer <id_الصديق>")
        return
    uid = str(m.from_user.id)
    target = parts[1].strip()
    if add_referral(uid, target):
        bot.reply_to(m, "تم ربط الدعوة! تم منحك ومالك الدعوة نقاطًا كمكافأة.")
    else:
        bot.reply_to(m, "تعذر إضافة الدعوة (ربما تم إضافتها سابقًا).")

@bot.message_handler(func=lambda m: m.text == "🛠 الدعم")
def support_msg(m):
    ensure_user(m.from_user)
    msg = bot.reply_to(m, "أرسل رسالتك للأدمن وسيتم تحويلها:")
    bot.register_next_step_handler(msg, forward_to_admin)

def forward_to_admin(m):
    try:
        bot.send_message(ADMIN_ID, f"رسالة دعم من {m.from_user.first_name} (id:{m.from_user.id}):\n\n{m.text}")
        bot.reply_to(m, "تم إرسال الرسالة للأدمن. سيتواصل معك قريبًا.")
    except Exception:
        bot.reply_to(m, "فشل عند إرسال الرسالة. حاول لاحقًا.")

@bot.message_handler(func=lambda m: m.text == "📣 العروض")
def show_market_menu(m):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("سوق المستخدمين", callback_data="market_list"))
    kb.add(types.InlineKeyboardButton("عرض إعلاناتي", callback_data="market_my"))
    kb.add(types.InlineKeyboardButton("أضف عرضًا", callback_data="market_add"))
    bot.send_message(m.chat.id, "سوق العروض:", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: c.data and c.data.startswith("market_"))
def market_callbacks(c):
    key = c.data.split("_",1)[1]
    uid = str(c.from_user.id)
    if key == "list":
        if not market:
            bot.answer_callback_query(c.id, "لا يوجد عروض حاليا.")
            return
        for lid, L in market.items():
            bot.send_message(c.message.chat.id, f"عرض #{lid}\n{L['title']}\n{L.get('desc','')}\nسعر: {L['price']} نقطة\nالبائع: {L['seller_id']}")
    elif key == "my":
        ulist = [ (lid,L) for lid,L in market.items() if L['seller_id'] == uid ]
        if not ulist:
            bot.send_message(c.message.chat.id, "لا عروض لديك حالياً.")
            return
        for lid,L in ulist:
            bot.send_message(c.message.chat.id, f"#{lid}: {L['title']} — {L['price']} نقطة")
    elif key == "add":
        msg = bot.reply_to(c.message, "أرسل عنوان العرض:")
        bot.register_next_step_handler(msg, market_add_title)
    bot.answer_callback_query(c.id)

def market_add_title(m):
    title = m.text.strip()
    msg = bot.reply_to(m, "أرسل وصف العرض:")
    bot.register_next_step_handler(msg, lambda mm, title=title: market_add_desc(mm, title))

def market_add_desc(m, title):
    desc = m.text.strip()
    msg = bot.reply_to(m, "أرسل السعر بالنقاط:")
    bot.register_next_step_handler(msg, lambda mm, title=title, desc=desc: market_add_price(mm, title, desc))

def market_add_price(m, title, desc):
    try:
        price = int(m.text.strip())
    except:
        bot.reply_to(m, "السعر غير صالح. ألغِ العملية وأعدها.")
        return
    lid = "L" + uuid.uuid4().hex[:6]
    market[lid] = {"seller_id": str(m.from_user.id), "title": title, "desc": desc, "price": price, "created_at": now()}
    save_json(MARKET_FILE, market)
    bot.reply_to(m, f"تم إضافة العرض #{lid}. سينظر الأدمن في الطلبات أو يشتريه المستخدمون مباشرة.")

# ========================= لوحة الأدمن — ميزات متقدمة (12 خاصية) =========================

ADMIN_KB = types.ReplyKeyboardMarkup(resize_keyboard=True)
ADMIN_KB.row("➕ إضافة منتج","✏️ تعديل منتج","🗑 حذف منتج")
ADMIN_KB.row("📋 عرض المنتجات","📨 عرض الطلبات","👥 قائمة المستخدمين")
ADMIN_KB.row("🎁 إنشاء هدية","📦 روابط الهدايا","🔒 حظر مستخدم")
ADMIN_KB.row("🔓 رفع من الحظر","📣 بث","💾 نسخة احتياطية")
ADMIN_KB.row("⚡ إحصاءات","🏷️ إنشاء خصم","🤝 شراكات / أفلييت")
ADMIN_KB.row("🔙 رجوع")

@bot.message_handler(func=lambda m: m.text == "⚙️ لوحة الأدمن")
def admin_panel(m):
    if not is_admin(m.from_user.id):
        bot.reply_to(m, "للمدير فقط.")
        return
    bot.send_message(m.chat.id, "لوحة الأدمن:", reply_markup=ADMIN_KB)

# إضافة منتج (flow كامل)
@bot.message_handler(func=lambda m: m.text == "➕ إضافة منتج")
def admin_add_product(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "أرسل اسم المنتج:")
    bot.register_next_step_handler(msg, admin_add_price)

def admin_add_price(m):
    name = m.text.strip()
    msg = bot.reply_to(m, "أرسل السعر (نقاط):")
    bot.register_next_step_handler(msg, lambda mm, name=name: admin_add_desc(mm, name))

def admin_add_desc(m, name):
    try:
        price = float(m.text.strip())
    except:
        msg = bot.reply_to(m, "السعر غير صالح. أرسل رقم:")
        bot.register_next_step_handler(msg, lambda mm, name=name: admin_add_desc(mm, name))
        return
    msg = bot.reply_to(m, "أرسل وصف المنتج أو -:")
    bot.register_next_step_handler(msg, lambda mm, name=name, price=price: admin_add_image(mm, name, price))

def admin_add_image(m, name, price):
    desc = m.text.strip()
    msg = bot.reply_to(m, "أرسل رابط صورة أو -:")
    bot.register_next_step_handler(msg, lambda mm, name=name, price=price, desc=desc: admin_add_category(mm, name, price, desc))

def admin_add_category(m, name, price, desc):
    image = m.text.strip()
    if image == "-": image = ""
    msg = bot.reply_to(m, "أرسل القسم (category) أو -:")
    bot.register_next_step_handler(msg, lambda mm, name=name, price=price, desc=desc, image=image: admin_add_delivery_choice(mm, name, price, desc, image))

def admin_add_delivery_choice(m, name, price, desc, image):
    cat = m.text.strip()
    if cat == "-": cat = "عام"
    msg = bot.reply_to(m, "نوع التسليم: اكتب 'link' أو 'file' أو '-' لعدم الإرسال الأوتوماتيكي:")
    bot.register_next_step_handler(msg, lambda mm, name=name, price=price, desc=desc, image=image, cat=cat: admin_add_delivery(mm, name, price, desc, image, cat))

def admin_add_delivery(m, name, price, desc, image, cat):
    choice = (m.text or "").strip().lower()
    delivery = None
    if choice == "link":
        msg = bot.reply_to(m, "أرسل رابط التحميل:")
        bot.register_next_step_handler(msg, lambda mm, name=name, price=price, desc=desc, image=image, cat=cat: admin_add_delivery_link(mm, name, price, desc, image, cat))
        return
    elif choice == "file":
        msg = bot.reply_to(m, "أرسل الملف الآن كوثيقة أو أرسل رابط:")
        bot.register_next_step_handler(msg, lambda mm, name=name, price=price, desc=desc, image=image, cat=cat: admin_add_delivery_file(mm, name, price, desc, image, cat))
        return
    pid = create_product(name, price, desc, image, category=cat, delivery=None)
    bot.send_message(m.chat.id, f"✅ تم إنشاء المنتج: {name}\nID: {pid}")

def admin_add_delivery_link(m, name, price, desc, image, cat):
    link = (m.text or "").strip()
    if not link:
        bot.reply_to(m, "رابط غير صالح.")
        return
    delivery = {"type":"link","value":link}
    pid = create_product(name, price, desc, image, category=cat, delivery=delivery)
    bot.send_message(m.chat.id, f"✅ تم إنشاء المنتج مع رابط. ID: {pid}")

def admin_add_delivery_file(m, name, price, desc, image, cat):
    delivery = {"type":"file","value":None}
    if hasattr(m, "document") and m.document:
        delivery["value"] = m.document.file_id
    else:
        txt = (m.text or "").strip()
        if txt:
            delivery["value"] = txt
        else:
            bot.reply_to(m, "لم يتم استلام ملف أو رابط صالح.")
            return
    pid = create_product(name, price, desc, image, category=cat, delivery=delivery)
    bot.send_message(m.chat.id, f"✅ تم إنشاء المنتج مع ملف. ID: {pid}")

def admin_edit_prompt(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "أرسل ID المنتج للتعديل:")
    bot.register_next_step_handler(msg, admin_edit_get)

def admin_edit_get(m):
    pid = (m.text or "").strip()
    if pid not in products:
        bot.reply_to(m, "المنتج غير موجود.")
        return
    p = products[pid]
    msg = bot.reply_to(m, f"المنتج موجود: {p['name']}\nأرسل الحقل=القيمة لتعديله (مثال: price=50) أو 'done' للخروج:")
    bot.register_next_step_handler(msg, lambda mm, pid=pid: admin_edit_apply(mm, pid))

def admin_edit_apply(m, pid):
    txt = (m.text or "").strip()
    if txt.lower() == "done":
        bot.reply_to(m, "انتهى التعديل.")
        return
    if "=" not in txt:
        bot.reply_to(m, "صيغة خاطئة. استخدم field=value")
        return
    k,v = txt.split("=",1); k=k.strip(); v=v.strip()
    if k in ("price","stock"):
        try:
            v = float(v) if k=="price" else int(v)
        except:
            bot.reply_to(m, "قيمة رقمية مطلوبة.")
            return
    update_product(pid, {k:v})
    bot.reply_to(m, f"تم تعديل {k} -> {v} على {pid}")

def admin_delete_prompt(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "أرسل ID المنتج للحذف:")
    bot.register_next_step_handler(msg, admin_delete_confirm)

def admin_delete_confirm(m):
    pid = (m.text or "").strip()
    if delete_product(pid):
        bot.reply_to(m, f"✅ تم حذف المنتج {pid}")
    else:
        bot.reply_to(m, "المنتج غير موجود.")

@bot.message_handler(func=lambda m: m.text == "📋 عرض المنتجات")
def admin_list_products(m):
    if not is_admin(m.from_user.id): return
    if not products:
        bot.reply_to(m, "لا توجد منتجات")
        return
    for pid, p in products.items():
        txt = f"ID: <code>{pid}</code>\n<b>{p['name']}</b>\n{p.get('desc','')}\n💲 {int(p['price'])} نقطة\nقِسم: {p.get('category')}\n"
        if p.get("delivery"):
            txt += f"تسليم: {p['delivery'].get('type')}\n"
        bot.send_message(m.chat.id, txt, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == "📨 عرض الطلبات")
def admin_list_orders(m):
    if not is_admin(m.from_user.id): return
    if not orders:
        bot.reply_to(m, "لا توجد طلبات")
        return
    for oid,o in orders.items():
        p = products.get(o['product_id'],{})
        txt = f"🆔 <b>{oid}</b>\nالزبون: {users.get(o['user_id'],{}).get('first_name','-')} (id:{o['user_id']})\nالمنتج: {p.get('name','-')}\nالكمية: {o['quantity']}\nالحالة: {o['status']}\nالوقت: {o['created_at']}"
        kb = types.InlineKeyboardMarkup()
        if o['status'] == "pending":
            kb.add(types.InlineKeyboardButton("وضع كمشحن", callback_data=f"ship_{oid}"), types.InlineKeyboardButton("إلغاء الطلب", callback_data=f"cancel_{oid}"))
        bot.send_message(m.chat.id, txt, parse_mode="HTML", reply_markup=kb)

@bot.message_handler(func=lambda m: m.text == "👥 قائمة المستخدمين")
def admin_list_users(m):
    if not is_admin(m.from_user.id): return
    if not users:
        bot.reply_to(m, "لا يوجد مستخدمين")
        return
    for uid,u in users.items():
        bot.send_message(m.chat.id, f"ID: <code>{uid}</code>\n{u.get('first_name','-')} (@{u.get('username','-')})\nرصيد: {u.get('points',0)}\nانضم: {u.get('joined','-')}", parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == "🎁 إنشاء هدية")
def admin_gift_start(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "كم نقطة لكل مستخدم؟")
    bot.register_next_step_handler(msg, admin_gift_uses)

def admin_gift_uses(m):
    pts = (m.text or "").strip()
    if not pts.isdigit():
        bot.reply_to(m, "أدخل رقمًا صحيحًا.")
        return
    msg = bot.reply_to(m, "كم عدد الاستخدامات المسموح بها؟")
    bot.register_next_step_handler(msg, lambda mm, pts=pts: admin_gift_finish(mm, pts))

def admin_gift_finish(m, pts):
    uses = (m.text or "").strip()
    if not uses.isdigit():
        bot.reply_to(m, "أدخل رقمًا صحيحًا.")
        return
    code = create_gift(int(pts), int(uses), m.from_user.id)
    bot.send_message(m.chat.id, f"✅ تم إنشاء كود: <code>{code}</code>\nنقاط لكل مستخدم: {pts} — استخدامات: {uses}", parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == "📦 روابط الهدايا")
def admin_list_gifts(m):
    if not is_admin(m.from_user.id): return
    if not gifts:
        bot.reply_to(m, "لا توجد هدايا.")
        return
    for code,g in gifts.items():
        bot.send_message(m.chat.id, f"{code} — نقاط: {g['points']} — متبقي: {g['uses_left']}/{g['uses_total']} — منشئ: {g.get('created_by')}")

@bot.message_handler(func=lambda m: m.text == "🔒 حظر مستخدم")
def admin_ban(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "أرسل ID المستخدم لحظره:")
    bot.register_next_step_handler(msg, admin_ban_apply)

def admin_ban_apply(m):
    uid = (m.text or "").strip()
    blacklist[uid] = {"reason":"محظور من الأدمن", "at": now()}
    save_json(BLACKLIST_FILE, blacklist)
    bot.reply_to(m, f"✅ تم حظر {uid}")

@bot.message_handler(func=lambda m: m.text == "🔓 رفع من الحظر")
def admin_unban(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "أرسل ID المستخدم لرفع الحظر:")
    bot.register_next_step_handler(msg, admin_unban_apply)

def admin_unban_apply(m):
    uid = (m.text or "").strip()
    if uid in blacklist:
        del blacklist[uid]
        save_json(BLACKLIST_FILE, blacklist)
        bot.reply_to(m, f"✅ تم رفع الحظر عن {uid}")
    else:
        bot.reply_to(m, "المستخدم غير محظور.")

@bot.message_handler(func=lambda m: m.text == "📣 بث")
def admin_broadcast(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "أرسل نص البث:")
    bot.register_next_step_handler(msg, admin_broadcast_send)

def admin_broadcast_send(m):
    text = m.text or ""
    cnt = 0
    for uid in list(users.keys()):
        try:
            bot.send_message(int(uid), text)
            cnt += 1
        except:
            pass
    bot.reply_to(m, f"✅ تم الإرسال إلى {cnt} مستخدمًا.")

@bot.message_handler(func=lambda m: m.text == "💾 نسخة احتياطية")
def admin_backup(m):
    if not is_admin(m.from_user.id): return
    t = time.strftime("%Y%m%d_%H%M%S")
    for src in [USERS_FILE, PRODUCTS_FILE, ORDERS_FILE, GIFTS_FILE, TASKS_FILE, REFERRALS_FILE, MARKET_FILE]:
        if os.path.exists(src):
            dest = os.path.join(BACKUP_DIR, os.path.basename(src) + "_" + t + ".bak")
            with open(src, "rb") as fsrc, open(dest, "wb") as fdst:
                fdst.write(fsrc.read())
    bot.reply_to(m, "✅ تم حفظ نسخة احتياطية من البيانات.")

@bot.message_handler(func=lambda m: m.text == "⚡ إحصاءات")
def admin_stats(m):
    if not is_admin(m.from_user.id): return
    total_users = len(users)
    total_products = len(products)
    total_orders = len(orders)
    total_points_in_system = sum(u.get("points",0) for u in users.values())
    bot.reply_to(m, f"المستخدمون: {total_users}\nالمنتجات: {total_products}\nالطلبات: {total_orders}\nمجموع النقاط بالمحفظة: {total_points_in_system}")

@bot.message_handler(func=lambda m: m.text == "🏷️ إنشاء خصم")
def admin_discount_start(m):
    if not is_admin(m.from_user.id): return
    msg = bot.reply_to(m, "أدخل نسبة الخصم كمثال 10 (تمثل 10%):")
    bot.register_next_step_handler(msg, admin_discount_pct)

def admin_discount_pct(m):
    try:
        pct = float(m.text.strip())
    except:
        bot.reply_to(m, "قيمة غير صحيحة."); return
    msg = bot.reply_to(m, "ادخل تاريخ انتهاء الصلاحية بصيغة YYYY-MM-DD أو - لعدم وجود انتهاء:")
    bot.register_next_step_handler(msg, lambda mm, pct=pct: admin_discount_final(mm, pct))

def admin_discount_final(m, pct):
    exp = (m.text or "").strip()
    code = "DISC_" + uuid.uuid4().hex[:6].upper()
    discounts[code] = {"pct": pct, "expires": exp if exp != "-" else None}
    save_json(DISCOUNTS_FILE, discounts)
    bot.reply_to(m, f"✅ تم إنشاء كوبون: <code>{code}</code> — {pct}% — ينتهي: {exp}", parse_mode="HTML")

@bot.message_handler(func=lambda m: m.text == "🤝 شراكات / أفلييت")
def admin_affiliate_menu(m):
    if not is_admin(m.from_user.id): return
    bot.send_message(m.chat.id, "أرسل 'add <id> <rate>' لإضافة شريك (مثال: add 12345678 5) لإعطاء نسبة 5% من الأرباح.")

@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.startswith("add ") and is_admin(m.from_user.id))
def admin_affiliate_add(m):
    parts = m.text.split()
    if len(parts) < 3:
        bot.reply_to(m, "صيغة خاطئة.")
        return
    uid = parts[1].strip(); rate = float(parts[2])
    affiliates[uid] = {"rate": rate, "earned": 0}
    save_json(AFFILIATES_FILE, affiliates)
    bot.reply_to(m, f"تم إضافة شريك {uid} بمعدل {rate}%")

@bot.callback_query_handler(func=lambda c: c.data and (c.data.startswith("ship_") or c.data.startswith("cancel_")))
def admin_order_actions(c):
    if not is_admin(c.from_user.id):
        bot.answer_callback_query(c.id, "للمدير فقط.", show_alert=True)
        return
    if c.data.startswith("ship_"):
        oid = c.data.split("_",1)[1]
        if oid in orders:
            orders[oid]["status"] = "shipped"
            save_json(ORDERS_FILE, orders)
            try:
                bot.send_message(int(orders[oid]["user_id"]), f"تم تحديث حالة طلبك #{oid} إلى shipped.")
            except:
                pass
            bot.answer_callback_query(c.id, "تم وضع كمشحن.")
    elif c.data.startswith("cancel_"):
        oid = c.data.split("_",1)[1]
        if oid in orders:
            orders[oid]["status"] = "cancelled"
            save_json(ORDERS_FILE, orders)
            try:
                bot.send_message(int(orders[oid]["user_id"]), f"تم إلغاء طلبك #{oid}.")
            except:
                pass
            bot.answer_callback_query(c.id, "تم إلغاء الطلب.")

@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.strip().lower().startswith("gift_"))
def redeem_code_msg(m):
    code = m.text.strip()
    success, msg = redeem_gift(code, m.from_user.id)
    bot.reply_to(m, msg if success else f"❌ {msg}")

@bot.message_handler(func=lambda m: True)
def fallback(m):
    ensure_user(m.from_user)
    txt = "القائمة:\n🛒 المتجر | 📦 طلباتي | 🎁 رصيدي | 💸 كسب نقاط | 📣 العروض | 🤝 أعد أصدقائك\nاستخدم الأزرار أو اكتب /start"
    bot.send_message(m.chat.id, txt)

def backup_periodic(interval_hours=24):
    while True:
        time.sleep(interval_hours * 3600)
        t = time.strftime("%Y%m%d_%H%M%S")
        for src in [USERS_FILE, PRODUCTS_FILE, ORDERS_FILE, GIFTS_FILE, TASKS_FILE, REFERRALS_FILE, MARKET_FILE]:
            if os.path.exists(src):
                dest = os.path.join(BACKUP_DIR, os.path.basename(src) + "_" + t + ".bak")
                try:
                    with open(src, "rb") as fsrc, open(dest, "wb") as fdst:
                        fdst.write(fsrc.read())
                except:
                    pass

if __name__ == "__main__":
    try:
        t = threading.Thread(target=backup_periodic, args=(24,), daemon=True)
        t.start()
    except:
        pass
    print("Galaxy Store Bot - جاهز للعمل (العربية)")
    bot.infinity_polling()
