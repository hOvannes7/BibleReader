"""Канон книг: коды, порядок, завет, группа, названия на 6 языках, число глав.

Данные сгенерированы из data/translations/index.json (77 книг: 66 канонических + 11 второканонических).
Файл самостоятельный — приложение не зависит от index.json при старте.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

TESTAMENTS = ("OT", "NT")

GROUP_ORDER = ("pentateuch", "historical", "wisdom", "prophets", "gospels", "acts", "epistles", "revelation")

@dataclass(frozen=True)
class Book:
    id: str
    order: int
    testament: str  # "OT" | "NT"
    group: str
    canonical: bool
    chapters: int
    ru: str
    en: str
    el: str
    am: str
    zh: str
    ar: str = ""
    alt_ru: tuple[str, ...] = ()
    abbr_ru: tuple[str, ...] = ()

    def name(self, lang_code: str) -> str:
        """Название книги на языке текста: язык → ru → id."""
        val = {
            "ru": self.ru, "en": self.en, "el": self.el, "am": self.am, "zh": self.zh,
            "ar": self.ar,
        }.get(lang_code, "")
        return val or self.ru or self.id

    def search_names(self) -> list[str]:
        """Все варианты названий для поиска книги в сайдбаре/навигаторе."""
        seen: list[str] = []
        for n in (self.ru, self.en, self.el, self.am, self.zh, self.ar, *self.alt_ru):
            if n and n not in seen:
                seen.append(n)
        return seen


BOOKS: tuple[Book, ...] = (
    Book(
        id="Gen", order=1, testament="OT", group="pentateuch", canonical=True, chapters=50,
        ru="Бытие", en="Genesis", el="Γένεσις", am="Ծննդոց", zh="创世记", ar="التكوين",
        alt_ru=('Бытие',), abbr_ru=('быт',),
    ),
    Book(
        id="Ex", order=2, testament="OT", group="pentateuch", canonical=True, chapters=40,
        ru="Исход", en="Exodus", el="Ἔξοδος", am="Ելից", zh="出埃及记", ar="الخروج",
        alt_ru=('Исход',), abbr_ru=('исх',),
    ),
    Book(
        id="Lev", order=3, testament="OT", group="pentateuch", canonical=True, chapters=27,
        ru="Левит", en="Leviticus", el="Λευιτικόν", am="Ղեւտական", zh="利未记", ar="اللاويين",
        alt_ru=('Левит',), abbr_ru=('лев',),
    ),
    Book(
        id="Num", order=4, testament="OT", group="pentateuch", canonical=True, chapters=36,
        ru="Числа", en="Numbers", el="Ἀριθμοί", am="Թուոց", zh="民数记", ar="العدد",
        alt_ru=('Числа',), abbr_ru=('чис',),
    ),
    Book(
        id="Deut", order=5, testament="OT", group="pentateuch", canonical=True, chapters=34,
        ru="Второзаконие", en="Deuteronomy", el="Δευτερονόμιον", am="Երկրորդ օրէնք", zh="申命记", ar="التثنية",
        alt_ru=('Второзаконие',), abbr_ru=('втор',),
    ),
    Book(
        id="Nav", order=6, testament="OT", group="historical", canonical=True, chapters=24,
        ru="Иисуса Навина", en="Joshua", el="Ἰησοῦς Ναυῆ", am="Յեսու", zh="约书亚记", ar="يشوع",
        alt_ru=('Иисус Навин',), abbr_ru=('нав',),
    ),
    Book(
        id="Judg", order=7, testament="OT", group="historical", canonical=True, chapters=21,
        ru="Судей Израилевых", en="Judges", el="Κριταί", am="Դատաւորք", zh="士师记", ar="القضاة",
        alt_ru=('Судьи',), abbr_ru=('суд',),
    ),
    Book(
        id="Rth", order=8, testament="OT", group="historical", canonical=True, chapters=4,
        ru="Руфь", en="Ruth", el="Ῥούθ", am="Հռութ", zh="路得记", ar="راعوث",
        alt_ru=(), abbr_ru=('руф',),
    ),
    Book(
        id="1Sam", order=9, testament="OT", group="historical", canonical=True, chapters=31,
        ru="1 Царств", en="1 Samuel", el="Α΄ Βασιλειῶν", am="Ա Թագաւորութիւնք", zh="撒母耳记上", ar="صموئيل الأول",
        alt_ru=('1 Царств',), abbr_ru=('1цар',),
    ),
    Book(
        id="2Sam", order=10, testament="OT", group="historical", canonical=True, chapters=24,
        ru="2 Царств", en="2 Samuel", el="Β΄ Βασιλειῶν", am="Բ Թագաւորութիւնք", zh="撒母耳记下", ar="صموئيل الثاني",
        alt_ru=('2 Царств',), abbr_ru=('2цар',),
    ),
    Book(
        id="1King", order=11, testament="OT", group="historical", canonical=True, chapters=22,
        ru="3 Царств", en="1 Kings", el="Γ΄ Βασιλειῶν", am="Գ Թագաւորութիւնք", zh="列王纪上", ar="الملوك الأول",
        alt_ru=('3 Царств',), abbr_ru=('3цар',),
    ),
    Book(
        id="2King", order=12, testament="OT", group="historical", canonical=True, chapters=25,
        ru="4 Царств", en="2 Kings", el="Δ΄ Βασιλειῶν", am="Դ Թագաւորութիւնք", zh="列王纪下", ar="الملوك الثاني",
        alt_ru=('4 Царств',), abbr_ru=('4цар',),
    ),
    Book(
        id="1Chron", order=13, testament="OT", group="historical", canonical=True, chapters=29,
        ru="1 Паралипоменон", en="1 Chronicles", el="Α΄ Παραλειπομένων", am="Ա Մնացորդաց", zh="历代志上", ar="أخبار الأيام الأول",
        alt_ru=(), abbr_ru=('1пар',),
    ),
    Book(
        id="2Chron", order=14, testament="OT", group="historical", canonical=True, chapters=36,
        ru="2 Паралипоменон", en="2 Chronicles", el="Β΄ Παραλειπομένων", am="Բ Մնացորդաց", zh="历代志下", ar="أخبار الأيام الثاني",
        alt_ru=(), abbr_ru=('2пар',),
    ),
    Book(
        id="Ezr", order=15, testament="OT", group="historical", canonical=True, chapters=10,
        ru="Ездры", en="Ezra", el="Ἔσδρας Α΄", am="Եզրաս", zh="以斯拉记", ar="عزرا",
        alt_ru=('Ездра', '1 Ездры'), abbr_ru=('езд',),
    ),
    Book(
        id="Nehem", order=16, testament="OT", group="historical", canonical=True, chapters=13,
        ru="Неемии", en="Nehemiah", el="Ἔσδρας Β΄", am="Նէեմիա", zh="尼希米记", ar="نحميا",
        alt_ru=('Неемия',), abbr_ru=('неем',),
    ),
    Book(
        id="Est", order=17, testament="OT", group="historical", canonical=True, chapters=10,
        ru="Есфирь", en="Esther", el="Ἐσθήρ", am="Եսթեր", zh="以斯帖记", ar="أستير",
        alt_ru=('Есфири',), abbr_ru=('есф',),
    ),
    Book(
        id="Job", order=18, testament="OT", group="wisdom", canonical=True, chapters=42,
        ru="Иова", en="Job", el="Ἰώβ", am="Յոբ", zh="约伯记", ar="أيوب",
        alt_ru=('Иов',), abbr_ru=('иов',),
    ),
    Book(
        id="Ps", order=19, testament="OT", group="wisdom", canonical=True, chapters=150,
        ru="Псалтирь", en="Psalms", el="Ψαλμοί", am="Սաղմոսարան", zh="诗篇", ar="المزامير",
        alt_ru=('Псaлтирь', 'Псалмы', 'Псалом'), abbr_ru=('пс', 'псал'),
    ),
    Book(
        id="Prov", order=20, testament="OT", group="wisdom", canonical=True, chapters=31,
        ru="Притчи Соломона", en="Proverbs", el="Παροιμίαι", am="Առակաց", zh="箴言", ar="الأمثال",
        alt_ru=('Притчи',), abbr_ru=('притч', 'пр'),
    ),
    Book(
        id="Eccl", order=21, testament="OT", group="wisdom", canonical=True, chapters=12,
        ru="Екклезиаст", en="Ecclesiastes", el="Ἐκκλησιαστής", am="Ժողովող", zh="传道书", ar="الجامعة",
        alt_ru=('Екклесиаст',), abbr_ru=('еккл',),
    ),
    Book(
        id="Song", order=22, testament="OT", group="wisdom", canonical=True, chapters=8,
        ru="Песнь Песней", en="Song of Solomon", el="Ἆσμα Ἀσμάτων", am="Երգ երգոց", zh="雅歌", ar="نشيد الأنشاد",
        alt_ru=('Песнь Песней Соломона',), abbr_ru=('песн',),
    ),
    Book(
        id="Is", order=23, testament="OT", group="prophets", canonical=True, chapters=66,
        ru="Исаии", en="Isaiah", el="Ἠσαΐας", am="Եսայի", zh="以赛亚书", ar="إشعياء",
        alt_ru=('Исаия',), abbr_ru=('ис',),
    ),
    Book(
        id="Jer", order=24, testament="OT", group="prophets", canonical=True, chapters=52,
        ru="Иеремии", en="Jeremiah", el="Ἱερεμίας", am="Երեմիա", zh="耶利米书", ar="إرميا",
        alt_ru=('Иеремия',), abbr_ru=('иер',),
    ),
    Book(
        id="Lam", order=25, testament="OT", group="prophets", canonical=True, chapters=5,
        ru="Плач Иеремии", en="Lamentations", el="Θρῆνοι", am="Ողբ", zh="耶利米哀歌", ar="مراثي إرميا",
        alt_ru=('Плач',), abbr_ru=('плач',),
    ),
    Book(
        id="Ezek", order=26, testament="OT", group="prophets", canonical=True, chapters=48,
        ru="Иезекииля", en="Ezekiel", el="Ἰεζεκιήλ", am="Եզեկիէլ", zh="以西结书", ar="حزقيال",
        alt_ru=('Иезекииль',), abbr_ru=('иез',),
    ),
    Book(
        id="Dan", order=27, testament="OT", group="prophets", canonical=True, chapters=12,
        ru="Даниила", en="Daniel", el="Δανιήλ", am="Դանիէլ", zh="但以理书", ar="دانيال",
        alt_ru=('Даниил',), abbr_ru=('дан',),
    ),
    Book(
        id="Hos", order=28, testament="OT", group="prophets", canonical=True, chapters=14,
        ru="Осии", en="Hosea", el="Ὡσηέ", am="Ովսէէ", zh="何西阿书", ar="هوشع",
        alt_ru=('Осия',), abbr_ru=('ос',),
    ),
    Book(
        id="Joel", order=29, testament="OT", group="prophets", canonical=True, chapters=3,
        ru="Иоиля", en="Joel", el="Ἰωήλ", am="Յովէլ", zh="约珥书", ar="يوئيل",
        alt_ru=('Иоиль',), abbr_ru=('иоил',),
    ),
    Book(
        id="Am", order=30, testament="OT", group="prophets", canonical=True, chapters=9,
        ru="Амоса", en="Amos", el="Ἀμώς", am="Ամովս", zh="阿摩司书", ar="عاموس",
        alt_ru=('Амос',), abbr_ru=('ам',),
    ),
    Book(
        id="Avd", order=31, testament="OT", group="prophets", canonical=True, chapters=1,
        ru="Авдия", en="Obadiah", el="Ἀβδιού", am="Աբդիու", zh="俄巴底亚书", ar="عوبديا",
        alt_ru=('Авдий',), abbr_ru=('авд',),
    ),
    Book(
        id="Jona", order=32, testament="OT", group="prophets", canonical=True, chapters=4,
        ru="Ионы", en="Jonah", el="Ἰωνᾶς", am="Յովնան", zh="约拿书", ar="يونان",
        alt_ru=('Иона',), abbr_ru=('иона',),
    ),
    Book(
        id="Mic", order=33, testament="OT", group="prophets", canonical=True, chapters=7,
        ru="Михея", en="Micah", el="Μιχαίας", am="Միքիա", zh="弥迦书", ar="ميخا",
        alt_ru=('Михей',), abbr_ru=('мих',),
    ),
    Book(
        id="Naum", order=34, testament="OT", group="prophets", canonical=True, chapters=3,
        ru="Наума", en="Nahum", el="Ναούμ", am="Նաւում", zh="那鸿书", ar="ناحوم",
        alt_ru=('Наум',), abbr_ru=('наум',),
    ),
    Book(
        id="Habak", order=35, testament="OT", group="prophets", canonical=True, chapters=3,
        ru="Аввакума", en="Habakkuk", el="Ἀββακούμ", am="Ամբակում", zh="哈巴谷书", ar="حبقوق",
        alt_ru=('Аввакум',), abbr_ru=('авв',),
    ),
    Book(
        id="Sofon", order=36, testament="OT", group="prophets", canonical=True, chapters=3,
        ru="Софонии", en="Zephaniah", el="Σοφονίας", am="Սոփոնիա", zh="西番雅书", ar="صفنيا",
        alt_ru=('Софония',), abbr_ru=('соф',),
    ),
    Book(
        id="Hag", order=37, testament="OT", group="prophets", canonical=True, chapters=2,
        ru="Аггея", en="Haggai", el="Ἀγγαῖος", am="Անգէ", zh="哈该书", ar="حجي",
        alt_ru=('Аггей',), abbr_ru=('агг',),
    ),
    Book(
        id="Zah", order=38, testament="OT", group="prophets", canonical=True, chapters=14,
        ru="Захарии", en="Zechariah", el="Ζαχαρίας", am="Զաքարիա", zh="撒迦利亚书", ar="زكريا",
        alt_ru=('Захария',), abbr_ru=('зах',),
    ),
    Book(
        id="Mal", order=39, testament="OT", group="prophets", canonical=True, chapters=4,
        ru="Малахии", en="Malachi", el="Μαλαχίας", am="Մաղաքիա", zh="玛拉基书", ar="ملاخي",
        alt_ru=('Малахия',), abbr_ru=('мал',),
    ),
    Book(
        id="Mt", order=40, testament="NT", group="gospels", canonical=True, chapters=28,
        ru="От Матфея", en="Matthew", el="Κατὰ Ματθαῖον", am="Մատթէոս", zh="马太福音", ar="متى",
        alt_ru=('Евангелие от Матфея', 'Матфея'), abbr_ru=('мф', 'мат'),
    ),
    Book(
        id="Mk", order=41, testament="NT", group="gospels", canonical=True, chapters=16,
        ru="От Марка", en="Mark", el="Κατὰ Μᾶρκον", am="Մարկոս", zh="马可福音", ar="مرقس",
        alt_ru=('Евангелие от Марка', 'Марка'), abbr_ru=('мк', 'марк'),
    ),
    Book(
        id="Lk", order=42, testament="NT", group="gospels", canonical=True, chapters=24,
        ru="От Луки", en="Luke", el="Κατὰ Λουκᾶν", am="Ղուկաս", zh="路加福音", ar="لوقا",
        alt_ru=('Евангелие от Луки', 'Луки'), abbr_ru=('лк', 'лук'),
    ),
    Book(
        id="Jn", order=43, testament="NT", group="gospels", canonical=True, chapters=21,
        ru="От Иоанна", en="John", el="Κατὰ Ἰωάννην", am="Յովհաննէս", zh="约翰福音", ar="يوحنا",
        alt_ru=('Евангелие от Иоанна', 'Иоанна'), abbr_ru=('ин', 'иоан'),
    ),
    Book(
        id="Act", order=44, testament="NT", group="acts", canonical=True, chapters=28,
        ru="Деяния", en="Acts", el="Πράξεις", am="Գործք", zh="使徒行传", ar="أعمال الرسل",
        alt_ru=('Деяния святых Апостолов', 'Деяния апостолов'), abbr_ru=('деян',),
    ),
    Book(
        id="Rom", order=45, testament="NT", group="epistles", canonical=True, chapters=16,
        ru="К Римлянам", en="Romans", el="Πρὸς Ῥωμαίους", am="Հռոմայեցիս", zh="罗马书", ar="رومية",
        alt_ru=('Римлянам',), abbr_ru=('рим',),
    ),
    Book(
        id="1Cor", order=46, testament="NT", group="epistles", canonical=True, chapters=16,
        ru="1 Коринфянам", en="1 Corinthians", el="Α΄ Κορινθίους", am="Ա Կորնթացիս", zh="哥林多前书", ar="كورنثوس الأولى",
        alt_ru=(), abbr_ru=('1кор',),
    ),
    Book(
        id="2Cor", order=47, testament="NT", group="epistles", canonical=True, chapters=13,
        ru="2 Коринфянам", en="2 Corinthians", el="Β΄ Κορινθίους", am="Բ Կորնթացիս", zh="哥林多后书", ar="كورنثوس الثانية",
        alt_ru=(), abbr_ru=('2кор',),
    ),
    Book(
        id="Gal", order=48, testament="NT", group="epistles", canonical=True, chapters=6,
        ru="К Галатам", en="Galatians", el="Πρὸς Γαλάτας", am="Գաղատացիս", zh="加拉太书", ar="غلاطية",
        alt_ru=('Галатам',), abbr_ru=('гал',),
    ),
    Book(
        id="Eph", order=49, testament="NT", group="epistles", canonical=True, chapters=6,
        ru="К Ефесянам", en="Ephesians", el="Πρὸς Ἐφεσίους", am="Եփեսացիս", zh="以弗所书", ar="أفسس",
        alt_ru=('Ефесянам',), abbr_ru=('еф',),
    ),
    Book(
        id="Phil", order=50, testament="NT", group="epistles", canonical=True, chapters=4,
        ru="К Филиппийцам", en="Philippians", el="Πρὸς Φιλιππησίους", am="Փիլիպպեցիս", zh="腓立比书", ar="فيليبي",
        alt_ru=('Филиппийцам',), abbr_ru=('флп', 'фил'),
    ),
    Book(
        id="Col", order=51, testament="NT", group="epistles", canonical=True, chapters=4,
        ru="К Колоссянам", en="Colossians", el="Πρὸς Κολοσσαεῖς", am="Կողոսացիս", zh="歌罗西书", ar="كولوسي",
        alt_ru=('Колоссянам',), abbr_ru=('кол',),
    ),
    Book(
        id="1Thes", order=52, testament="NT", group="epistles", canonical=True, chapters=5,
        ru="1 Фессалоникийцам", en="1 Thessalonians", el="Α΄ Θεσσαλονικεῖς", am="Ա Թեսաղոնիկեցիս", zh="帖撒罗尼迦前书", ar="تسالونيكي الأولى",
        alt_ru=(), abbr_ru=('1фес',),
    ),
    Book(
        id="2Thes", order=53, testament="NT", group="epistles", canonical=True, chapters=3,
        ru="2 Фессалоникийцам", en="2 Thessalonians", el="Β΄ Θεσσαλονικεῖς", am="Բ Թեսաղոնիկեցիս", zh="帖撒罗尼迦后书", ar="تسالونيكي الثانية",
        alt_ru=(), abbr_ru=('2фес',),
    ),
    Book(
        id="1Tim", order=54, testament="NT", group="epistles", canonical=True, chapters=6,
        ru="1 Тимофею", en="1 Timothy", el="Α΄ Τιμοθέον", am="Ա Տիմոթէոս", zh="提摩太前书", ar="تيموثاوس الأولى",
        alt_ru=(), abbr_ru=('1тим',),
    ),
    Book(
        id="2Tim", order=55, testament="NT", group="epistles", canonical=True, chapters=4,
        ru="2 Тимофею", en="2 Timothy", el="Β΄ Τιμοθέον", am="Բ Տիմոթէոս", zh="提摩太后书", ar="تيموثاوس الثانية",
        alt_ru=(), abbr_ru=('2тим',),
    ),
    Book(
        id="Tit", order=56, testament="NT", group="epistles", canonical=True, chapters=3,
        ru="К Титу", en="Titus", el="Πρὸς Τίτον", am="Տիտոս", zh="提多书", ar="تيطس",
        alt_ru=('Титу',), abbr_ru=('тит',),
    ),
    Book(
        id="Phlm", order=57, testament="NT", group="epistles", canonical=True, chapters=1,
        ru="К Филимону", en="Philemon", el="Πρὸς Φιλήμονα", am="Փիլիմոն", zh="腓利门书", ar="فليمون",
        alt_ru=('Филимону',), abbr_ru=('флм',),
    ),
    Book(
        id="Hebr", order=58, testament="NT", group="epistles", canonical=True, chapters=13,
        ru="К Евреям", en="Hebrews", el="Πρὸς Ἑβραίους", am="Եբրայեցիս", zh="希伯来书", ar="العبرانيين",
        alt_ru=('Евреям',), abbr_ru=('евр',),
    ),
    Book(
        id="Jac", order=59, testament="NT", group="epistles", canonical=True, chapters=5,
        ru="Иакова", en="James", el="Ἰακώβου", am="Յակոբոս", zh="雅各书", ar="يعقوب",
        alt_ru=('Иаков', 'Иакова Соборное послание'), abbr_ru=('иак',),
    ),
    Book(
        id="1Pet", order=60, testament="NT", group="epistles", canonical=True, chapters=5,
        ru="1 Петра", en="1 Peter", el="Α΄ Πέτρου", am="Ա Պետրոս", zh="彼得前书", ar="بطرس الأولى",
        alt_ru=(), abbr_ru=('1пет',),
    ),
    Book(
        id="2Pet", order=61, testament="NT", group="epistles", canonical=True, chapters=3,
        ru="2 Петра", en="2 Peter", el="Β΄ Πέτρου", am="Բ Պետրոս", zh="彼得后书", ar="بطرس الثانية",
        alt_ru=(), abbr_ru=('2пет',),
    ),
    Book(
        id="1Jn", order=62, testament="NT", group="epistles", canonical=True, chapters=5,
        ru="1 Иоанна", en="1 John", el="Α΄ Ἰωάννου", am="Ա Յովհաննէս", zh="约翰一书", ar="يوحنا الأولى",
        alt_ru=(), abbr_ru=('1ин',),
    ),
    Book(
        id="2Jn", order=63, testament="NT", group="epistles", canonical=True, chapters=1,
        ru="2 Иоанна", en="2 John", el="Β΄ Ἰωάννου", am="Բ Յովհաննէս", zh="约翰二书", ar="يوحنا الثانية",
        alt_ru=(), abbr_ru=('2ин',),
    ),
    Book(
        id="3Jn", order=64, testament="NT", group="epistles", canonical=True, chapters=1,
        ru="3 Иоанна", en="3 John", el="Γ΄ Ἰωάννου", am="Գ Յովհաննէս", zh="约翰三书", ar="يوحنا الثالثة",
        alt_ru=(), abbr_ru=('3ин',),
    ),
    Book(
        id="Juda", order=65, testament="NT", group="epistles", canonical=True, chapters=1,
        ru="Иуды", en="Jude", el="Ἰούδα", am="Յուդա", zh="犹大书", ar="يهوذا",
        alt_ru=('Иуда',), abbr_ru=('иуд',),
    ),
    Book(
        id="Apok", order=66, testament="NT", group="revelation", canonical=True, chapters=22,
        ru="Откровение", en="Revelation", el="Ἀποκάλυψις", am="Յայտնութիւն", zh="启示录", ar="رؤيا يوحنا",
        alt_ru=('Откровение Иоанна Богослова', 'Апокалипсис'), abbr_ru=('откр', 'апок'),
    ),
    Book(
        id="2Ezr", order=67, testament="OT", group="historical", canonical=False, chapters=9,
        ru="2 Ездры", en="2 Esdras", el="Ἔσδρας Γ΄", am="Եզրաս Գ", zh="以斯拉续篇上卷", ar="عزرا الثاني",
        alt_ru=(), abbr_ru=(),
    ),
    Book(
        id="Tov", order=68, testament="OT", group="historical", canonical=False, chapters=14,
        ru="Товит", en="Tobit", el="Τωβίτ", am="Տոբիթ", zh="多俾亚传", ar="طوبيا",
        alt_ru=('Товита',), abbr_ru=(),
    ),
    Book(
        id="Judf", order=69, testament="OT", group="historical", canonical=False, chapters=16,
        ru="Иудифь", en="Judith", el="Ἰουδίθ", am="Յուդիթ", zh="友弟德传", ar="يهوديت",
        alt_ru=(), abbr_ru=(),
    ),
    Book(
        id="1Mac", order=70, testament="OT", group="historical", canonical=False, chapters=16,
        ru="1 Маккавейская", en="1 Maccabees", el="Α΄ Μακκαβαίων", am="Ա Մակկաբայից", zh="玛加伯上", ar="المكابيين الأول",
        alt_ru=(), abbr_ru=(),
    ),
    Book(
        id="2Mac", order=71, testament="OT", group="historical", canonical=False, chapters=15,
        ru="2 Маккавейская", en="2 Maccabees", el="Β΄ Μακκαβαίων", am="Բ Մակկաբայից", zh="玛加伯下", ar="المكابيين الثاني",
        alt_ru=(), abbr_ru=(),
    ),
    Book(
        id="3Mac", order=72, testament="OT", group="historical", canonical=False, chapters=7,
        ru="3 Маккавейская", en="3 Maccabees", el="Γ΄ Μακκαβαίων", am="Գ Մակկաբայից", zh="玛加伯三书", ar="المكابيين الثالث",
        alt_ru=(), abbr_ru=(),
    ),
    Book(
        id="3Ezr", order=73, testament="OT", group="historical", canonical=False, chapters=16,
        ru="3 Ездры", en="3 Esdras", el="Ἔσδρας Δ΄", am="Եզրաս Դ", zh="以斯拉续篇下卷", ar="عزرا الثالث",
        alt_ru=(), abbr_ru=(),
    ),
    Book(
        id="Solom", order=74, testament="OT", group="wisdom", canonical=False, chapters=19,
        ru="Премудрость Соломона", en="Wisdom of Solomon", el="Σοφία Σολομῶντος", am="Իմաստութիւն Սողոմոնի", zh="智慧篇", ar="الحكمة",
        alt_ru=('Премудрости Соломона',), abbr_ru=(),
    ),
    Book(
        id="Sir", order=75, testament="OT", group="wisdom", canonical=False, chapters=51,
        ru="Сирах", en="Sirach", el="Σοφία Σειράχ", am="Իմաստութիւն Յիսուսի որդի Սիրաքի", zh="德训篇", ar="سيراخ",
        alt_ru=('Премудрость Иисуса, сына Сирахова', 'Сираха'), abbr_ru=(),
    ),
    Book(
        id="Bar", order=76, testament="OT", group="prophets", canonical=False, chapters=5,
        ru="Варуха", en="Baruch", el="Βαρούχ", am="Բարուք", zh="巴路克", ar="باروخ",
        alt_ru=('Варух',), abbr_ru=(),
    ),
    Book(
        id="pJer", order=77, testament="OT", group="prophets", canonical=False, chapters=1,
        ru="Послание Иеремии", en="Letter of Jeremiah", el="Ἐπιστολὴ Ἱερεμίου", am="Թուղթ Երեմիայի", zh="耶肋米亚书信", ar="رسالة إرميا",
        alt_ru=(), abbr_ru=(),
    ),
)

CANON: tuple[Book, ...] = tuple(b for b in BOOKS if b.canonical)
TOTAL_CANON_CHAPTERS: int = sum(b.chapters for b in CANON)

BOOK_INDEX: dict[str, int] = {b.id: i for i, b in enumerate(BOOKS)}
CANON_INDEX: dict[str, int] = {b.id: i for i, b in enumerate(CANON)}


def books_for_testament(testament: str) -> list[int]:
    """Индексы книг завета в порядке канона (включая второканонические)."""
    return [i for i, b in enumerate(BOOKS) if b.testament == testament]


def grouped_books(testament: str) -> list[tuple[str, list[int]]]:
    """Книги завета, сгруппированные по разделам в порядке канона.

    Второканонические книги Ветхого Завета идут отдельным разделом «deutero»
    в конце ветхозаветного списка."""
    out: list[tuple[str, list[int]]] = []
    for i in books_for_testament(testament):
        b = BOOKS[i]
        g = b.group if b.canonical else "deutero"
        if out and out[-1][0] == g:
            out[-1][1].append(i)
        else:
            out.append((g, [i]))
    return out
