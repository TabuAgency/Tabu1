ЗАПУСК
  python3 server.py
  Сайт:    http://localhost:8765/
  Кабинет: http://localhost:8765/admin.html

ПАРОЛЬ от кабинета — в файле config.json ("admin_password"). Поменяй на свой и перезапусти сервер.

ГДЕ ЧТО ЛЕЖИТ
  data/profiles.json   — все тексты и профили (меняется из кабинета)
  public/media/uploads — загруженные фото и видео
  public/index.html    — сам сайт
  public/admin.html    — личный кабинет
  config.json, data/   — из браузера недоступны

РЕЗЕРВНАЯ КОПИЯ: достаточно копировать папки data/ и public/media/.

ПУБЛИКАЦИЯ НА GITHUB PAGES
  Первый раз:
    1. Зарегистрируйся на github.com.
    2. Установи GitHub Desktop (desktop.github.com) и войди в свой аккаунт.
    3. File → Add Local Repository → выбери папку TABU → «create a repository».
       Name: tabu → Create Repository.
    4. Publish repository → сними галочку «Keep this code private» → Publish.
    5. На github.com открой репозиторий → Settings → Pages →
       Source: «GitHub Actions».
    6. Через 1–2 минуты сайт откроется по адресу https://ТВОЙ-НИК.github.io/tabu/

  Каждый раз после правок в кабинете:
    GitHub Desktop → внизу слева напиши, что поменял → «Commit to main» → «Push origin».
    Через 1–2 минуты изменения на сайте.

  config.json (пароль) на GitHub не попадает — он в .gitignore.
  Кабинет (admin.html) на GitHub Pages не выкладывается, он работает только у тебя на компьютере.

==============================================================
ГОТОВАЯ ПАПКА ДЛЯ ЛЮБОГО ХОСТИНГА — tabu2/site
==============================================================
В папке tabu2/site лежит готовый сайт на чистом HTML: index.html, countries.js,
data.json (все анкеты) и media/ (фото и видео). Python и кабинет там не нужны,
пароля внутри нет.

• Папка обновляется САМА при каждом «Сохранить» в кабинете.
• Вручную пересобрать:  python3 build.py

Как выложить: загрузи СОДЕРЖИМОЕ папки site на любой хостинг —
  - Netlify: app.netlify.com/drop → перетащи папку site;
  - обычный хостинг: через FTP / файловый менеджер в public_html;
  - Cloudflare Pages, Vercel и т.п. — тоже подходит.
После правок в кабинете загружай папку заново.
