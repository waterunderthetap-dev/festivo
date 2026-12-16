/** Переводы: [uz-latin, uz-cyrillic, ru, en]. Индекс по языку. */
import type { Lang } from "./types";

const ORDER: Lang[] = ["uz", "uz_cyrl", "ru", "en"];

const D: Record<string, [string, string, string, string]> = {
  // ------------------------------------------------------------- общее
  "common.loading": ["Yuklanmoqda…", "Юкланмоқда…", "Загрузка…", "Loading…"],
  "common.retry": ["Qayta urinish", "Қайта уриниш", "Повторить", "Retry"],
  "common.cancel": ["Bekor qilish", "Бекор қилиш", "Отмена", "Cancel"],
  "common.save": ["Saqlash", "Сақлаш", "Сохранить", "Save"],
  "common.saved": ["Saqlandi", "Сақланди", "Сохранено", "Saved"],
  "common.delete": ["O'chirish", "Ўчириш", "Удалить", "Delete"],
  "common.edit": ["Tahrirlash", "Таҳрирлаш", "Редактировать", "Edit"],
  "common.search": ["Qidirish", "Қидириш", "Поиск", "Search"],
  "common.all": ["Hammasi", "Ҳаммаси", "Все", "All"],
  "common.soldOut": ["Tugadi", "Тугади", "Распродано", "Sold out"],
  "common.from": ["dan", "дан", "от", "from"],
  "common.places": ["joy", "жой", "мест", "seats"],
  "common.buy": ["Sotib olish", "Сотиб олиш", "Купить", "Buy"],
  "common.next": ["Davom etish", "Давом этиш", "Продолжить", "Continue"],
  "common.confirm": ["Tasdiqlash", "Тасдиқлаш", "Подтвердить", "Confirm"],
  "common.close": ["Yopish", "Ёпиш", "Закрыть", "Close"],
  "common.error": ["Xatolik", "Хатолик", "Ошибка", "Error"],
  "common.empty": ["Bo'sh", "Бўш", "Пусто", "Empty"],
  "common.today": ["Bugun", "Бугун", "Сегодня", "Today"],
  "common.tomorrow": ["Ertaga", "Эртага", "Завтра", "Tomorrow"],
  "common.apply": ["Qo'llash", "Қўллаш", "Применить", "Apply"],
  "common.add": ["Qo'shish", "Қўшиш", "Добавить", "Add"],
  "common.upload": ["Yuklash", "Юклаш", "Загрузить", "Upload"],
  "common.copy": ["Nusxalash", "Нусхалаш", "Скопировать", "Copy"],
  "common.copied": ["Nusxalandi", "Нусхаланди", "Скопировано", "Copied"],
  "common.network": ["Tarmoq xatosi", "Тармоқ хатоси", "Ошибка сети", "Network error"],
  "common.currency": ["so'm", "сўм", "сум", "UZS"],
  "common.required": ["To'ldirish shart", "Тўлдириш шарт", "Обязательное поле", "Required"],
  // ------------------------------------------------------------- табы
  "tabs.home": ["Asosiy", "Асосий", "Главная", "Home"],
  "tabs.tickets": ["Chiptalar", "Чипталар", "Билеты", "Tickets"],
  "tabs.profile": ["Profil", "Профил", "Профиль", "Profile"],
  // ------------------------------------------------------------- главная
  "home.title": ["Qayerga boramiz?", "Қаерга борамиз?", "Куда пойдём?", "Where to?"],
  "home.popular": ["Mashhur", "Машҳур", "Популярное", "Popular"],
  "home.upcoming": ["Yaqin orada", "Яқин орада", "Скоро", "Upcoming"],
  "home.searchPlaceholder": ["Tadbir yoki joy", "Тадбир ёки жой", "Событие или место", "Event or venue"],
  "home.nothing": ["Hech narsa topilmadi", "Ҳеч нарса топилмади", "Ничего не найдено", "Nothing found"],
  "home.tagline": ["Festival va konsertlar", "Фестивал ва концертлар", "Фестивали и концерты", "Festivals & concerts"],
  // ------------------------------------------------------------- событие
  "event.about": ["Tavsif", "Тавсиф", "Описание", "About"],
  "event.program": ["Dastur", "Дастур", "Программа", "Program"],
  "event.venue": ["Manzil", "Манзил", "Место", "Venue"],
  "event.tickets": ["Chiptalar", "Чипталар", "Билеты", "Tickets"],
  "event.select": ["Chipta tanlang", "Чипта танланг", "Выберите билет", "Choose tickets"],
  "event.left": ["qoldi", "қолди", "осталось", "left"],
  "event.early": ["Erta narx", "Эрта нарх", "Ранняя цена", "Early price"],
  "event.earlyUntil": ["gacha", "гача", "до", "until"],
  "event.earlyHint": ["Erta narx tugadi", "Эрта нарх тугади", "Ранняя цена закончилась", "Early price ended"],
  // ------------------------------------------------------------- оплата
  "checkout.title": ["To'lov", "Тўлов", "Оплата", "Checkout"],
  "checkout.promo": ["Promokod", "Промокод", "Промокод", "Promo code"],
  "checkout.total": ["Jami", "Жами", "Итого", "Total"],
  "checkout.pay": ["To'lash", "Тўлаш", "Оплатить", "Pay"],
  "checkout.method": ["To'lov usuli", "Тўлов усули", "Способ оплаты", "Payment method"],
  "checkout.card": ["Karta orqali o'tkazma", "Карта орқали ўтказма", "Перевод на карту", "Bank transfer"],
  "checkout.cardHolder": ["Karta egasi", "Карта эгаси", "Держатель карты", "Card holder"],
  "checkout.cardNumber": ["Karta raqami", "Карта рақами", "Номер карты", "Card number"],
  "checkout.receipt": ["Chekni yuklash", "Чекни юклаш", "Загрузить чек", "Upload receipt"],
  "checkout.receiptSent": ["Chek yuborildi", "Чек юборилди", "Чек отправлен", "Receipt sent"],
  "checkout.waiting": ["To'lov tasdiqlanishini kutamiz", "Тўлов тасдиқланишини кутамиз", "Ждём подтверждения оплаты", "Waiting for confirmation"],
  "checkout.paid": ["To'landi", "Тўланди", "Оплачено", "Paid"],
  "checkout.expires": ["muddat", "муддат", "истекает через", "expires in"],
  "checkout.ready": ["Chiptalar «Chiptalar» bo'limida", "Чипталар «Чипталар» бўлимида", "Билеты уже в разделе «Билеты»", "Tickets are in the Tickets tab"],
  "checkout.opened": ["To'lov oynasi ochildi", "Тўлов ойнаси очилди", "Окно оплаты открыто", "Payment window opened"],
  "checkout.openAgain": ["Qayta ochish", "Қайта очиш", "Открыть снова", "Open again"],
  "checkout.payAmount": ["To'lov summasi", "Тўлов суммаси", "Сумма к оплате", "Amount to pay"],
  "checkout.comment": ["Izoh (chekda)", "Изоҳ (чекда)", "Комментарий (в чеке)", "Comment (on receipt)"],
  // ------------------------------------------------------------- билеты
  "tickets.title": ["Mening chiptalarim", "Менинг чипталарим", "Мои билеты", "My tickets"],
  "tickets.empty": ["Hali chipta yo'q. Birinchi tadbirni tanlang.", "Ҳали чипта йўқ. Биринчи тадбирни танланг.", "Пока нет билетов. Выберите первое событие.", "No tickets yet. Pick your first event."],
  "tickets.active": ["Faol", "Фаол", "Активен", "Active"],
  "tickets.used": ["Ishlatilgan", "Ишлатилган", "Использован", "Used"],
  "tickets.refunded": ["Qaytarilgan", "Қайтарилган", "Возврат", "Refunded"],
  "tickets.getQr": ["QR-ni chatga yuborish", "QR ни чатга юбориш", "Прислать QR в чат", "Send the QR to the chat"],
  "tickets.share": ["Ulashish", "Улашиш", "Поделиться", "Share"],
  "tickets.calendar": ["Kalendarga", "Календарга", "В календарь", "Add to calendar"],
  "tickets.showQr": ["Kirishda QR kodni ko'rsating", "Киришда QR кодни кўрсатинг", "Покажите QR на входе", "Show the QR at the entrance"],
  "tickets.number": ["Chipta", "Чипта", "Билет", "Ticket"],
  // ------------------------------------------------------------- профиль
  "profile.title": ["Profil", "Профил", "Профиль", "Profile"],
  "profile.language": ["Til", "Тил", "Язык", "Language"],
  "profile.theme": ["Mavzu", "Мавзу", "Тема", "Theme"],
  "profile.dark": ["Qorong'i", "Қоронғи", "Тёмная", "Dark"],
  "profile.light": ["Yorug'", "Ёруғ", "Светлая", "Light"],
  "profile.support": ["Qo'llab-quvvatlash", "Қўллаб-қувватлаш", "Поддержка", "Support"],
  "profile.supportPlaceholder": ["Savolingizni yozing", "Саволингизни ёзинг", "Ваш вопрос", "Your question"],
  "profile.send": ["Yuborish", "Юбориш", "Отправить", "Send"],
  "profile.supportSent": ["Yuborildi, admin javob beradi", "Юборилди, админ жавоб беради", "Отправлено, админ ответит", "Sent, an admin will reply"],
  "profile.admin": ["Admin panel", "Админ панел", "Админ-панель", "Admin panel"],
  "profile.scanner": ["Skaner", "Сканер", "Сканер", "Scanner"],
  "profile.orders": ["Buyurtmalar tarixi", "Буюртмалар тарихи", "История заказов", "Order history"],
  "profile.preview": ["Brauzer ko'rinishi. Telegramda initData orqali kirish ishlaydi.", "Браузер кўриниши. Telegramда initData орқали кириш ишлайди.", "Браузерный предпросмотр. В Telegram вход по initData.", "Browser preview. In Telegram sign-in works via initData."],
  // ------------------------------------------------------------- сканер
  "scan.title": ["Chipta skaneri", "Чипта сканери", "Сканер билетов", "Ticket scanner"],
  "scan.hint": ["QR kodni kamera bilan skanerlang", "QR кодни камера билан сканерланг", "Наведите камеру на QR-код", "Point the camera at the QR code"],
  "scan.allow": ["Kamerani yoqish", "Камерани ёқиш", "Включить камеру", "Enable camera"],
  "scan.manual": ["Kodni qo'lda kiritish", "Кодни қўлда киритиш", "Ввести код вручную", "Enter code manually"],
  "scan.sent": ["Botga yuborildi. Javob chatda.", "Ботга юборилди. Жавоб чатда.", "Отправлено боту. Ответ придёт в чат.", "Sent to the bot. The answer arrives in chat."],
  "scan.stop": ["Kamerani yopish", "Камерани ёпиш", "Закрыть камеру", "Close camera"],
  "scan.viaBot": ["Kod botga yuborildi — javob chatda keladi.", "Код ботга юборилди — жавоб чатда келади.", "Код ушёл боту — ответ придёт в чат.", "Code sent to the bot, the answer arrives in chat."],
  "scan.peek": ["Tekshirish", "Текшириш", "Проверить", "Check"],
  "scan.let": ["O'tkazish", "Ўтказиш", "Пропустить", "Let in"],
  "scan.where": ["Natija bot chatida: kim, qaysi tadbir, nechta joy qoldi.", "Натижа бот чатида: ким, қайси тадбир, нечта жой қолди.", "Результат придёт в чат бота: кто, какое событие, сколько мест осталось.", "The result arrives in the bot chat: who, which event, seats left."],
  "scan.ok": ["Kirish mumkin", "Кириш мумкин", "Вход разрешён", "Entry allowed"],
  "scan.used": ["Allaqachon ishlatilgan", "Аллақачон ишлатилган", "Уже использован", "Already used"],
  "scan.invalid": ["Chipta topilmadi", "Чипта топилмади", "Билет не найден", "Ticket not found"],
  "scan.noQr": ["Telegram yangilang yoki kodni qo'lda kiriting.", "Telegram янгиланг ёки кодни қўлда киритинг.", "Обновите Telegram или введите код вручную.", "Update Telegram or enter the code manually."],
  "scan.noCamera": ["Kameraga ruxsat yo'q. Ruxsat bering yoki kodni qo'lda kiriting.", "Камерага рухсат йўқ. Рухсат беринг ёки кодни қўлда киритинг.", "Нет доступа к камере. Разрешите камеру или введите код вручную.", "No camera access. Allow the camera or enter the code manually."],
  // ------------------------------------------------------------- админ
  "admin.venues": ["Joylar", "Жойлар", "Локации", "Locations"],
  "admin.newVenue": ["Yangi joy", "Янги жой", "Новая локация", "New location"],
  "admin.uploading": ["Yuklanmoqda", "Юкланмоқда", "Загрузка", "Uploading"],
  "adminEvent.name": ["Nomi", "Номи", "Название", "Title"],
  "adminEvent.city": ["Shahar", "Шаҳар", "Город", "City"],
  "adminEvent.address": ["Manzil", "Манзил", "Адрес", "Address"],
  "adminEvent.cover": ["Muqova rasmi", "Муқова расми", "Обложка", "Cover image"],
  "adminEvent.description": ["Tavsif", "Тавсиф", "Описание", "Description"],
  "admin.title": ["Boshqaruv", "Бошқарув", "Управление", "Dashboard"],
  "admin.revenue": ["Tushum", "Тушум", "Выручка", "Revenue"],
  "admin.orders": ["Buyurtmalar", "Буюртмалар", "Заказы", "Orders"],
  "admin.tickets": ["Chiptalar", "Чипталар", "Билеты", "Tickets"],
  "admin.review": ["Tekshirish kerak", "Текшириш керак", "На проверку", "To review"],
  "admin.events": ["Tadbirlar", "Тадбирлар", "События", "Events"],
  "admin.newEvent": ["Yangi tadbir", "Янги тадбир", "Новое событие", "New event"],
  "admin.settings": ["Sozlamalar", "Созламалар", "Настройки", "Settings"],
  "admin.broadcast": ["Xabar yuborish", "Хабар юбориш", "Рассылка", "Broadcast"],
  "admin.users": ["Foydalanuvchilar", "Фойдаланувчилар", "Пользователи", "Users"],
  "admin.promos": ["Promokodlar", "Промокодлар", "Промокоды", "Promo codes"],
  "admin.logs": ["Harakatlar jurnali", "Ҳаракатлар журнали", "Журнал действий", "Activity log"],
  "admin.export": ["Excel/CSV yuklab olish", "Excel/CSV юклаб олиш", "Экспорт в CSV", "Export CSV"],
  "admin.confirm": ["Tasdiqlash", "Тасдиқлаш", "Подтвердить", "Confirm"],
  "admin.refund": ["Qaytarish", "Қайтариш", "Возврат", "Refund"],
  "admin.confirmDelete": ["O'chirishni tasdiqlang", "Ўчиришни тасдиқланг", "Точно удалить?", "Delete for sure?"],
  "admin.publish": ["E'lon qilish", "Эълон қилиш", "Опубликовать", "Publish"],
  "admin.hide": ["Yashirish", "Яшириш", "Скрыть", "Hide"],
  "admin.duplicate": ["Nusxalash", "Нусхалаш", "Дублировать", "Duplicate"],
  "admin.topEvents": ["Eng yaxshi tadbirlar", "Энг яхши тадбирлар", "Топ событий", "Top events"],
  "admin.noAccess": ["Ruxsat yo'q", "Рухсат йўқ", "Нет доступа", "No access"],
  // ------------------------------------------------------------- админ: событие
  "ae.name": ["Nomi", "Номи", "Название", "Title"],
  "ae.description": ["Tavsif", "Тавсиф", "Описание", "Description"],
  "ae.program": ["Dastur", "Дастур", "Программа", "Program"],
  "ae.date": ["Sana va vaqt", "Сана ва вақт", "Дата и время", "Date and time"],
  "ae.location": ["Manzil", "Манзил", "Локация", "Location"],
  "ae.venue": ["Joy nomi", "Жой номи", "Название места", "Venue name"],
  "ae.address": ["Shahar, manzil", "Шаҳар, манзил", "Город, адрес", "City, address"],
  "ae.category": ["Kategoriya", "Категория", "Категория", "Category"],
  "ae.status": ["Holat", "Ҳолат", "Статус", "Status"],
  "ae.cover": ["Muqova", "Муқова", "Обложка", "Cover"],
  "ae.gallery": ["Galereya", "Галерея", "Галерея", "Gallery"],
  "ae.ticketTypes": ["Chipta turlari", "Чипта турлари", "Типы билетов", "Ticket types"],
  "ae.addType": ["Tur qo'shish", "Тур қўшиш", "Добавить тип", "Add type"],
  "ae.price": ["Narx", "Нарх", "Цена", "Price"],
  "ae.qty": ["Soni", "Сони", "Количество", "Quantity"],
  "ae.limit": ["Limit", "Лимит", "Лимит на человека", "Per person"],
  "ae.earlyPrice": ["Erta narx", "Эрта нарх", "Ранняя цена", "Early price"],
  "ae.earlyUntil": ["Erta narx tugashi", "Эрта нарх тугаши", "Ранняя цена до", "Early price until"],
  "ae.dragHint": ["Surib tartiblang", "Суриб тартибланг", "Перетащите, чтобы изменить порядок", "Drag to reorder"],
  // ------------------------------------------------------------- админ: заказы
  "ao.status.created": ["Yaratilgan", "Яратилган", "Создан", "Created"],
  "ao.status.pending": ["To'lov kutilmoqda", "Тўлов кутилмоқда", "Ожидает оплаты", "Pending"],
  "ao.status.review": ["Chek tekshirilmoqda", "Чек текширилмоқда", "Чек на проверке", "Receipt review"],
  "ao.status.paid": ["To'langan", "Тўланган", "Оплачен", "Paid"],
  "ao.status.cancelled": ["Bekor qilingan", "Бекор қилинган", "Отменён", "Cancelled"],
  "ao.status.refunded": ["Qaytarilgan", "Қайтарилган", "Возврат", "Refunded"],
  "ao.openReceipt": ["Chekni ochish", "Чекни очиш", "Открыть чек", "Open receipt"],
  // ------------------------------------------------------------- админ: настройки
  "as.instagram": ["Instagram havolasi", "Instagram ҳаволаси", "Ссылка на Instagram", "Instagram link"],
  "as.telegramGroup": ["Telegram guruh havolasi", "Telegram гуруҳ ҳаволаси", "Ссылка на Telegram-группу", "Telegram group link"],
  "as.telegramChannel": ["Telegram kanal havolasi", "Telegram канал ҳаволаси", "Ссылка на Telegram-канал", "Telegram channel link"],
  "as.gate": ["Majburiy obuna", "Мажбурий обуна", "Обязательная подписка", "Force subscription"],
  "as.gateHint": ["Mini App faqat obunadan keyin ochiladi", "Mini App фақат обунадан кейин очилади", "Mini App открывается только после подписки", "Mini App opens only after subscribing"],
  "as.channels": ["Kanallar (har qatorda: username | nom)", "Каналлар (ҳар қаторда: username | ном)", "Каналы (по одному в строке: username | название)", "Channels (one per line: username | title)"],
  "as.creator": ["Muallif", "Муаллиф", "Создатель", "Creator"],
  "as.creatorName": ["Ism", "Исм", "Имя", "Name"],
  "as.creatorRole": ["Lavozim", "Лавозим", "Должность", "Role"],
  "as.creatorPhoto": ["Rasm havolasi", "Расм ҳаволаси", "Ссылка на фото", "Photo URL"],
  "as.creatorBio": ["Muallif haqida", "Муаллиф ҳақида", "О создателе", "About the creator"],
  "as.about": ["Ilova haqida matni", "Илова ҳақида матни", "Текст о приложении", "About text"],
  "as.venues": ["Joylar", "Жойлар", "Локации", "Locations"],
  "as.brand": ["Brend nomi", "Бренд номи", "Название бренда", "Brand name"],
  "as.accent": ["Aksent rang", "Аксент ранг", "Акцентный цвет", "Accent color"],
  "as.support": ["Qo'llab-quvvatlash (@username)", "Қўллаб-қувватлаш (@username)", "Поддержка (@username)", "Support (@username)"],
  "as.paymentsNote": ["To'lov haqida matn", "Тўлов ҳақида матн", "Текст про оплату", "Payment note"],
  "as.providers": ["To'lov usullari", "Тўлов усуллари", "Способы оплаты", "Payment methods"],
  "as.providersHint": ["Click va Payme .env da kalitlar qo'shilgach ishlaydi", "Click ва Payme .env да калитлар қўшилгач ишлайди", "Click и Payme заработают после ключей в .env", "Click and Payme work once keys are in .env"],
  // ------------------------------------------------------------- админ: пользователи
  "au.role": ["Rol", "Рол", "Роль", "Role"],
  "au.owner": ["Egasi", "Эгаси", "Владелец", "Owner"],
  "au.manager": ["Menejer", "Менежер", "Менеджер", "Manager"],
  "au.scanner": ["Skanerchi", "Сканерчи", "Сканер", "Scanner"],
  "au.user": ["Foydalanuvchi", "Фойдаланувчи", "Пользователь", "User"],
  "au.block": ["Bloklash", "Блоклаш", "Заблокировать", "Block"],
  "au.unblock": ["Blokdan chiqarish", "Блокдан чиқариш", "Разблокировать", "Unblock"],
  "au.blocked": ["Bloklangan", "Блокланган", "Заблокирован", "Blocked"],
  // ------------------------------------------------------------- админ: промокоды
  "ap.code": ["Kod", "Код", "Код", "Code"],
  "ap.percent": ["Chegirma %", "Чегирма %", "Скидка %", "Discount %"],
  "ap.amount": ["Chegirma summa", "Чегирма сумма", "Скидка, сумма", "Discount amount"],
  "ap.limit": ["Ishlatish limiter", "Ишлатиш лимити", "Лимит использований", "Usage limit"],
  "ap.used": ["Ishlatilgan", "Ишлатилган", "Использовано", "Used"],
  "ap.create": ["Promokod yaratish", "Промокод яратиш", "Создать промокод", "Create promo"],
  // ------------------------------------------------------------- админ: рассылка
  "ab.text": ["Xabar matni", "Хабар матни", "Текст сообщения", "Message text"],
  "ab.photo": ["Rasm havolasi", "Расм ҳаволаси", "Ссылка на фото", "Photo URL"],
  "ab.buttonText": ["Tugma matni", "Тугма матни", "Текст кнопки", "Button text"],
  "ab.buttonUrl": ["Tugma havolasi", "Тугма ҳаволаси", "Ссылка кнопки", "Button URL"],
  "ab.segment": ["Kimga", "Кимга", "Кому", "Audience"],
  "ab.segment.all": ["Hammaga", "Ҳаммага", "Всем", "Everyone"],
  "ab.segment.buyers": ["Xaridorlarga", "Харидорларга", "Покупателям", "Buyers"],
  "ab.segment.no_tickets": ["Chiptasizlarga", "Чиптасизларга", "Без билетов", "No tickets"],
  "ab.send": ["Yuborish", "Юбориш", "Отправить", "Send"],
  "home.greeting": ["Xush kelibsiz 👋", "Хуш келибсиз 👋", "С возвращением 👋", "Welcome back 👋"],
  "home.greetingNamed": ["Salom, {name} 👋", "Салом, {name} 👋", "Привет, {name} 👋", "Hi, {name} 👋"],
  "profile.you": ["Siz", "Сиз", "Вы", "You"],
  "profile.telegramId": ["Telegram ID", "Telegram ID", "Telegram ID", "Telegram ID"],
  "checkout.openChat": ["Bot chatiga o'tish", "Бот чатига ўтиш", "Открыть чат с ботом", "Open bot chat"],
  "checkout.ghHint": [
    "To'lov va chipta bot chatida: u yerda karta, tasdiqlash va QR-chipta.",
    "Тўлов ва чипта бот чатида: карта, тасдиқлаш ва QR-чипта.",
    "Оплата и билет — в чате бота: там карта, подтверждение и QR-билет.",
    "Payment and ticket happen in the bot chat: card, confirmation, QR ticket.",
  ],
  "profile.openChat": ["Bot chatiga yozish", "Бот чатига ёзиш", "Написать в чат бота", "Message the bot"],
  "community.title": ["Bizning guruh", "Бизнинг гуруҳ", "Наше сообщество", "Our community"],
  "community.text": ["E'lonlar, savollar va yangiliklar — guruhda.", "Эълонлар, саволлар ва янгиликлар — гуруҳда.", "Анонсы, вопросы и новости — в группе.", "Announcements, questions and news in the group."],
  "community.join": ["Guruhga qo'shilish", "Гуруҳга қўшилиш", "Вступить в группу", "Join the group"],
  // ------------------------------------------------------------- админка
  "event.good": ["Bilish foydali", "Билиш фойдали", "Полезно знать", "Good to know"],
  "cat.festival": ["Festival", "Фестиваль", "Фестиваль", "Festival"],
  "cat.concert": ["Konsert", "Концерт", "Концерт", "Concert"],
  "cat.conference": ["Konferensiya", "Конференция", "Конференция", "Conference"],
  "cat.party": ["Kecha", "Кеча", "Вечеринка", "Party"],
  "ad.title": ["Boshqaruv", "Бошқарув", "Админка", "Admin"],
  "ad.events": ["Tadbirlar", "Тадбирлар", "События", "Events"],
  "ad.venues": ["Joylar", "Жойлар", "Локации", "Venues"],
  "ad.settings": ["Sozlamalar", "Созламалар", "Настройки", "Settings"],
  "ad.newEvent": ["Yangi tadbir", "Янги тадбир", "Новое событие", "New event"],
  "ad.newVenue": ["Yangi joy", "Янги жой", "Новая локация", "New venue"],
  "ad.nameRu": ["Nomi (ruscha)", "Номи (русча)", "Название (рус.)", "Title (ru)"],
  "ad.nameUz": ["Nomi (o'zbekcha)", "Номи (ўзбекча)", "Название (узб.)", "Title (uz)"],
  "ad.descRu": ["Tavsif (ruscha)", "Тавсиф (русча)", "Описание (рус.)", "Description (ru)"],
  "ad.descUz": ["Tavsif (o'zbekcha)", "Тавсиф (ўзбекча)", "Описание (узб.)", "Description (uz)"],
  "ad.category": ["Turkum", "Туркум", "Категория", "Category"],
  "ad.when": ["Sana va vaqt", "Сана ва вақт", "Дата и время", "Date and time"],
  "ad.venue": ["Joy", "Жой", "Локация", "Venue"],
  "ad.address": ["Manzil", "Манзил", "Адрес", "Address"],
  "ad.price": ["Narx", "Нарх", "Цена", "Price"],
  "ad.cover": ["Muqova rasmi (havola)", "Муқова расми (ҳавола)", "Обложка (ссылка)", "Cover (link)"],
  "ad.video": ["Video (havola)", "Видео (ҳавола)", "Видео (ссылка)", "Video (link)"],
  "ad.featured": ["Mashhur", "Машҳур", "Популярное", "Featured"],
  "ad.publish": ["E'lon qilish", "Эълон қилиш", "Опубликовать", "Publish"],
  "ad.hide": ["Yashirish", "Яшириш", "Скрыть", "Hide"],
  "ad.pinned": ["Yuqorida", "Юқорида", "Закреплено", "Pinned"],
  "ad.creator": ["Muallif", "Муаллиф", "Создатель", "Creator"],
  "ad.role": ["Lavozim", "Лавозим", "Должность", "Role"],
  "ad.instagram": ["Instagram", "Instagram", "Instagram", "Instagram"],
  "ad.telegram": ["Telegram guruh", "Telegram гуруҳ", "Telegram-группа", "Telegram group"],
  "ad.card": ["Karta raqami", "Карта рақами", "Номер карты", "Card number"],
  "ad.cardHolder": ["Karta egasi", "Карта эгаси", "Владелец карты", "Card holder"],
  "ad.orders": ["Buyurtmalar", "Буюртмалар", "Заказы", "Orders"],
  "ad.ordersHint": ["Buyurtmalar bot chatida: /orders", "Буюртмалар бот чатида: /orders", "Заказы приходят в чат бота: команда /orders", "Orders arrive in the bot chat: /orders"],
  "ad.syncHint": ["Saqlash botga yuboriladi, ilova yopiladi va qayta ochiladi.", "Сақлаш ботга юборилади, илова ёпилади ва қайта очилади.", "Сохранение уходит боту: приложение закроется, откройте его снова.", "Saving goes to the bot: the app closes, open it again."],
  "ad.tooBig": ["Juda uzun matn — qisqartiring.", "Жуда узун матн — қисқартиринг.", "Слишком длинный текст — сократите.", "Text is too long, shorten it."],
  "ad.noTelegram": [
    "Saqlash faqat Telegram ichida ishlaydi.",
    "Сақлаш фақат Telegram ичида ишлайди.",
    "Откройте приложение из чата бота. Удалить можно и командой: /del ID",
    "Saving works only inside Telegram. You can also delete with /del ID.",
  ],
  "ad.sent": ["Botga yuborildi — tasdiq chatda keladi", "Ботга юборилди — тасдиқ чатда келади", "Отправлено боту, подтверждение придёт в чат", "Sent to the bot, confirmation comes in the chat"],
  "ad.noAccess": ["Ruxsat yo'q", "Рухсат йўқ", "Нет доступа", "No access"],
  "ad.deleteConfirm": ["O'chirilsinmi?", "Ўчирилсинми?", "Удалить безвозвратно?", "Delete permanently?"],
  "tabs.locations": ["Joylar", "Жойлар", "Локации", "Locations"],
  "tabs.about": ["Ilova haqida", "Илова ҳақида", "О проекте", "About"],

  "loc.title": ["Joylar", "Жойлар", "Локации", "Locations"],
  "loc.subtitle": ["Sahna, klub, ochiq maydon", "Сахна, клуб, очик майдон", "Сцены, клубы, открытые площадки", "Stages, clubs, open air"],
  "loc.pinned": ["Tanlangan", "Танланган", "Закреплено", "Pinned"],
  "loc.events": ["tadbir", "тадбир", "событий", "events"],
  "loc.openMap": ["Xaritada ochish", "Харитада очиш", "Открыть на карте", "Open map"],
  "loc.empty": ["Hozircha joylar yo'q", "Ҳозирча жойлар йўқ", "Пока нет локаций", "No locations yet"],
  "loc.seeEvents": ["Tadbirlar", "Тадбирлар", "События", "Events"],

  "about.title": ["Ilova haqida", "Илова ҳақида", "О проекте", "About"],
  "about.creator": ["Muallif", "Муаллиф", "Создатель", "Creator"],
  "about.aboutApp": ["Ilova haqida", "Илова ҳақида", "О приложении", "About the app"],
  "about.socials": ["Biz ijtimoiy tarmoqlarda", "Биз ижтимоий тармоқларда", "Мы в соцсетях", "Find us"],
  "about.instagram": ["Instagram", "Instagram", "Instagram", "Instagram"],
  "about.telegramGroup": ["Telegram guruh", "Telegram гуруҳ", "Telegram-группа", "Telegram group"],
  "about.telegramChannel": ["Telegram kanal", "Telegram канал", "Telegram-канал", "Telegram channel"],
  "about.writeCreator": ["Muallifga yozish", "Муаллифга ёзиш", "Написать создателю", "Message the creator"],
  "about.version": ["Versiya", "Версия", "Версия", "Version"],

  "sub.title": ["Obuna bo'ling", "Обуна бўлинг", "Подпишитесь", "Subscribe"],
  "sub.text": ["Ilovani ochish uchun kanalimizga obuna bo'ling. Bu bir marta va bepul.", "Иловани очиш учун каналимизга обуна бўлинг. Бу бир марта ва бепул.", "Чтобы открыть приложение, подпишитесь на наш канал. Это один раз и бесплатно.", "Subscribe to our channel to open the app. It takes one tap and it's free."],
  "sub.check": ["Tekshirish", "Текшириш", "Проверить", "Check"],
  "sub.notYet": ["Obuna tasdiqlanmadi", "Обуна тасдиқланмади", "Подписка не подтверждена", "Subscription not confirmed"],
  "sub.ok": ["Tayyor! Xush kelibsiz", "Тайёр! Хуш келибсиз", "Готово! Добро пожаловать", "All set! Welcome"],

  "splash.loading": ["Yuklanmoqda", "Юкланмоқда", "Загрузка", "Loading"],
  "common.pinned": ["Zakrep", "Закреп", "Закреп", "Pinned"],
  "common.details": ["Batafsil", "Батафсил", "Подробнее", "Details"],
  "ab.queued": ["Navbatga qo'yildi", "Навбатга қўйилди", "В очереди на отправку", "Queued"],
};

/** Правильное склонение: 1 событие / 2 события / 5 событий. */
export function pluralEvents(lang: Lang, count: number): string {
  const n = Math.abs(count);
  if (lang === "en") return `${n} ${n === 1 ? "event" : "events"}`;
  if (lang === "uz") return `${n} tadbir`;
  if (lang === "uz_cyrl") return `${n} тадбир`;
  const mod100 = n % 100;
  const mod10 = n % 10;
  if (mod100 >= 11 && mod100 <= 14) return `${n} событий`;
  if (mod10 === 1) return `${n} событие`;
  if (mod10 >= 2 && mod10 <= 4) return `${n} события`;
  return `${n} событий`;
}

/** Остаток мест: 1 место / 2 места / 5 мест. */
export function pluralSeats(lang: Lang, count: number): string {
  const n = Math.abs(count);
  if (lang === "en") return `${n} ${n === 1 ? "seat" : "seats"}`;
  if (lang === "uz") return `${n} ta joy`;
  if (lang === "uz_cyrl") return `${n} та жой`;
  const mod100 = n % 100, mod10 = n % 10;
  if (mod100 >= 11 && mod100 <= 14) return `${n} мест`;
  if (mod10 === 1) return `${n} место`;
  if (mod10 >= 2 && mod10 <= 4) return `${n} места`;
  return `${n} мест`;
}

export function translate(lang: Lang, key: string): string {
  const row = D[key];
  if (!row) return key;
  const index = ORDER.indexOf(lang);
  return row[index >= 0 ? index : 0] || row[2] || key;
}

/** Название проекта: по-узбекски и по-русски звучит по-разному. */
export function brandName(settings: { brand_name?: string | null; brand_name_uz?: string | null } | null, lang: string): string {
  const uz = lang === "uz" || lang === "uz_cyrl";
  return (uz ? settings?.brand_name_uz || settings?.brand_name : settings?.brand_name) || "Золотая молодёжь";
}

export function makeT(lang: Lang) {
  return (key: string) => translate(lang, key);
}

export const LANGS: { code: Lang; label: string }[] = [
  { code: "uz", label: "O'zbekcha" },
  { code: "uz_cyrl", label: "Ўзбекча" },
  { code: "ru", label: "Русский" },
  { code: "en", label: "English" },
];
