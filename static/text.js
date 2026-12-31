const TEXT = {
en: {
  title: "Home prices in France", head: "What is a home in France worth?", close: "Close", more: "Details", map: "Map of France: tap to choose a place", cheap: "cheap", dear: "expensive",
  town: "Tap the map or type a town", flat: "Flat", house: "House", area: "Size", rooms: "Rooms", land: "Land", m2: "m²", km: "Km away",
  range: "Most likely between {low} and {high}", similar: "Real sales nearby", nothing: "No similar sales within 25 km.",
  no_sales_here: "No sales data here. Choose a place on the coloured map.", too_many_rooms: "Too many rooms for this size.",
  line: "CatBoost, tested on {test} sales from 2026: typical error {error:1}% (town average: {base_error:1}%).",
  notes: [
    ["The problem", "<p>A buyer sees the asking price, not what homes really sell for. The usual shortcut is the town's average price per square metre times the size. I wanted to do better than that shortcut, for any point in France.</p>"],
    ["Data", "<p><a href='https://www.data.gouv.fr/datasets/demandes-de-valeurs-foncieres/'>DVF</a>, the French tax office's record of every property sale, open licence (Licence Ouverte 2.0). I used {sales} sales of a single home from July 2021 to June 2026.</p><p>The file has one row per piece of land, not per sale, so one house could look like five. Joining those rows correctly was half of the work.</p>"],
    ["How it works", "<p>First I measure the local price level around the point, at four scales from 400 metres to 28 km, using only sales from the two years before. CatBoost, 1,200 small trees, then learns how far a home is from that level because of its size, rooms, land and exact place. It gives three numbers: a low, a middle and a high price.</p><p>Trained on sales to June 2025, tuned on the second half of 2025, tested once on January–June 2026.</p>"],
    ["Results", "<table><tr><th></th><th>Town average</th><th>Model</th></tr><tr><td>Typical (median) error</td><td>{base_error:1}%</td><td>{error:1}%</td></tr><tr><td>Less than 20% away from the real price</td><td>{base_within_20}%</td><td>{within_20}%</td></tr></table><p>The real price was inside the low–high range in {covered}% of test sales; I aimed for 80%. Flats are easier ({error_flat:1}%) than houses ({error_house:1}%).</p>"],
    ["Mistakes and limits", "<ul><li>The records say nothing about condition, floor, view or garden. A ruin and a renovated home look the same.</li><li>Where few homes are sold, the error grows to {error_thin:1}%.</li><li>Alsace, Moselle and Mayotte keep their own registers and are not in the data.</li><li>The price is for an older home without a garage, as in most records.</li><li>This is not an official valuation.</li></ul>"],
  ],
},
ru: {
  title: "Цены на жильё во Франции", head: "Сколько стоит жильё во Франции?", close: "Закрыть", more: "Подробнее", map: "Карта Франции: нажмите, чтобы выбрать место", cheap: "дёшево", dear: "дорого",
  town: "Нажмите на карту или введите город", flat: "Квартира", house: "Дом", area: "Площадь", rooms: "Комнаты", land: "Участок", m2: "м²", km: "До места, км",
  range: "Скорее всего от {low} до {high}", similar: "Настоящие продажи рядом", nothing: "Похожих продаж в пределах 25 км нет.",
  no_sales_here: "Здесь нет данных о продажах. Выберите место на цветной карте.", too_many_rooms: "Слишком много комнат для такой площади.",
  line: "CatBoost, проверка на {test} продажах 2026 года: обычная ошибка {error:1}% (средняя цена города: {base_error:1}%).",
  notes: [
    ["Задача", "<p>Покупатель видит цену в объявлении, а не ту, по которой жильё продаётся. Обычно считают просто: средняя цена метра в городе умножить на площадь. Я хотел сделать точнее, для любой точки Франции.</p>"],
    ["Данные", "<p><a href='https://www.data.gouv.fr/datasets/demandes-de-valeurs-foncieres/'>DVF</a> — записи налоговой службы Франции о каждой продаже недвижимости, открытая лицензия (Licence Ouverte 2.0). Я взял {sales} продаж одного жилья с июля 2021 по июнь 2026.</p><p>В файле строка — это участок земли, а не продажа, поэтому один дом мог выглядеть как пять. Правильно соединить строки было половиной работы.</p>"],
    ["Как это работает", "<p>Сначала я измеряю уровень цен вокруг точки в четырёх масштабах, от 400 метров до 28 км, только по продажам за два предыдущих года. Затем CatBoost, 1 200 небольших деревьев, учится, насколько жильё отличается от этого уровня из-за площади, комнат, участка и точного места. Он даёт три числа: низкую, среднюю и высокую цену.</p><p>Обучение — продажи до июня 2025, настройка — второе полугодие 2025, проверка один раз — январь–июнь 2026.</p>"],
    ["Результаты", "<table><tr><th></th><th>Средняя по городу</th><th>Модель</th></tr><tr><td>Обычная (медианная) ошибка</td><td>{base_error:1}%</td><td>{error:1}%</td></tr><tr><td>Отличие от настоящей цены меньше 20%</td><td>{base_within_20}%</td><td>{within_20}%</td></tr></table><p>Настоящая цена попала в диапазон в {covered}% проверочных продаж; цель была 80%. С квартирами проще ({error_flat:1}%), чем с домами ({error_house:1}%).</p>"],
    ["Ошибки и границы", "<ul><li>В записях нет состояния, этажа, вида и сада. Развалина и дом после ремонта выглядят одинаково.</li><li>Там, где жильё продают редко, ошибка растёт до {error_thin:1}%.</li><li>Эльзас, Мозель и Майотта ведут свои реестры, их в данных нет.</li><li>Цена — для вторичного жилья без гаража, как в большинстве записей.</li><li>Это не официальная оценка.</li></ul>"],
  ],
},
uz: {
  title: "Fransiyada uy narxi", head: "Fransiyada uy qancha turadi?", close: "Yopish", more: "Batafsil ma'lumot", map: "Fransiya xaritasi: joyni tanlash uchun bosing", cheap: "arzon", dear: "qimmat",
  town: "Xaritani bosing yoki shahar yozing", flat: "Kvartira", house: "Hovli uy", area: "Maydon", rooms: "Xonalar", land: "Yer", m2: "m²", km: "Uzoqligi, km",
  range: "Katta ehtimol bilan {low} dan {high} gacha", similar: "Yaqin atrofdagi haqiqiy savdolar", nothing: "25 km ichida o'xshash savdo yo'q.",
  no_sales_here: "Bu yerda savdo ma'lumoti yo'q. Rangli xaritadan joy tanlang.", too_many_rooms: "Bu maydon uchun xonalar juda ko'p.",
  line: "CatBoost, 2026-yilgi {test} ta savdoda sinaldi: odatdagi xato {error:1}% (shahar o'rtachasi: {base_error:1}%).",
  notes: [
    ["Muammo", "<p>Xaridor e'londagi narxni ko'radi, uy aslida qanchaga sotilganini emas. Odatda shahardagi o'rtacha kvadrat metr narxi maydonga ko'paytiriladi. Men Fransiyaning istalgan nuqtasi uchun shundan aniqroq javob bermoqchi edim.</p>"],
    ["Ma'lumot", "<p><a href='https://www.data.gouv.fr/datasets/demandes-de-valeurs-foncieres/'>DVF</a> — Fransiya soliq idorasining har bir mulk savdosi haqidagi yozuvlari, ochiq litsenziya (Licence Ouverte 2.0). 2021-yil iyuldan 2026-yil iyungacha bitta uy sotilgan {sales} ta savdoni oldim.</p><p>Faylda bir qator — bitta savdo emas, bitta yer bo'lagi. Shuning uchun bitta uy beshtadek ko'rinishi mumkin edi. Qatorlarni to'g'ri birlashtirish ishning yarmi bo'ldi.</p>"],
    ["Qanday ishlaydi", "<p>Avval nuqta atrofidagi narx darajasini to'rt xil masshtabda o'lchayman, 400 metrdan 28 km gacha, faqat oldingi ikki yil savdolaridan. Keyin CatBoost, 1 200 ta kichik daraxt, uy maydoni, xonasi, yeri va aniq joyi tufayli shu darajadan qancha farq qilishini o'rganadi. U uchta son beradi: past, o'rta va yuqori narx.</p><p>2025-yil iyungacha bo'lgan savdolarda o'qitildi, 2025-yil ikkinchi yarmida sozlandi, 2026-yil yanvar–iyunda bir marta sinaldi.</p>"],
    ["Natija", "<table><tr><th></th><th>Shahar o'rtachasi</th><th>Model</th></tr><tr><td>Odatdagi (mediana) xato</td><td>{base_error:1}%</td><td>{error:1}%</td></tr><tr><td>Haqiqiy narxdan farqi 20% dan kam</td><td>{base_within_20}%</td><td>{within_20}%</td></tr></table><p>Sinovdagi savdolarning {covered}% ida haqiqiy narx past–yuqori oralig'iga tushdi; maqsad 80% edi. Kvartira osonroq ({error_flat:1}%), hovli uy qiyinroq ({error_house:1}%).</p>"],
    ["Xatolar va chegaralar", "<ul><li>Yozuvlarda uyning holati, qavati, manzarasi va bog'i yo'q. Vayrona ham, ta'mirlangan uy ham bir xil ko'rinadi.</li><li>Uy kam sotiladigan joyda xato {error_thin:1}% gacha oshadi.</li><li>Elzas, Mozel va Mayottaning o'z reyestri bor, ular bu ma'lumotda yo'q.</li><li>Narx ko'p yozuvlardagidek garajsiz, avval yashalgan uy uchun.</li><li>Bu rasmiy baholash emas.</li></ul>"],
  ],
},
};
