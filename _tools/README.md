# Инструменты Марии для контента

Папка `_tools` не публикуется на сайте (папки с `_` GitHub Pages не показывает).
Здесь лежит всё, что мы уже отладили, чтобы не писать монтаж заново в каждом чате.

## Как подключить в новом чате (для Claude)

```
git clone --depth 1 https://github.com/mariapantazeva/mariapantazeva.github.io /home/claude/mariapantazeva.github.io
pip install --break-system-packages faster-whisper opencv-python-headless pillow reportlab
cd /home/claude/mariapantazeva.github.io/_tools
```

## Ролик или сторис: одна команда

```
python3 reel.py ВХОД.mp4 ВЫХОД.mp4 --music --sparkles --hook "БЫК ИЛИ СОБАКА?|2027 ТЕБЯ ПРОВЕРИТ" --fix "новому=К НОВОМУ;27=2027"
```

- без `--music` и `--sparkles` получится чистый ролик: нарезка пауз, субтитры на плашке, звук;
- `--hook` даёт плашку-хук на первые 2,5 секунды, строки разделяются `|`;
- `--fix` исправляет ошибки распознавания в субтитрах.

Рядом появится `ВЫХОД_check.jpg`. Это единственная картинка, которую надо посмотреть перед отправкой.

## Проверка любого ролика

```
python3 proverka.py ролик.mp4
```

## Подарки «Твои месяцы 2027»

```
cd podarok && python3 gen.py            # все 12 знаков в podarok/out/
cd podarok && python3 gen.py Petuh      # один знак
```

Тексты: `podarok/data.py` (месяцы), `podarok/year.py` (страница про год), `podarok/horse_data.py` (Лошадь).
Готовые PDF лежат на сайте: `mariapantazeva.github.io/podarok/<znak>.pdf`
(krysa, byk, tigr, krolik, drakon, zmeya, loshad, koza, obezyana, petuh, sobaka, svinya).

## Чек-лист перед отправкой ролика (смотреть на листе проверки)

1. Первый кадр: глаза открыты, лицо не кривое. Начало с улыбкой в камеру не режем.
2. Последний кадр: глаза открыты. Последнее слово слышно целиком.
3. Плашка ни в одном кадре не касается лица и подбородка.
4. Громкость около −14 LUFS.
5. Длина 30–35 секунд, максимум 45.
6. Стоковых вставок минимум: Мария в кадре важнее красивых чужих кадров.
7. Музыка взрослая (лаунж), темп под её речь, затихает до последнего слова.
