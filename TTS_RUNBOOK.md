# VoxCPM2 TTS Runbook

## Базовая Команда

Запускать из корня проекта:

```powershell
cd D:\ai_podcast_bot
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\test.wav --limit-chars 120 --steps 10 --max-len 240 --local-files-only
```

Где:

- `test.txt` - входной UTF-8 файл с русским текстом.
- `--output outputs\test.wav` - куда сохранить аудио.
- `--local-files-only` - не скачивать модель заново, использовать уже скачанный Hugging Face cache.

## Рекомендуемый Старт

Быстрый тест качества:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\quick.wav --limit-chars 80 --steps 6 --max-len 160 --local-files-only
```

Более качественный тест:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\better.wav --limit-chars 120 --steps 10 --max-len 240 --local-files-only
```

Длиннее, но медленнее:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\longer.wav --limit-chars 250 --steps 10 --max-len 500 --local-files-only
```

## Параметры

### `input`

Путь к `.txt` файлу.

Пример:

```powershell
test.txt
```

Можно указать файл в подпапке:

```powershell
texts\news.txt
```

### `--output`

Путь, куда сохранить `.wav`.

Пример:

```powershell
--output outputs\voice_test.wav
```

Если не указать, файл сохранится в `outputs\<имя txt-файла>.wav`.

### `--limit-chars`

Сколько первых символов из `.txt` озвучивать.

Примеры:

```powershell
--limit-chars 80
--limit-chars 120
--limit-chars 300
```

Рекомендации для CPU:

- `40-80` - быстрый тест, понять голос и нет ли шума.
- `100-150` - нормальный тест качества.
- `250-500` - уже заметно дольше.
- `0` - без ограничения, может быть очень долго.

### `--steps`

Количество diffusion/inference шагов. Главный параметр качества и скорости.

Примеры:

```powershell
--steps 6
--steps 10
--steps 16
```

Рекомендации:

- `2` - только техническая проверка, качество плохое.
- `6` - быстрый CPU-тест, уже можно оценивать разборчивость.
- `10` - базовый режим качества.
- `16` - можно пробовать для качества, но будет медленно.

Практический диапазон: `6-16`.

### `--max-len`

Максимальная длина генерации в токенах модели. Ограничивает, сколько аудио модель может сгенерировать.

Примеры:

```powershell
--max-len 160
--max-len 240
--max-len 500
```

Рекомендации:

- `120-180` - короткая фраза.
- `200-300` - небольшой абзац.
- `500+` - дольше, подходит для более длинного текста.

Если `max-len` слишком маленький, аудио может оборваться. Если слишком большой, CPU может долго считать.

### `--cfg`

Guidance scale. Влияет на то, насколько модель следует условию/тексту.

Примеры:

```powershell
--cfg 1.5
--cfg 2.0
--cfg 2.5
```

Рекомендации:

- `1.5` - мягче, иногда естественнее.
- `2.0` - дефолт, хороший старт.
- `2.5` - может быть выразительнее, но иногда менее стабильно.

Практический диапазон: `1.5-2.5`.

### `--dtype`

Тип вычислений модели.

Примеры:

```powershell
--dtype float32
--dtype bfloat16
```

Для текущего CPU-сетапа использовать:

```powershell
--dtype float32
```

`float32` звучит приятнее и менее электронно. Он уже стоит по умолчанию в `.env`, поэтому обычно этот флаг можно не указывать.

`bfloat16` может звучать шумнее на CPU, поэтому для качества не рекомендуется.

### `--normalize`

Включает встроенную нормализацию текста VoxCPM.

Пример:

```powershell
--normalize
```

Полезно, если в тексте есть:

- даты
- числа
- сокращения
- английские вставки

Если обычный русский текст уже хорошо читается, можно не включать.

### `--local-files-only`

Запрещает скачивание с Hugging Face и использует только локальный кеш модели.

Пример:

```powershell
--local-files-only
```

После первого успешного скачивания модели этот флаг лучше указывать всегда.

### `--reference-audio`

Путь к аудио с голосом, который VoxCPM2 должен использовать как референс.

Пример:

```powershell
--reference-audio data\voices\main_voice.wav
```

Для бота будет один заранее выбранный голос, поэтому основной вариант - прописать его в `.env`:

```dotenv
VOXCPM_REFERENCE_AUDIO_PATH=data\voices\main_voice.wav
```

После этого флаг `--reference-audio` указывать не нужно: TTS будет брать голос из `.env`.

Важно:

- это не обучение модели и не сохранение эмбеддинга;
- мы просто храним reference audio и передаём его VoxCPM2 при каждой генерации;
- лучше использовать чистую запись одного голоса без музыки и фонового шума;
- WAV надёжнее всего;
- MP3/FLAC/OGG могут сработать, потому что VoxCPM2 читает аудио через `librosa`, но если формат не откроется, лучше конвертировать в WAV.

## Что Крутить

Если звук шумный:

```powershell
--dtype float32 --steps 10
```

Если голос слишком электронный:

```powershell
--dtype float32 --cfg 1.5 --steps 10
```

Если нужно проверить выбранный голос:

```powershell
--reference-audio data\voices\main_voice.wav --dtype float32 --steps 10
```

Если генерация слишком медленная:

```powershell
--limit-chars 80 --steps 6 --max-len 160
```

Если аудио обрывается:

```powershell
--max-len 300
```

Если качество слабое:

```powershell
--steps 10
```

или:

```powershell
--steps 16
```

## Примеры Экспериментов

Сравнение `cfg`:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\cfg_15.wav --limit-chars 120 --steps 10 --max-len 240 --cfg 1.5 --local-files-only
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\cfg_20.wav --limit-chars 120 --steps 10 --max-len 240 --cfg 2.0 --local-files-only
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\cfg_25.wav --limit-chars 120 --steps 10 --max-len 240 --cfg 2.5 --local-files-only
```

Сравнение шагов:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\steps_6.wav --limit-chars 120 --steps 6 --max-len 240 --local-files-only
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\steps_10.wav --limit-chars 120 --steps 10 --max-len 240 --local-files-only
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\steps_16.wav --limit-chars 120 --steps 16 --max-len 240 --local-files-only
```

Проверка нормализации:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\normalize_off.wav --limit-chars 120 --steps 10 --max-len 240 --local-files-only
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\normalize_on.wav --limit-chars 120 --steps 10 --max-len 240 --normalize --local-files-only
```

Проверка выбранного голоса:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\voice_ref.wav --limit-chars 120 --steps 10 --max-len 240 --reference-audio data\voices\main_voice.wav --local-files-only
```

## Текущий Лучший Базовый Пресет

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\best_base.wav --limit-chars 120 --steps 10 --max-len 240 --cfg 2.0 --local-files-only
```

Ожидаемо медленно на CPU, но разборчиво. Для текущей машины `float32` используется по умолчанию.
