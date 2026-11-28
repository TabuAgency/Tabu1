#!/usr/bin/env python3
"""Собирает папку site/ — готовый сайт для любого хостинга (без Python и без кабинета).

Внутри: index.html, countries.js, data.json (все анкеты) и media/ (только те фото
и видео, что реально используются). Папку целиком загружаешь на хостинг — и всё.

Обновляется сама при каждом «Сохранить» в кабинете. Вручную:  python3 build.py
"""
import json
import os
import shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(ROOT, "public")
DATA_FILE = os.path.join(ROOT, "data", "profiles.json")
SITE = os.path.join(ROOT, "site")   # готовая папка для хостинга — внутри проекта

PAGE_FILES = ["index.html", "countries.js"]   # admin.html — нет: кабинет только у тебя


def used_media(data):
    """Пути ко всем файлам, на которые ссылаются анкеты и главная."""
    paths = set()
    site = data.get("site") or {}
    for k in ("hero", "aboutImg"):
        if site.get(k):
            paths.add(site[k])
    paths.update(x for x in site.get("atmosphere") or [] if x)
    for p in data.get("profiles") or []:
        if p.get("avatar"):
            paths.add(p["avatar"])
        paths.update(x for x in (p.get("photos") or []) + (p.get("videos") or []) if x)
    # картинки главной по умолчанию (если в настройках ещё не выбраны свои)
    default_dir = os.path.join(PUBLIC, "media", "site")
    if os.path.isdir(default_dir):
        paths.update("media/site/" + n for n in os.listdir(default_dir) if not n.startswith("."))
    return {x for x in paths if x.startswith("media/") and ".." not in x}


def build_site(data=None):
    if data is None:
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
    tmp = SITE + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    for name in PAGE_FILES:
        shutil.copy2(os.path.join(PUBLIC, name), os.path.join(tmp, name))
    with open(os.path.join(tmp, "data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    missing = []
    for rel in sorted(used_media(data)):
        src = os.path.join(PUBLIC, rel)
        if not os.path.isfile(src):
            missing.append(rel)
            continue
        dst = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    open(os.path.join(tmp, ".nojekyll"), "w").close()
    # подменяем старую папку новой одним шагом
    old = SITE + ".old"
    shutil.rmtree(old, ignore_errors=True)
    if os.path.exists(SITE):
        os.rename(SITE, old)
    os.rename(tmp, SITE)
    shutil.rmtree(old, ignore_errors=True)
    return missing


if __name__ == "__main__":
    miss = build_site()
    print("Готово: папка", SITE, "собрана.")
    if miss:
        print("Не найдены файлы:", *miss, sep="\n  ")
