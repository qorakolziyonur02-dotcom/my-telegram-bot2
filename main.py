import telebot
from telebot import types
import gspread
from google.oauth2.service_account import Credentials
import threading
import time
import requests
import os
from dotenv import load_dotenv

# .env fayldagi yashirin ma'lumotlarni o'qish (TOKEN uchun)
load_dotenv()

# --- SOZLAMALAR ---
BOT_TOKEN = os.getenv('BOT_TOKEN')
SPREADSHEET_ID = '1_ffj0i_0TF1z4JKMuPyoFy32PybcLBeq2RXPy3f6Eos'
ADMIN_ID = 1510379172  # Adminning Telegram chat_id raqami

# --- BOG'LANISH VA HAVOLALAR ---
URL_TELEGRAM = "https://t.me/yangihayotqorakoluquvmarkazi1"
URL_INSTAGRAM = "https://www.instagram.com/qorakol__ziyo__nur/"
URL_YOUTUBE = "https://www.youtube.com/@qorakolziyonur"
URL_WEBSITE = "https://qorakolziyinur.taplink.ws/"
URL_NATIJALAR = "https://t.me/natijakarakul"
URL_MANZIL = "https://www.google.com/maps/place/Lev+Tolstoy+ko%CA%BBchasi+50-+uy/@40.1023008,65.3860884,666m/data=!3m1!1e3!4m6!3m5!1s0x3f51c14ae72d4899:0x185ea2e114e00a9!8m2!3d40.1023009!4d65.3909593!16s%2Fg%2F11v5v0g9t7?entry=ttu&g_ep=EgoyMDI2MDUxNy4wIKXMDSoASAFQAw%3D%3D"

sheet = None

# --- GUGL JADVALGA ULANISH ---
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
try:
    # Ma'lumotlarni to'g'ridan-to'g'ri credentials.json faylidan o'qiymiz
    creds = Credentials.from_service_account_file('credentials.json', scopes=SCOPES)
    client = gspread.authorize(creds)
    sheet = client.open_by_key(SPREADSHEET_ID)
    
    # Foydalanuvchilar varag'ini tekshirish va yaratish
    try:
        users_sheet = sheet.worksheet("Foydalanuvchilar")
    except gspread.exceptions.WorksheetNotFound:
        users_sheet = sheet.add_worksheet(title="Foydalanuvchilar", rows="1000", cols="3")
        users_sheet.append_row(["Telegram ID", "O'quvchi ID", "Sana"])
        
    # Chek varag'ini tekshirish va yaratish
    try:
        chek_sheet = sheet.worksheet("Chek")
    except gspread.exceptions.WorksheetNotFound:
        chek_sheet = sheet.add_worksheet(title="Chek", rows="1000", cols="4")
        chek_sheet.append_row(["O'quvchi ID", "O'quvchi FIO", "Havola", "Vaqt"])

    print("✅ Gugl jadval bilan aloqa muvaffaqiyatli o'rnatildi.")
except Exception as e:
    print(f"❌ Ulanishda xatolik yuz berdi: {e}")

bot = telebot.TeleBot(BOT_TOKEN)

# ... (KODINGNING QOLGAN PASTKI QISMI O'ZGARISHSIZ QOLADI) ...

# --- KESH VA OBUNALAR ---
user_sessions = {}          
active_subscriptions = {}   
last_attendance_cache = {}  
user_history_cache = {}  
is_first_run = True

# --- INTERFEYS TUGMALARI ---
def get_main_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_social = types.KeyboardButton("🌐 Biz ijtimoiy tarmoqlarda")
    btn_natija = types.KeyboardButton("🏆 Natijalarimiz")
    btn_manzil = types.KeyboardButton("📍 Manzilimiz")
    btn_aloqa = types.KeyboardButton("📞 Aloqa")
    btn_id = types.KeyboardButton("🆔 O'quvchi ID raqami")
    
    markup.add(btn_social)
    markup.add(btn_natija, btn_manzil)
    markup.add(btn_aloqa)
    markup.add(btn_id)
    return markup

def get_social_keyboard():
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_web = types.InlineKeyboardButton("🌐 Web sayt", url=URL_WEBSITE)
    btn_ig = types.InlineKeyboardButton("📸 Instagram", url=URL_INSTAGRAM)
    btn_tg = types.InlineKeyboardButton("✈️ Telegram", url=URL_TELEGRAM)
    btn_yt = types.InlineKeyboardButton("▶️ YouTube", url=URL_YOUTUBE)
    markup.add(btn_web, btn_ig, btn_tg, btn_yt)
    return markup

def get_student_keyboard():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    btn_davomat = types.KeyboardButton("📅 Davomat")
    btn_balans = types.KeyboardButton("💰 Balans")
    btn_tolov_tarixi = types.KeyboardButton("💳 To'lovlar tarixi")
    btn_qr = types.KeyboardButton("📲 QR kod orqali kursga to'lov qilish")
    btn_chek = types.KeyboardButton("🔴 To'lov chekini yuborish")
    btn_ortga = types.KeyboardButton("⬅️ Bosh menyoga qaytish")
    
    markup.add(btn_davomat, btn_balans)
    markup.add(btn_tolov_tarixi)
    markup.add(btn_qr)
    markup.add(btn_chek)
    markup.add(btn_ortga)
    return markup

def get_pagination_keyboard(current_page, total_pages, section_type):
    markup = types.InlineKeyboardMarkup()
    buttons = []
    if current_page > 0:
        buttons.append(types.InlineKeyboardButton("⬅️ Ortga", callback_data=f"page_{section_type}_{current_page-1}"))
    if current_page < total_pages - 1:
        buttons.append(types.InlineKeyboardButton("➡️ Oldinga", callback_data=f"page_{section_type}_{current_page+1}"))
    if buttons:
        markup.row(*buttons)
    return markup

# --- KANAL VA GURUHLARGA QO'SHILGANDA AVTOMATIK SAQLASH ---
@bot.my_chat_member_handler()
def handle_my_chat_member(message: types.ChatMemberUpdated):
    new_status = message.new_chat_member.status
    if new_status in ['member', 'administrator']:
        chat_id = message.chat.id
        try:
            if sheet is not None:
                ws_users = sheet.worksheet("Foydalanuvchilar")
                id_list = ws_users.col_values(1)
                if str(chat_id) not in id_list:
                    sana = time.strftime("%Y-%m-%d %H:%M:%S")
                    ws_users.append_row([str(chat_id), "KANAL/GURUH", sana])
        except Exception as e:
            print(f"Kanal/Guruh qo'shishda xatolik: {e}")

# --- BOT BUYRUQLARI (/start) ---
@bot.message_handler(commands=['start'])
def start_command(message):
    chat_id = message.chat.id
    try:
        if sheet is not None:
            ws_users = sheet.worksheet("Foydalanuvchilar")
            id_list = ws_users.col_values(1)
            if str(chat_id) not in id_list:
                sana = time.strftime("%Y-%m-%d %H:%M:%S")
                ws_users.append_row([str(chat_id), "", sana])
    except Exception as e:
        print(f"Foydalanuvchini yozishda xatolik: {e}")

    welcome_text = "👋 **Assalomu alaykum!** O'quv markazimiz botiga xush kelibsiz.\n\nQuyidagi menyudan o'zingizga kerakli bo'limni tanlang:"
    bot.send_message(chat_id, welcome_text, reply_markup=get_main_keyboard(), parse_mode="Markdown")

# --- TO'LOV CHEKINI QABUL QILISH (Telegraph orqali) ---
def process_receipt_photo(message):
    chat_id = message.chat.id
    
    # Agar foydalanuvchi rasm o'rniga menyudagi boshqa tugmani bossa
    if message.text in ["📅 Davomat", "💰 Balans", "💳 To'lovlar tarixi", "⬅️ Bosh menyoga qaytish", "🌐 Biz ijtimoiy tarmoqlarda", "🏆 Natijalarimiz", "📍 Manzilimiz", "📞 Aloqa", "⬅️ Orqaga", "📲 QR kod orqali kursga to'lov qilish", "🔴 To'lov chekini yuborish"]:
        handle_menu(message)
        return

    if message.content_type != 'photo':
        msg = bot.send_message(chat_id, "⚠️ Iltimos, faqat rasm (photo) formatidagi chekni yuboring!")
        bot.register_next_step_handler(msg, process_receipt_photo)
        return

    student_id = user_sessions.get(chat_id)
    if not student_id:
        bot.send_message(chat_id, "⚠️ Seans muddati tugagan. Iltimos, /start bosing va O'quvchi ID raqamini qayta kiriting.")
        return

    bot.send_message(chat_id, "⏳ Chek yuklanmoqda, iltimos kuting...")

    try:
        # 1. O'quvchining ism familiyasini qidirish
        ws_students = sheet.worksheet("Students")
        students_data = ws_students.get_all_values()
        headers = students_data[0]
        id_idx = headers.index("studentId")
        name_idx = headers.index("Namestudent")
        
        student_name = "Noma'lum"
        for row in students_data[1:]:
            if row[id_idx].strip() == str(student_id):
                student_name = row[name_idx].strip()
                break

        # 2. Rasmni Telegram serverlaridan vaqtinchalik yuklab olish
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)

        # 3. Rasmni Telegraph'ga yuklash (Google Drive xatoligini chetlab o'tish uchun)
        file_link = "Noma'lum havola"
        try:
            response = requests.post(
                'https://telegra.ph/upload',
                files={'file': ('photo.jpg', downloaded_file, 'image/jpeg')}
            )
            if response.status_code == 200 and isinstance(response.json(), list):
                file_link = "https://telegra.ph" + response.json()[0]['src']
        except Exception as e:
            print(f"Telegraph yuklash xatosi: {e}")
            file_link = "Yuklashda xatolik"

        # 4. Chek jadvaliga yozish
        ws_chek = sheet.worksheet("Chek")
        sana = time.strftime("%Y-%m-%d %H:%M:%S")
        ws_chek.append_row([student_id, student_name, file_link, sana])

        # 5. Adminga Telegram orqali xabar berish
        try:
            admin_caption = f"🔴 **YANGI TO'LOV CHEKI KELDI!**\n\n👤 **O'quvchi:** {student_name}\n🆔 **ID:** {student_id}\n📅 **Vaqt:** {sana}\n🔗 **Havola:** [Chekni ko'rish]({file_link})"
            bot.send_photo(ADMIN_ID, message.photo[-1].file_id, caption=admin_caption, parse_mode="Markdown")
        except Exception as e:
            print(f"Adminga jo'natishda xatolik: {e}")

        bot.send_message(chat_id, "✅ **To'lov chekingiz muvaffaqiyatli qabul qilindi!**\n\nMa'lumotlar bazaga saqlandi va tez orada tasdiqlanadi.", parse_mode="Markdown")

    except Exception as e:
        bot.send_message(chat_id, f"❌ Chekni yuklashda xatolik yuz berdi. Iltimos keyinroq qayta urinib ko'ring.\n(Xato: {e})")
        print(f"Asosiy yuklash xatosi: {e}")

# --- MENYU TUGMALARINI BOSHQARISH ---
@bot.message_handler(func=lambda message: message.text and not message.text.startswith('/'))
def handle_menu(message):
    chat_id = message.chat.id
    text = message.text

    if chat_id not in user_sessions:
        user_sessions[chat_id] = None

    if text == "🌐 Biz ijtimoiy tarmoqlarda":
        bot.send_message(chat_id, "Bizning rasmiy sahifalarimizga a'zo bo'ling:", reply_markup=get_social_keyboard())

    elif text == "🏆 Natijalarimiz":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🏆 Natijalarni ko'rish", url=URL_NATIJALAR))
        bot.send_message(chat_id, "O'quvchilarimizning erishgan yutuqlari bilan tanishing:", reply_markup=markup)

    elif text == "📍 Manzilimiz":
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📍 Xaritadan ko'rish (Google/Yandex)", url=URL_MANZIL))
        bot.send_message(chat_id, "Bizning manzilimiz bilan tanishing:", reply_markup=markup)

    elif text == "📞 Aloqa":
        markup = types.ReplyKeyboardMarkup(row_width=1, resize_keyboard=True)
        btn_call1 = types.KeyboardButton("📞 Bog'lanish: +998919209888")
        btn_call2 = types.KeyboardButton("📞 Bog'lanish: +998919887222")
        btn_back = types.KeyboardButton("⬅️ Orqaga")
        markup.add(btn_call1, btn_call2, btn_back)
        bot.send_message(
            chat_id,
            "Qo'ng'iroq qilish uchun quyidagi raqamlardan birini tanlang yoki raqam ustiga bosing:",
            reply_markup=markup
        )

    elif text == "⬅️ Orqaga" or text == "⬅️ Bosh menyoga qaytish":
        bot.send_message(
            chat_id, 
            "Asosiy menyuga qaytdingiz. Quyidagi bo'limlardan birini tanlang:", 
            reply_markup=get_main_keyboard()
        )
        
    elif text == "🆔 O'quvchi ID raqami":
        if user_sessions[chat_id]:
            bot.send_message(
                chat_id, 
                f"✅ Siz allaqachon **{user_sessions[chat_id]}** ID raqami bilan tizimga kiritilgansiz.\n\nIchki menyu:",
                reply_markup=get_student_keyboard(),
                parse_mode="Markdown"
            )
        else:
            msg = bot.send_message(chat_id, "Iltimos, tizimda ro'yxatdan o'tkazish uchun **O'quvchi ID raqamini** kiriting:", parse_mode="Markdown")
            bot.register_next_step_handler(msg, process_student_id)

    elif text == "📅 Davomat":
        student_id = user_sessions[chat_id]
        if not student_id:
            bot.send_message(chat_id, "Avval 🆔 O'quvchi ID raqami bo'limi orqali tizimga kiring.")
            return
        active_subscriptions[chat_id] = student_id 
        bot.send_message(chat_id, "🔔 **Davomat bildirishnomalariga obuna bo'ldingiz.** Real vaqt rejimida darsga KELDI/KELMADI ma'lumoti yuboriladi.", parse_mode="Markdown")
        show_davomat_page(chat_id, student_id, page_index=0, refresh=True)

    elif text == "💰 Balans":
        student_id = user_sessions.get(chat_id)
        if not student_id:
            bot.send_message(chat_id, "Avval 🆔 O'quvchi ID raqami bo'limi orqali tizimga kiring.")
            return
        get_balans(chat_id, student_id)

    elif text == "💳 To'lovlar tarixi":
        student_id = user_sessions.get(chat_id)
        if not student_id:
            bot.send_message(chat_id, "Avval 🆔 O'quvchi ID raqami bo'limi orqali tizimga kiring.")
            return
        show_tolovlar_page(chat_id, student_id, page_index=0, refresh=True)

    elif text == "📲 QR kod orqali kursga to'lov qilish":
        caption_text = "⚠️ **To'lov chekingizni yuborishingizni so'raymiz!**\n\nTo'lov cheki yuborilmasa to'lovingiz qabul qilinmaydi!"
        
        try:
            # QR kod rasmini to'g'ridan-to'g'ri lokal fayldan o'qib yuborish
            with open('qr_kod.jpg', 'rb') as photo:
                bot.send_photo(chat_id, photo, caption=caption_text, parse_mode="Markdown")
        except FileNotFoundError:
            # Agar rasm topilmasa, zahira sifatida avvalgi havola yuboriladi
            bot.send_message(
                chat_id, 
                f"{caption_text}\n\n[QR Kodni ko'rish uchun bu yerni bosing](https://drive.google.com/file/d/1O9TaPDebbumfN5_pooxVnTJdmFoIxDkC/view?usp=drive_link)", 
                parse_mode="Markdown", 
                disable_web_page_preview=False
            )
            print("⚠️ Xatolik: 'qr_kod.jpg' fayli topilmadi. Kod turgan papkaga rasmni yuklang!")
        except Exception as e:
            bot.send_message(chat_id, f"❌ Rasm yuborishda xatolik yuz berdi: {e}")

    elif text == "🔴 To'lov chekini yuborish":
        msg = bot.send_message(chat_id, "📸 **Iltimos, amalga oshirilgan to'lov chekining rasmini (skrinshotini) yuboring.**", parse_mode="Markdown")
        bot.register_next_step_handler(msg, process_receipt_photo)


# --- O'QUVCHI ID TEKSHIRISH VA JADVALNI YANGILASH ---
def process_student_id(message):
    chat_id = message.chat.id
    student_id = message.text.strip()
    
    if student_id in ["📅 Davomat", "💰 Balans", "💳 To'lovlar tarixi", "⬅️ Bosh menyoga qaytish", "🌐 Biz ijtimoiy tarmoqlarda", "🏆 Natijalarimiz", "📍 Manzilimiz", "📞 Aloqa", "⬅️ Orqaga", "📲 QR kod orqali kursga to'lov qilish", "🔴 To'lov chekini yuborish"]:
        handle_menu(message)
        return
        
    global sheet
    if sheet is None:
        bot.send_message(chat_id, "❌ Tizimda xatolik. Jadval bilan aloqa yo'q.")
        return

    try:
        ws_students = sheet.worksheet("Students")
        students_data = ws_students.get_all_values()
        headers = students_data[0]
        id_idx = headers.index("studentId")
        name_idx = headers.index("Namestudent")
        
        student_name = None
        for row in students_data[1:]:
            if row[id_idx].strip() == student_id:
                student_name = row[name_idx].strip()
                break
                
        if student_name:
            user_sessions[chat_id] = student_id
            
            ws_users = sheet.worksheet("Foydalanuvchilar")
            users_data = ws_users.get_all_values()
            
            record_exists = False
            empty_row_index = -1
            
            for i, row in enumerate(users_data):
                if len(row) > 0 and row[0].strip() == str(chat_id):
                    student_id_in_sheet = row[1].strip() if len(row) > 1 else ""
                    if student_id_in_sheet == str(student_id):
                        record_exists = True
                        break
                    if student_id_in_sheet == "":
                        if empty_row_index == -1:
                            empty_row_index = i + 1
            
            if not record_exists:
                if empty_row_index != -1:
                    ws_users.update_cell(empty_row_index, 2, str(student_id))
                else:
                    sana = time.strftime("%Y-%m-%d %H:%M:%S")
                    ws_users.append_row([str(chat_id), str(student_id), sana])

            bot.send_message(
                chat_id, 
                f"✅ **MUVAFFAQIYATLI ULANDI!**\n\n👤 **O'quvchi:** {student_name}\n\nQuyidagi menyudan kerakli bo'limni tanlang.", 
                reply_markup=get_student_keyboard(),
                parse_mode="Markdown"
            )
        else:
            msg = bot.send_message(chat_id, "❌ Bunday ID ga ega o'quvchi topilmadi. Iltimos, ID ni qaytadan to'g'ri kiriting!")
            bot.register_next_step_handler(msg, process_student_id)
            
    except Exception as e:
        bot.send_message(chat_id, f"Xatolik yuz berdi: {e}")

# --- SAHIFALI DAVOMAT ---
def show_davomat_page(chat_id, student_id, page_index=0, edit_message_id=None, refresh=False):
    global sheet, user_history_cache
    if chat_id not in user_history_cache:
        user_history_cache[chat_id] = {}

    if refresh or 'davomat' not in user_history_cache[chat_id]:
        if sheet is None:
            bot.send_message(chat_id, "Tizim vaqtinchalik Google jadvalga ulana olmadi.")
            return
        try:
            ws = sheet.worksheet("Attendance")
            data = ws.get_all_values()
            if not data or len(data) <= 1:
                bot.send_message(chat_id, "Davomat jadvali bo'sh.")
                return

            headers = data[0]
            id_idx = headers.index("O'quvchi ID") 
            guruh_idx = headers.index("Guruh") 
            yil_idx = headers.index("Yil") 
            oy_idx = headers.index("Oy") 

            student_rows = [row for row in data[1:] if row[id_idx] == student_id] 
            if not student_rows:
                bot.send_message(chat_id, "Davomat ma'lumotlari topilmadi.")
                return

            history = []
            for row in student_rows:
                guruh, yil, oy = row[guruh_idx], row[yil_idx], row[oy_idx]
                for col_idx in range(len(headers)):
                    if col_idx in [id_idx, guruh_idx, yil_idx, oy_idx]:
                        continue
                    status = row[col_idx].strip().lower()
                    sana = headers[col_idx]
                    if status in ['bor', 'yoq']:
                        history.append({
                            'guruh': guruh, 'yil': yil, 'oy': oy, 'sana': sana, 'status': status
                        })
            history.reverse()  
            user_history_cache[chat_id]['davomat'] = history
        except Exception as e:
            bot.send_message(chat_id, f"Davomatni yuklashda xatolik: {e}")
            return

    history = user_history_cache[chat_id].get('davomat', [])
    if not history:
        bot.send_message(chat_id, "Davomat ma'lumotlari mavjud emas.")
        return

    page_index = max(0, min(page_index, len(history) - 1))
    item = history[page_index]
    status_emoji = "KELDI ✅" if item['status'] == 'bor' else "KELMADI ❌"
    
    text = f"📅 **Davomat Tarixi** ({page_index + 1}/{len(history)})\n\n" \
           f"📝 **Holat:** Farzandingiz darsga **{status_emoji}**\n" \
           f"🏫 **Guruh:** {item['guruh']}\n" \
           f"📆 **Sana:** {item['sana']}\n" \
           f"📁 **Yil:** {item['yil']}, **Oy:** {item['oy']}"

    markup = get_pagination_keyboard(page_index, len(history), "davomat")

    if edit_message_id:
        try:
            bot.edit_message_text(text, chat_id, edit_message_id, reply_markup=markup, parse_mode="Markdown")
        except Exception:
            pass
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="Markdown")

# --- SAHIFALI TO'LOVLAR ---
def show_tolovlar_page(chat_id, student_id, page_index=0, edit_message_id=None, refresh=False):
    global sheet, user_history_cache
    if chat_id not in user_history_cache:
        user_history_cache[chat_id] = {}

    if refresh or 'tolovlar' not in user_history_cache[chat_id]:
        if sheet is None:
            bot.send_message(chat_id, "Jadval bilan aloqa yo'q.")
            return
        try:
            ws = sheet.worksheet("Kassa")
            data = ws.get_all_values()
            headers = data[0]
            id_idx = headers.index("O'quvchi ID")
            fio_idx = headers.index("O'quvchi FIO")
            guruh_idx = headers.index("Guruh")
            summa_idx = headers.index("Summa")
            sana_idx = headers.index("Sana")
            
            student_rows = [row for row in data[1:] if row[id_idx] == student_id]
            if not student_rows:
                bot.send_message(chat_id, "Kassa jadvalidan ma'lumot topilmadi.")
                return

            history = []
            for row in student_rows:
                history.append({
                    'fio': row[fio_idx],
                    'guruh': row[guruh_idx],
                    'summa': row[summa_idx],
                    'sana': row[sana_idx]
                })
            history.reverse()  
            user_history_cache[chat_id]['tolovlar'] = history
        except Exception as e:
            bot.send_message(chat_id, f"To'lovlarni yuklashda xatolik: {str(e)}")
            return

    history = user_history_cache[chat_id].get('tolovlar', [])
    if not history:
        bot.send_message(chat_id, "To'lov ma'lumotlari topilmadi.")
        return

    page_index = max(0, min(page_index, len(history) - 1))
    item = history[page_index]
    
    text = f"💳 **To'lovlar Tarixi** ({page_index + 1}/{len(history)})\n\n" \
           f"👤 **O'quvchi:** {item['fio']}\n" \
           f"🏫 **Guruh:** {item['guruh']}\n" \
           f"💳 **To'lov summasi:** {item['summa']} so'm\n" \
           f"📅 **Sana:** {item['sana']}"

    markup = get_pagination_keyboard(page_index, len(history), "tolovlar")

    if edit_message_id:
        try:
            bot.edit_message_text(text, chat_id, edit_message_id, reply_markup=markup, parse_mode="Markdown")
        except Exception:
            pass
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode="Markdown")

# --- INLAYN TUGMALAR ---
@bot.callback_query_handler(func=lambda call: call.data.startswith("page_"))
def handle_page_navigation(call):
    chat_id = call.message.chat.id
    if chat_id not in user_sessions or not user_sessions[chat_id]:
        bot.answer_callback_query(call.id, "Sessiya muddati tugagan. Iltimos /start buyrug'ini bosing.", show_alert=True)
        return
    
    student_id = user_sessions[chat_id]
    parts = call.data.split("_")
    section_type = parts[1]
    page_index = int(parts[2])
    
    if section_type == "davomat":
        show_davomat_page(chat_id, student_id, page_index=page_index, edit_message_id=call.message.message_id)
    elif section_type == "tolovlar":
        show_tolovlar_page(chat_id, student_id, page_index=page_index, edit_message_id=call.message.message_id)
        
    bot.answer_callback_query(call.id)

# --- AVTO-DAVOMAT TEKSHIRISH ---
def check_attendance_changes_loop():
    global sheet, last_attendance_cache, is_first_run
    
    while True:
        if sheet is None:
            time.sleep(2)
            continue
            
        try:
            ws = sheet.worksheet("Attendance")
            data = ws.get_all_values()
            
            if data and len(data) > 1:
                headers = data[0]
                id_idx = headers.index("O'quvchi ID")
                guruh_idx = headers.index("Guruh")
                yil_idx = headers.index("Yil")
                oy_idx = headers.index("Oy")
                
                current_states = {}
                
                for row in data[1:]:
                    student_id = row[id_idx].strip()
                    if not student_id: continue
                    
                    found_status = None
                    found_sana = None
                    
                    for col_idx in range(len(headers) - 1, -1, -1):
                        if col_idx in [id_idx, guruh_idx, yil_idx, oy_idx]: continue
                        status = row[col_idx].strip().lower()
                        if status in ['bor', 'yoq']:
                            found_status = status
                            found_sana = headers[col_idx]
                            break
                    
                    if found_status:
                        current_states[student_id] = {
                            'status': found_status, 'sana': found_sana, 'guruh': row[guruh_idx],
                            'yil': row[yil_idx], 'oy': row[oy_idx]
                        }
                
                if not is_first_run:
                    for student_id, current in current_states.items():
                        previous = last_attendance_cache.get(student_id)
                        
                        if not previous or previous['status'] != current['status'] or previous['sana'] != current['sana']:
                            for chat_id, sub_student_id in list(active_subscriptions.items()):
                                if sub_student_id == student_id:
                                    guruh, yil, oy, sana = current['guruh'], current['yil'], current['oy'], current['sana']
                                    if current['status'] == 'bor':
                                        bot.send_message(chat_id, f"⚡️ **YANGI:** Farzandingiz darsga **KELDI** ✅\n(Guruh: {guruh}, Yil: {yil}, Oy: {oy}, Sana: {sana})", parse_mode="Markdown")
                                    elif current['status'] == 'yoq':
                                        bot.send_message(chat_id, f"⚡️ **YANGI:** Farzandingiz darsga **KELMADI** ❌\n(Guruh: {guruh}, Yil: {yil}, Oy: {oy}, Sana: {sana})", parse_mode="Markdown")
                
                last_attendance_cache = current_states
                is_first_run = False
                
        except Exception as e:
            print(f"Orqa fonda davomatni tekshirishda xatolik: {e}")
            
        time.sleep(10)

# --- BALANS ---
def get_balans(chat_id, student_id):
    global sheet
    if sheet is None:
        bot.send_message(chat_id, "Jadval bilan aloqa yo'q.")
        return
    try:
        ws = sheet.worksheet("Students")
        data = ws.get_all_values()
        headers = data[0]
        id_idx, fio_idx, guruh_idx, balans_idx, status_idx = headers.index("studentId"), headers.index("Namestudent"), headers.index("Group Name"), headers.index("Balans"), headers.index("Status")
        student_rows = [row for row in data[1:] if row[id_idx] == student_id]
        if not student_rows:
            bot.send_message(chat_id, "Students jadvalidan ushbu ID topilmadi.")
            return
        fio = student_rows[0][fio_idx]
        guruh_str = ", ".join([row[guruh_idx] for row in student_rows if row[guruh_idx]])
        balans_str = ", ".join([row[balans_idx] for row in student_rows if row[balans_idx]])
        holati_str = ", ".join(list(set([row[status_idx] for row in student_rows if row[status_idx]])))
        
        bot.send_message(chat_id, f"👤 **FIO:** {fio}\n🏫 **Guruh:** {guruh_str}\n💰 **Balans:** {balans_str} so'm\n📌 **Holati:** {holati_str}", parse_mode="Markdown")
    except Exception as e:
        bot.send_message(chat_id, f"Balansni yuklashda xatolik: {str(e)}")

# --- ADMIN BROADCAST (/elon TIZIMI) ---
@bot.message_handler(commands=['elon'])
def send_broadcast_command(message):
    chat_id = message.chat.id
    if chat_id != ADMIN_ID:
        bot.send_message(chat_id, "Sizda bu buyruqdan foydalanish huquqi yo'q 🚫")
        return

    msg = bot.send_message(chat_id, "✍️ Barchaga (shu jumladan kanal va guruhlarga) yubormoqchi bo'lgan yangilik yoki xabaringizni kiriting:\n_(Matn, Rasm yoki Video jo'natishingiz mumkin)_")
    bot.register_next_step_handler(msg, process_broadcast_message)

def process_broadcast_message(message):
    chat_id = message.chat.id
    global sheet
    if sheet is None:
        bot.send_message(chat_id, "Jadval bilan aloqa yo'q.")
        return

    bot.send_message(chat_id, "🔄 Xabar tarqatilish boshlandi, iltimos kuting...")
    success_count = 0
    try:
        ws_users = sheet.worksheet("Foydalanuvchilar")
        users_data = ws_users.get_all_values()
        
        sent_ids = set()
        
        for row in users_data[1:]:
            if len(row) > 0 and row[0].strip():
                user_chat_id = row[0].strip()
                
                if user_chat_id in sent_ids:
                    continue
                sent_ids.add(user_chat_id)
                
                try:
                    if message.content_type == 'text':
                        bot.send_message(user_chat_id, f"📢 **YANGILIK:**\n\n{message.text}", parse_mode="Markdown")
                    elif message.content_type == 'photo':
                        caption = message.caption if message.caption else ""
                        bot.send_photo(user_chat_id, message.photo[-1].file_id, caption=f"📢 **YANGILIK:**\n\n{caption}", parse_mode="Markdown")
                    elif message.content_type == 'video':
                        caption = message.caption if message.caption else ""
                        bot.send_video(user_chat_id, message.video.file_id, caption=f"📢 **YANGILIK:**\n\n{caption}", parse_mode="Markdown")
                    else:
                        bot.copy_message(user_chat_id, chat_id, message.message_id)
                        
                    success_count += 1
                    time.sleep(0.05)
                except Exception:
                    pass
                    
        bot.send_message(ADMIN_ID, f"✅ Yangilik jadvaldagi {success_count} ta foydalanuvchi va kanallarga muvaffaqiyatli yuborildi!")
    except Exception as e:
        bot.send_message(ADMIN_ID, f"❌ Xabar yuborishda xatolik: {e}")

# --- QARZDORLAR ---
@bot.message_handler(commands=['qarzdorlar'])
def send_debtors_alert(message):
    chat_id = message.chat.id
    if chat_id != ADMIN_ID:
        bot.send_message(chat_id, "Sizda bu buyruqdan foydalanish huquqi yo'q 🚫")
        return
        
    global sheet
    if sheet is None:
        bot.send_message(chat_id, "Jadval bilan aloqa yo'q.")
        return

    bot.send_message(chat_id, "🔄 Jadvaldan qarzdorlar va obunachilar ro'yxati tekshirilmoqda...")

    try:
        ws_students = sheet.worksheet("Students")
        students_data = ws_students.get_all_values()
        st_headers = students_data[0]
        id_idx, fio_idx, balans_idx, guruh_idx = st_headers.index("studentId"), st_headers.index("Namestudent"), st_headers.index("Balans"), st_headers.index("Group Name")

        ws_users = sheet.worksheet("Foydalanuvchilar")
        users_data = ws_users.get_all_values()
        
        db_users = []
        for row in users_data[1:]:
            if len(row) >= 2 and row[0].strip() and row[1].strip():
                db_users.append((row[0].strip(), row[1].strip()))

        sent_count, debtors_found = 0, 0

        for row in students_data[1:]:
            student_id, fio, balans_str, guruh = row[id_idx].strip(), row[fio_idx].strip(), row[balans_idx].strip(), row[guruh_idx].strip()
            is_debt = False
            if '-' in balans_str:
                is_debt = True
            else:
                try:
                    if float(balans_str.replace(" ", "").replace(",", "")) < 0: is_debt = True
                except: pass

            if is_debt:
                debtors_found += 1
                for u_chat_id, u_student_id in db_users:
                    if u_student_id == student_id:
                        try:
                            alert_text = f"⚠️ **Hurmatli ota-ona!**\n\nFarzandingiz **{fio}** ({guruh} guruhi) ning balansi joriy holatda **{balans_str}** so'mni tashkil etmoqda.\n\nIltimos, to'lovni qisqa muddat ichida amalga oshirishingizni so'raymiz. 🤝"
                            bot.send_message(u_chat_id, alert_text, parse_mode="Markdown")
                            sent_count += 1
                            time.sleep(0.05)
                        except Exception: pass

        bot.send_message(chat_id, f"📊 **Hisobot:**\n\n• Jadvaldan topilgan umumiy qarzdorlar: {debtors_found} ta\n• Bot orqali ogohlantirish yuborilgan ota-onalar: {sent_count} ta", parse_mode="Markdown")
    except Exception as e:
        bot.send_message(chat_id, f"❌ Xatolik yuz berdi: {e}")  
        
# --- ISHGA TUSHIRISH ---
if __name__ == "__main__":
    bg_thread = threading.Thread(target=check_attendance_changes_loop, daemon=True)
    bg_thread.start()
    
    print("✅ Bot ishga tushdi...")
    bot.infinity_polling(skip_pending=True)