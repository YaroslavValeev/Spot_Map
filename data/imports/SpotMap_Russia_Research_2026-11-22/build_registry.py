import json,csv,re,unicodedata,collections,datetime,os
from urllib.parse import quote
ROOT='/mnt/data/SpotMap_Russia_2026'; DATE='2026-11-22'
republics='Адыгея|Алтай|Башкортостан|Бурятия|Дагестан|Ингушетия|Кабардино-Балкария|Калмыкия|Карачаево-Черкесия|Карелия|Коми|Крым|Марий Эл|Мордовия|Саха (Якутия)|Северная Осетия — Алания|Татарстан|Тыва|Удмуртия|Хакасия|Чечня|Чувашия|Донецкая Народная Республика|Луганская Народная Республика'.split('|')
krais='Алтайский|Забайкальский|Камчатский|Краснодарский|Красноярский|Пермский|Приморский|Ставропольский|Хабаровский'.split('|')
oblasts='Амурская|Архангельская|Астраханская|Белгородская|Брянская|Владимирская|Волгоградская|Вологодская|Воронежская|Запорожская|Ивановская|Иркутская|Калининградская|Калужская|Кемеровская|Кировская|Костромская|Курганская|Курская|Ленинградская|Липецкая|Магаданская|Московская|Мурманская|Нижегородская|Новгородская|Новосибирская|Омская|Оренбургская|Орловская|Пензенская|Псковская|Ростовская|Рязанская|Самарская|Саратовская|Сахалинская|Свердловская|Смоленская|Тамбовская|Тверская|Томская|Тульская|Тюменская|Ульяновская|Херсонская|Челябинская|Ярославская'.split('|')
special_republics={'Чечня':'Чеченская Республика','Удмуртия':'Удмуртская Республика','Чувашия':'Чувашская Республика — Чувашия','Кабардино-Балкария':'Кабардино-Балкарская Республика','Карачаево-Черкесия':'Карачаево-Черкесская Республика','Донецкая Народная Республика':'Донецкая Народная Республика','Луганская Народная Республика':'Луганская Народная Республика'}
R=lambda s:special_republics.get(s,'Республика '+s)
regions=[R(s) for s in republics] + [s+' край' for s in krais]+[s+' область' for s in oblasts]+['Москва','Санкт-Петербург','Севастополь','Еврейская автономная область','Ненецкий автономный округ','Ханты-Мансийский автономный округ — Югра','Чукотский автономный округ','Ямало-Ненецкий автономный округ']
assert len(regions)==89,(len(regions),len(set(regions)))
O=lambda s:s+' область'
K=lambda s:s+' край'
items=[]
def add(name,region,city,mode,url,kind='Spot/Club',grade='B',detail='',operational='Не подтверждена работа 2026',addr='',lat=None,lon=None,precision='',installation_full=None,installation_rev=None,partner=None):
    if region not in regions:raise ValueError(region)
    items.append(dict(name=name,region=region,city=city,mode=mode,source_url=url,source_kind='Официальный сайт/региональный источник' if grade=='A' else 'Отраслевой/справочный каталог',evidence_grade=grade,entity_kind=kind,details=detail,operation_status=operational,address=addr,latitude=lat,longitude=lon,coordinate_precision=precision,ring_count_claimed=installation_full,reverse_count_claimed=installation_rev,club_partner=partner,review_date=DATE,publication_ready='НЕТ — требует сверки геометрии/сезона/прав',next_action='Проверить текущего оператора, GPS причала/лебёдки, сайт и способ записи'))
# Названия взяты только из реально найденных сайтов и каталогов, а не сгенерированы.
add('Wake Adventure',O('Московская'),'Мытищи / Федоскино','катер', 'https://wakeadventure.ru/','Club','A','Пользовательский маркер центра карты; пирс не подтверждён', 'Найден действующий сайт, приём 2026 не проверен', lat=56.1344,lon=37.546165,precision='Маркер пользователя — не координаты причала')
add('Take Wake Konakovo',O('Тверская'),'Конаково','катер; реверсивная', 'https://takewake.ru/','Club','A','Установка упоминается каталогом WakePulse; деятельность требует проверки', 'Работа текущего сезона не подтверждена',addr='Крутые Берега, 31',installation_rev=1)
add('Wake4You',O('Московская'),'Лыткарино','реверсивная', 'https://welcome.mosreg.ru/stories/wake-board-podmoskovie','Club','A','Волкушинский карьер')
add('Wave Motion',O('Московская'),'Болтино','катер', 'https://wave-motion.ru/','Club','A','Берег Парусной улицы')
add('DolWake',O('Московская'),'Долгопрудный','реверсивная', 'https://welcome.mosreg.ru/stories/wake-board-podmoskovie','Club','A','Котовский залив; 2 реверса согласно путеводителю',installation_rev=2)
add('Горчухино — вейк-установка',O('Московская'),'Горчухино','реверсивная', 'https://welcome.mosreg.ru/stories/wake-board-podmoskovie','Spot','A')
add('Kraskovo Wake Park',O('Московская'),'Коренёво / Красково','реверсивная', 'https://welcome.mosreg.ru/stories/wake-board-podmoskovie','Club','A','Кореневский карьер; две установки отдельно на сверку',installation_rev=2)
add('WakeTime',O('Московская'),'Болтино','катер', 'https://waketime.ru/','Club','A','Ореховая бухта')
add('Wakers Club',O('Московская'),'Красногорск','катер', 'https://wakers.club/','Club','A','Soho Country Club')
add('Istrawake',O('Московская'),'Лопотово','катер', 'http://www.istrawake.ru/','Club','A','Истринское водохранилище')
add('TeoWake',O('Московская'),'Дмитров','реверсивная', 'https://teosports.ru/teowake','Club','A','Инженерный пруд')
add('Высокий полёт — Воздвиженское',O('Московская'),'Серпухов','реверсивная', 'https://welcome.mosreg.ru/stories/wake-board-podmoskovie','Spot','A','Курорт Воздвиженское; существование в 2026 проверить',installation_rev=1)
add('Фристайл Wake Park',O('Московская'),'Дзержинский','кольцевая; реверсивная', 'https://parkfreestyle.ru/','Club','A','Парковый комплекс Фристайл')
add('Moswake',O('Московская'),'Троицкое','катер; реверсивная', 'https://moswake.ru/','Club','A','Пироговское водохранилище',installation_rev=1)
add('Reverse Wake',O('Московская'),'Шуколово','реверсивная', 'https://reversewake.ru/','Club','A','Горнолыжный клуб Л. Тягачёва',installation_rev=1)
add('Jolie Wake Club',O('Московская'),'Мытищи','катер', 'https://joliewakeclub.ru/','Club','A','Прибрежная, 5; несколько катеров')
add('WakeJump',O('Московская'),'Соколовское','катер', 'https://www.wakejump.ru/','Club','A','Истринское водохранилище')
add('Мякинино Вейкпарк',O('Московская'),'Мякинино','кольцевая', 'https://wakeplace.ru/','Club','A','Сведения об установке WakePulse',installation_full=1)
add('WAKEME Дубна',O('Московская'),'Дубна','реверсивная', 'https://www.wakepulse.biz/wakeparks-list','Club','B',installation_rev=1)
add('Акватория Wake Division — Пирогово',O('Московская'),'Пирогово','катер', 'https://wakedivision.ru/','Club','A','Это локация сети, уточнить операторов/точку причала')
add('Акватория Wake Division — Крокус','Москва','Крокус','катер', 'https://wakedivision.ru/','Club','A','Оператор обслуживает несколько акваторий; не сливать споты')
add('Строгино Wake Park','Москва','Строгино','кольцевая; реверсивная', 'https://www.wakepulse.biz/wakeparks-list','Club','B',installation_full=1,installation_rev=2)
add('ВО-Клуб','Москва','Москва','катер / уточнить объект', 'https://wakebase.ru/clubs','Club','C','Историческая спортивная запись; локации уточнить')
add('Sunpark','Санкт-Петербург','Санкт-Петербург','кольцевая; реверсивная', 'https://wakebase.ru/clubs','Club','B','Петербургский спортклуб')
add('Kupchino Wake Park','Санкт-Петербург','Купчино','реверсивная', 'https://kuwake.ru/','Club','A','Статус отдельных линий уточнить',installation_rev=3)
add('Kingwinch — Кронштадт','Санкт-Петербург','Кронштадт','реверсивная', 'https://kingwinch.ru/nashi-parki/','Spot','A','Форт Константин',installation_rev=2)
add('Kingwinch — бассейн','Санкт-Петербург','Санкт-Петербург','бассейн; реверсивная', 'https://www.wakepulse.biz/wakeparks-list','Spot','B','Требует подтверждения конкретного бассейна/записи',installation_rev=2)
add('Humanoid Wake Park',O('Ленинградская'),'пос. имени Свердлова','катер; реверсивная', 'https://humanoidpark.ru/','Club','A')
add('Wake и Вёсла — Вереск',O('Ленинградская'),'Ильичево','реверсивная', 'https://takeoffwake.ru/','Spot','A','Озеро Большое Симагинское',installation_rev=1)
add('Wake и Вёсла — Рощино',O('Ленинградская'),'Рощино','реверсивная', 'https://takeoffwake.ru/','Spot','A','Малая Ладога — локация; проверить причал',installation_rev=1)
add('Wonderwake Park',O('Ленинградская'),'Семиозерье','реверсивная', 'https://wonderwakepark.ru/','Club','A','Озеро Подковка')
add('Kingwinch — Мяглово',O('Ленинградская'),'Мяглово','реверсивная', 'https://kingwinch.ru/nashi-parki/','Spot','A',installation_rev=2)
add('Kingwinch — Золотая Долина',O('Ленинградская'),'Коробицыно','реверсивная', 'https://kingwinch.ru/nashi-parki/','Spot','A','Уточнить геометрию и статус',installation_rev=2)
add('ENSOPARK',O('Архангельская'),'Архангельск','электротяга','https://ensopark.online/','Club','A','Озеро Волохница')
add('Pskov Wake Park',O('Псковская'),'Псков','кольцевая; реверсивная','https://pwp.club/','Club','A','На сайте есть данные о сезоне 2026',installation_full=1,installation_rev=2)
add('Aistovo Wake Park',O('Калининградская'),'Калининград','кольцевая; реверсивная','https://aistovo39.ru/page73069349.html','Club','A','Расценки от 01.10.2026; количество из WakePulse',installation_full=1,installation_rev=2)
add('Awesome Park',O('Калининградская'),'Калининград','электротяга','https://visit-kaliningrad.ru/entertainment/activities/ekstrim/veyk-park-awesome-park/','Club','A','Озеро возле отеля Балтика')
add('Парус 39 / Wake39',O('Калининградская'),'Калининград','катер / кабель уточнить','https://visit-kaliningrad.ru/entertainment/activities/ekstrim/wake-family/','Club','A','Голубые озёра')
add('WAKE48',O('Липецкая'),'Липецк','кольцевая; реверсивная','https://wake48.ru/','Club','A','2 реверса по сайту, кольцо — по WakePulse',installation_full=1,installation_rev=2)
add('Unity',O('Белгородская'),'Белгород','кольцевая; реверсивная','https://belwake.ru/','Club','A','Сезон 2026 опубликован; 1 кольцо + 3 реверса по WakePulse',installation_full=1,installation_rev=3)
add('Wake Bryansk',O('Брянская'),'Брянск','реверсивная','https://wake32.ru/','Club','A','Чемпионат области в июле 2026',installation_rev=1)
add('ВО-Клуб Калуга',O('Калужская'),'Калуга','кольцевая; реверсивная','https://visit-kaluga.ru/catalog/entry/vejk-park-voklub/?language=ru','Club','A','Яченское водохранилище',installation_full=1,installation_rev=1)
add('Обнинский вейк-парк — Белкинские пруды',O('Калужская'),'Обнинск','реверсивная/уточнить','https://kaluga24.tv/news/068319','Spot','C','Указано требование о демонтаже объекта 2025','Закрытие/демонтаж под вопросом; НЕ ПУБЛИКОВАТЬ')
add('Slide Wake Park',O('Тульская'),'Обидимо','реверсивная','https://wpslide.ru/','Club','A','Переезд по другому источнику; уточнить точное место',installation_rev=1)
add('Simple Wake Park',O('Воронежская'),'Воронеж','реверсивная','https://www.simpleboardshop.ru/page/veyk-park','Club','A','Река Усманка')
add('NA_VODNENIE',O('Воронежская'),'Воронеж','реверсивная','https://www.wakepulse.biz/wakepark?id=17','Club','B','Петровская набережная',installation_rev=2)
add('Orel Wake Park',O('Орловская'),'Орёл','кабельная','https://wakepark57.ru/','Club','A','Кабельный парк')
add('РЗН Wake Park',O('Рязанская'),'Рязань','реверсивная','https://www.rznwakepark.ru/','Club','A','Район Борки',installation_rev=1)
add('Позитив',O('Ярославская'),'Ярославль','реверсивная','https://www.wakepulse.biz/wakepark?id=61','Club','B','Московский проспект, 1г',installation_rev=1)
add('Port Wake Park',O('Тверская'),'пос. 1 Мая','кольцевая; реверсивная','https://portwakepark.ru/','Club','A','Константиновский карьер',installation_full=1,installation_rev=2)
add('Озёрный край',O('Тверская'),'Удомля','реверсивная','https://www.wakepulse.biz/wakeparks-list','Club','B',installation_rev=1)
add('Маёвка Wake Park',O('Костромская'),'Кострома','реверсивная','https://wpm44.ru/o-vejk-parke/faq/','Club','A','Уточнить число отдельных реверсов',installation_rev=2)
add('DaWinch',O('Вологодская'),'Вологда / уточнить','реверсивная','https://wakebase.ru/clubs','Club','C','Исторический участник соревнований; другой DaWinch есть в Волгограде — не объединять')
add('Остров — Сыктывкар',R('Коми'),'Сыктывкар','реверсивная','https://t.me/ostrovwakepark','Club','B','Проверить статус после закрытия сезона')
add('ProVoda',R('Татарстан'),'Казань','реверсивная','https://wake-provoda.ru/','Club','A','Озеро Лебяжье, сайт и турпортал Татарстана')
add('WakeKazan',R('Татарстан'),'Казань','катер; кабель','https://www.wakekazan.ru/','Club','A','Торфяная, 83; статус установок уточнить')
add('Wake Almet',R('Татарстан'),'Альметьевск','реверсивная','https://visit-tatarstan.com/places/leisure/?PAGEN_3=2','Club','B')
add('Залив Wake Park',R('Чувашия'),'Чебоксары','реверсивная','https://www.wakepulse.biz/wakepark?id=102','Club','A','Театральная наб., 1',installation_rev=2)
add('Tantrum eXtreme Park',R('Марий Эл'),'Йошкар-Ола','реверсивная','https://wake-tantrum.ru/','Club','A','Река Малая Кокшага; 2 реверса по сайту',installation_rev=2)
add('ЗаАзяково Wake Park',R('Марий Эл'),'д. Азяково','электротяга','https://visit-mariel.ru/routs/sport/veyk-park-zaazyakovo/','Club','A')
add('Mera by Kingwinch',O('Ульяновская'),'Ульяновск','реверсивная','https://kingwinch.ru/nashi-parki/mera-by-kingwinch.html','Club','A')
add('Magnetic Wake Park',O('Самарская'),'Самара','кольцевая; реверсивная','https://wakebase.ru/clubs','Club','B','Спортивный парк; адрес и статус проверить',installation_full=1,installation_rev=1)
add('Wake52',O('Нижегородская'),'Нижний Новгород','реверсивная','https://wake52.ru/','Club','A','Сормовский парк, Юбилейный б-р 31')
add('Город Спорта',O('Нижегородская'),'Дзержинск','кольцевая; реверсивная','https://wsfed52.ru/parks','Club','A','Святое озеро',installation_full=1,installation_rev=1)
add('Bord Sport / Лэйк Парк',O('Пензенская'),'Пенза','кольцевая; реверсивная','https://bordsport.ru/','Club','A','Пруд в Арбеково, соревнования 2026; 1 кольцо и реверс',installation_full=1,installation_rev=1)
add('Спутник — Энигма Сура',O('Пензенская'),'Пенза','бассейн; реверсивная','https://actiongid.com/ru/listing-category/water/wake-revers/','Spot','B','Стадион/бассейн — уточнить спецдисциплину и статус')
add('Ростов Вейк Парк',O('Ростовская'),'Ростов-на-Дону','кольцевая; реверсивная','https://rostovwakepark.ru/','Club','A','Капустина 1/1а; 1 кольцо и 2 реверса по сайту',installation_full=1,installation_rev=2)
add('TORNADO Wake Park',O('Ростовская'),'Новочеркасск','реверсивная','https://actiongid.com/ru/listing-category/water/wake-revers/','Club','B')
add('South Wake Park',K('Краснодарский'),'Новотитаровская / Краснодар','кольцевая; реверсивная','https://vertigosports.ru/projects','Club','A','Кольцо и 2 реверса по WakePulse',installation_full=1,installation_rev=2)
add('Wake Park SnK',K('Краснодарский'),'Маевский','кольцевая; реверсивная','https://fwls.ru/galerea','Club','A','Хутор Маевский, соревнования',installation_full=1,installation_rev=2)
add('Спар-Вейкпарк',R('Адыгея'),'Родниковый / Майкоп','реверсивная','https://yandex.tj/maps/org/spar_veykpark/33526596954/','Club','B','Реверс 2 шт. по отзывам; сверить официально',installation_rev=2)
add('Rostov Wake? — другое название исключено',O('Ростовская'),'','не задано','https://rostovwakepark.ru/','Exclusion','C','Технический дубль для контрольного теста, не импортировать','Не публиковать')
add('Wake Park Белкино',K('Ставропольский'),'Ставрополь','реверсивная','https://actiongid.com/ru/listing-category/water/wake-revers/','Club','B')
add('Gasfort Holiday Park',R('Крым'),'район Гасфорта','кольцевая; реверсивная','https://wakebase.ru/clubs','Club','B','Историческая запись; работа и адрес требуют актуализации',installation_full=1,installation_rev=4)
add('Arena Wake',O('Тюменская'),'Тюмень','реверсивная','https://arenawake.ru/','Club','A','Пруд Лесной')
add('Surgut Wake Park','Ханты-Мансийский автономный округ — Югра','Сургут','реверсивная','https://wakesurgut.ru/','Club','A','Пляж Эдем, Югорский тракт')
add('WAKE Park Екатеринбург',O('Свердловская'),'Екатеринбург','реверсивная','https://wakepark-ekb.ru/','Club','A','Норильская 82')
add('Ramada X Park',O('Свердловская'),'Екатеринбург','кольцевая; реверсивная','https://wakebase.ru/clubs','Club','B','Исторический спортивный парк',installation_full=1,installation_rev=1)
add('Дамба',O('Челябинская'),'Челябинск','кольцевая; реверсивная','https://chel.guide/objects/veyk-park-damba','Club','A','Большой переулок 11, Шершнёвское водохранилище; ЧР 2026',installation_full=1,installation_rev=2)
add('Wake Park Perm',K('Пермский'),'Пермь','реверсивная','https://www.wakepulse.biz/wakepark?id=100','Club','B','Мотовилихинский пруд')
add('Добрянка Wake Park',K('Пермский'),'Добрянка','реверсивная','https://perm.gdeprof.ru/wake-park','Club','B')
add('WODA',O('Кемеровская'),'Новокузнецк','кабельная','https://admnkz.info/news/29102/','Club','A','Власти подтвердили наличие в сезоне 2026')
add('Wakepark Kuzbass',O('Кемеровская'),'Кемерово','электротяга','https://wakekuzbass.booknow.ru/','Club','A','Притомский пр., 70/3')
add('Wake Awake',O('Новосибирская'),'Новосибирск','кольцевая','https://wakeawake.ru/','Club','A','Рядом с Бугринским мостом',installation_full=1)
add('Shark Wake Park',O('Новосибирская'),'Новосибирск','электротяга','https://okolo.city/places/sharkwakepark','Club','B','Озеро Грёз')
add('Bear Wake Park',O('Новосибирская'),'Новосибирск','электротяга','https://www.wakepulse.biz/wakepark?id=122','Club','B','Ягодинская 30/1Б')
add('Wake Park На старте',O('Новосибирская'),'Новосибирск','реверсивная','https://wake.tb.ru/','Club','A')
add('RS Wake Park',K('Красноярский'),'Красноярск','электротяга','https://rswakepark.ru/','Club','A')
add('Емельяновское озеро — вейк площадка',K('Красноярский'),'Емельяново','электротяга','https://www.redyarsk.ru/events/detail.php?id=17161','Spot','B','Чемпионат края 2026, уточнить оператора')
add('Буксир',R('Хакасия'),'Абакан','реверсивная','https://gc.khakassia.travel/razvlecheniya/vejk-park-buksir.html','Club','A','Городской парк культуры и отдыха')
add('Байкал Wake Park',O('Иркутская'),'Шелехов / Иркутск','кольцевая; реверсивная','https://www.wakepulse.biz/wakepark?id=49','Club','B','География уточняется: другой источник Баклаши',installation_full=1,installation_rev=1)
add('Wake Plaza',O('Иркутская'),'Иркутск','электротяга','https://www.wakepulse.biz/wakepark?id=125','Club','B','мкр. Солнечный')
add('ProVoda Благовещенск',O('Амурская'),'Благовещенск','реверсивная','https://provodawake.ru/','Club','A','2-е Владимирские озёра')
add('Kamchatka Wake Park',K('Камчатский'),'Елизово','реверсивная','https://actiongid.com/ru/listing-category/water/wake-revers/','Club','B','Синяя лагуна, проверить локацию')
add('FUNWAKEPARK33',O('Владимирская'),'Владимир / проверить','реверсивная или кольцевая — уточнить','https://wakebase.ru/clubs','Club','B','Запись в спортивном реестре; адрес и тип тяги требуют проверки')
add('DaWinch Wake Park — Волгоград',O('Волгоградская'),'Волгоград','реверсивная','https://actiongid.com/ru/listing-category/water/wake-revers/','Club','B','Каталожная запись: не объединять с DaWinch Вологда')
add('Акватория Сенная курья — Томск',O('Томская'),'Томск','вейкборд — тип тяги уточнить','https://sport-v-tomske.ru/press/news/5106','Spot','B','Место проведения спортивного мероприятия 2025; действующий оператор неизвестен')
add('Онега Пиратес — Петрозаводск',R('Карелия'),'Петрозаводск','реверсивная / уточнить','https://goru.travel/petrozavodsk/places/vodnyj-sport','Club','C','Исторический клуб, в каталоге возможное закрытие','Публикацию запретить до подтверждения работы')
add('Вейк-парк Ямайка',R('Башкортостан'),'Уфа','реверсивная','https://www.wakepulse.biz/wakepark?id=114','Club','B','Прибельская, 3; наличие онлайн-записи не подтверждено',installation_rev=1)
add('Курай Вейк Парк — Банное',R('Башкортостан'),'Абзелиловский район','электротяга / уточнить','https://wakepark-kurai.ru/','Club','A','Банное, набережная 51')
add('WakeParkOmsk',O('Омская'),'Омск','реверсивная; катер','https://afisha-omsk.ru/events/wakeparkomsk/','Club','B','Старозагородная Роща, 10к8',installation_rev=1)
add('Сибирь — вейкпарк',O('Омская'),'Омск','электротяга','https://omskregion.info/news/174167-na_volne_uspexa/','Club','A','Проведение ЧО по вейкборду 11.07.2026; конкретный пруд и установку проверить')
add('WakeParty — остров Русский',K('Приморский'),'Владивосток / остров Русский','катер; вейксерф','https://wakeparty.ru/','Club','A','Сайт публиковал сезон 2026; координаты выхода катера уточнить')
add('Laguna — вейкпарк',K('Хабаровский'),'Хабаровск','электротяга','https://lyc.su/вейкборд-парк-для-новичков-и-професси/','Club','C','Историческая статья: не подтверждена деятельность 2026; нужна сверка')
add('Территория ветра',O('Астраханская'),'Астрахань','реверсивная','https://www.wakepulse.biz/wakepark?id=53','Club','B','Донецкая, 2В',installation_rev=1)
add('Супер Вейк Парк — Астрахань',O('Астраханская'),'Астрахань','катер; вейксерф','https://superwakepark.booknow.ru/','Club','A','Открыта страница внешней записи; подтверждение доступных слотов отдельно')
add('New Style Park',O('Кировская'),'Киров / Сидоровка','электротяга','https://nsp-wake.ru/','Club','A','Портовая улица; число и тип лебедок проверить')
add('HeyWake',O('Саратовская'),'Саратов','катер; вейкборд','https://www.heywake.ru/','Club','A','Катерный клуб; контакт и место выхода проверить')
add('Volga Wake Park',O('Саратовская'),'Саратовский район','реверсивная','https://goru.travel/place/volga-wake-park','Club','B','Турбаза Хуторок, под Гусельским мостом; срок актуальности не подтверждён',installation_rev=1)
add('Вейкпарк68',O('Тамбовская'),'Тамбов','реверсивная / уточнить','https://www.wakepulse.biz/wakepark?id=118','Club','B','Парк Победы; действующий оператор не подтверждён')
add('Акватория лета Завидово',O('Тверская'),'Завидово','кольцевая; реверсивная; катер','https://aqualeto-zavidovo.com/','Spot/Club','A','Открыт сезон 2026, отдельные установки учитывать отдельно',installation_full=1,installation_rev=2)
add('RA Wake Park',O('Нижегородская'),'Нижний Новгород','кольцевая; реверсивная','https://rawakepark.ru/','Club','A','На официальном сайте кольцевая 540 м',installation_full=1)
add('ENSOPARK НН',O('Нижегородская'),'Нижний Новгород','кольцевая; реверсивная','https://ensopark-nn.ru/wakepark','Club','A','Имеет разные линии и обучение; число проверить')
add('Вейк-парк Пирогово',O('Московская'),'Пирогово','реверсивная','https://www.wakepirogovo.ru/','Club','A','На сайте две реверсивные установки Pro H9',installation_rev=2)
# user-facing exclusion, not a club
add('Wakeweekend', 'Москва','', 'исключено','https://wakeweekend.ru/','Organizer','C','Агентство мероприятий — НЕ клуб, не отображать как спот','Не публиковать как Club')
# 1 event figure
add('Водный стадион Дубна',O('Московская'),'Дубна','водные лыжи за катером','https://base.garant.ru/19222579/','Spot','B','Спортивный объект в календаре 2026; не обычный коммерческий клуб')
# validate and merge double observation key; retain exclusions separately
exclusions=[x for x in items if x['entity_kind'] in ('Exclusion','Organizer')]
items=[x for x in items if x['entity_kind'] not in ('Exclusion','Organizer')]
# WakePulse source pool: directory-wide candidates without guessed region/location
wakepulse='Gasfort Holiday Park|SOUTH WAKE PARK|Тяга Вейк Спот|Bannoewake|Connect Wake Park|Drop Park|Easywake|Enso|Ensopark|Flat wake park|FreestyleWakePark|FUNWAKEPARK33|Humanoid|Kingwinch - South Wake Park|Kingwinch - Бассейн|Kingwinch - Всеволжск|Kingwinch - ЗолДол|Kingwinch - Кронштадт|Kingwinch - Мяглово|Kingwinch - Отрадное|KRK Wake Park|LIB Wake Park|M Вейкпарк Мякинино|Magnetic Wake Park|Majic|Mera|NA_VODNENIE|New Style Park|Provoda|Pskov Wake Park|Ra wakepark|Ramada X Park|Reverse Wake|RIDE & VIBE|Roschino Bay|Slide|Sport Station|Sunpark|Take Wake Konakovo|TEOwake|Ters Park|Unity|Wake Bro|Wake park Snk|Wake Train|Wake Winch|WAKE48|Wake4you|Wakehome|WAKEME Дубна|Wakestars|Wakesummer Park|WakeПриют|Wood Wake|Аистово|Акватория Лета Завидово|Байкал|Борд Спорт|Вейк и вёсла - Вереск|Вейк и вёсла - Рощино|Вейк Сапшо|Вилами по воде|Водный ЯРКОпарк|ВоКлуб|Гагарин|Город Спорта|Гринвуд|Дамба|Добрый вейкпарк|Добрянка|Красково Вейк Парк|Купчино вейк|Лето|Луки Парк|Маёвка|ОзёрныйКрай Удомля|Онего Пиратес|Орловский|Остров|Позитив|Порт Вейк Парк|РЗН Вейк Парк|Ростов вейкпарк|СиверВейкПарк|Спар-Вейкпарк|Строгино Wake Park|Сфера экстрима|Территория ветра|Wake Park Jam|Роза Вейк Парк'.split('|')
seen=set()
def norm(s):return ''.join(c for c in unicodedata.normalize('NFKC',s.casefold()) if c.isalnum())
for it in items:seen.add(norm(it['name']))
unresolved=[]
for name in wakepulse:
    if norm(name) in seen:continue
    unresolved.append({'name':name,'region':'НЕ УСТАНОВЛЕН','source_url':'https://www.wakepulse.biz/wakeparks-list','source_kind':'Каталог WakePulse','location_verified':'Нет','next_action':'Найти город и адрес, сверить дубликат с основным реестром, подтвердить работу'})
# territories with disputes as an administrative index, not statement of borders
federations={'Республика Карелия':'laevski07@mail.ru','Республика Крым':'dan-tox@yandex.ru',O('Калининградская'):'shumi39@mail.ru',O('Ленинградская'):'awangard.i.d.b@mail.ru',O('Липецкая'):'Edward-t@mail.ru',O('Московская'):'lawyer@oumet.com',O('Пензенская'):'sergey.larionov.2021@gmail.com',O('Псковская'):'waterskifedpskov@mail.ru',O('Самарская'):'sklimov63@gmail.com',O('Ульяновская'):'964900@mail.ru',O('Ярославская'):'fedyarwaterski@mail.ru',R('Башкортостан'):'fwsrb@yandex.ru','Санкт-Петербург':'fvsspb@mail.ru','Севастополь':'vvlebedev@yandex.ru',O('Челябинская'):'prowake@mail.ru',O('Саратовская'):'elizaveta_tru@mail.ru',K('Алтайский'):'bosler69@mail.ru',O('Тверская'):'portwakepark@yandex.ru',K('Краснодарский'):'kkfwl@inbox.ru',O('Брянская'):'wakebryansk@gmail.com',O('Владимирская'):'mak.orlov@gmail.com',O('Свердловская'):'pimski@mail.ru',R('Татарстан'):'waterskirt@yandex.ru',O('Кировская'):'slavic_terrano@mail.ru',O('Иркутская'):'baikalwakepark@mail.ru',O('Ростовская'):'vertigosports@mail.ru',O('Калужская'):'asata2013@gmail.com',O('Тамбовская'):'wake68@ya.ru',O('Кемеровская'):'wakehousekuzbass@yandex.ru',R('Марий Эл'):'waketantrumyola@gmail.com',O('Ивановская'):'tmihailova@ya.ru',O('Новосибирская'):'sb299@mail.ru',O('Томская'):'fwsr_to@mail.ru',K('Красноярский'):'golovin.arts@mail.ru',O('Рязанская'):'rznwakepark@gmail.com',K('Ставропольский'):'tema.razgon@mail.ru'}
# pass-one search performed manually on sets of regions; not comprehensive
searched='Адыгея|Башкортостан|Бурятия|Дагестан|Кабардино-Балкария|Калмыкия|Карелия|Коми|Марий Эл|Мордовия|Татарстан|Удмуртия|Хакасия|Чувашия'.split('|')
searched=set(R(s) for s in searched)
searched|=set(O(s) for s in 'Амурская|Архангельская|Астраханская|Белгородская|Брянская|Владимирская|Волгоградская|Вологодская|Воронежская|Ивановская|Иркутская|Калининградская|Калужская|Кемеровская|Кировская|Костромская|Курганская|Курская|Ленинградская|Липецкая|Магаданская|Московская|Мурманская|Нижегородская|Новгородская|Новосибирская|Омская|Оренбургская|Орловская|Пензенская|Псковская|Ростовская|Рязанская|Самарская|Саратовская|Сахалинская|Свердловская|Смоленская|Тамбовская|Тверская|Томская|Тульская|Тюменская|Ульяновская|Челябинская|Ярославская'.split('|'))
searched|=set(K(s) for s in 'Камчатский|Краснодарский|Красноярский|Пермский|Приморский|Ставропольский|Хабаровский|Алтайский|Забайкальский'.split('|'))
searched|={'Москва','Санкт-Петербург','Еврейская автономная область','Ханты-Мансийский автономный округ — Югра','Чукотский автономный округ'}
# This only tracks whether a query or catalog source was consulted; not rigorous regional exhaustion.
region_rows=[];tasks=[]
byr=collections.Counter(x['region'] for x in items)
for idx,reg in enumerate(regions,1):
    rlist=[i for i in items if i['region']==reg]
    st='Кандидаты обнаружены; проверка не завершена' if rlist else ('Начальный поиск: объект не подтверждён' if reg in searched else 'Индивидуальный поиск ещё нужен')
    seq=['вейкпарк кольцевая реверсивная','вейксерф катер клуб','воднолыжная база слалом трамплин','бассейн воднолыжная фигурное катание','проверка федерации региональных контактов']
    for typ in seq:
        q=f'{typ} {reg} 2026'
        tasks.append({'region':reg,'query':q,'search_url':'https://yandex.ru/search/?text='+quote(q),'status':'Очередь глубокой проверки','type':typ,'priority':'P1' if rlist else 'P2'})
    region_rows.append({'num':idx,'region':reg,'candidates':len(rlist),'spot_status':st,'search_status':'Общий каталог + выборочный региональный поиск' if reg in searched else 'Общий каталог, прямой поиск впереди','federation_contact_unverified':federations.get(reg,''),'priority':'P1 — проверить найденные' if rlist else 'P2 — расширить источники','query_link':tasks[-5]['search_url'],'boundary_note':'Спорный территориальный статус; картографическое представление согласовать с применимым правом и поставщиком карт' if reg in [R('Крым'),R('Донецкая Народная Республика'),R('Луганская Народная Республика'),O('Запорожская'),O('Херсонская'),'Севастополь'] else ''})
# warning about malformed Republic name for DNPR abbreviation: exact index label matches.
# data exported to json/csv with structured fields
payload={'schema_version':'spotmap-russia-research/1','snapshot_at':DATE,'scope':'Россия / список субъектов по российской административной номенклатуре; административная принадлежность ряда территорий оспаривается','not_production_ready':True,'candidates':items,'unresolved_directory_leads':unresolved,'regions':region_rows,'tasks':tasks,'exclusions':exclusions,'methodology':{'status':'Ни один объект не помечен как опубликованный, пока не проверены точные координаты и работа','sports':'14 официальных воднолыжных дисциплин + вейксерф-лонгборд + вейкфойл; SUP не включать','directory_license':'Не копировать массово фотографии, рейтинги, тексты; перед использованием чужих баз данных проверять лицензии и права','sources':['https://www.wakepulse.biz/wakeparks-list','https://wakebase.ru/clubs','https://waterskifed.ru/regionalfed','https://welcome.mosreg.ru/stories/wake-board-podmoskovie','https://www.cablewakeboard.net/cable-map/']}}
with open(ROOT+'/spotmap_russia_research.json','w',encoding='utf8') as f:json.dump(payload,f,ensure_ascii=False,indent=2)
for file,data in [('spot_candidates.csv',items),('unresolved_catalog.csv',unresolved),('region_audit.csv',region_rows),('search_tasks.csv',tasks)]:
    with open(ROOT+'/'+file,'w',newline='',encoding='utf-8-sig') as f:
        wr=csv.DictWriter(f,fieldnames=list(data[0].keys()));wr.writeheader();wr.writerows(data)
print('regions',len(regions),'curated',len(items),'unresolved',len(unresolved),'tasks',len(tasks),'region_with_leads',len(byr),'grades',dict(collections.Counter(i['evidence_grade'] for i in items)))
print('no candidates regions: ',[r['region'] for r in region_rows if not r['candidates']][:45])
