"""Собирает папку posty/obrazcy из скачанных лент каналов-образцов.

usage: python3 -I scripts/build_library.py <папка с лентами: *.jsonl, *.meta.json, chistyakov_tgstat.txt, yt/*.vtt> <posty/>
Тексты чужих постов уходят в posty/obrazcy/ (в git не попадают); цифры и неймдропы — в posty/cifry.md, posty/neymdropy.md.
"""
import collections
import datetime as dt
import json
import pathlib
import re
import statistics
import sys

SRC, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
OB = OUT / "obrazcy"
(OB / "arhiv").mkdir(parents=True, exist_ok=True)

NAMES = {
    "ty_postroil": "«Ты построил»", "raingvala": "Артём (@raingvala)", "sadekovsasha": "Саша Садеков",
    "denisytshortss": "Денис (YouTube X)", "gavrilovblog": "Никита Гаврилов", "martinesyoutube": "Мартинес",
    "canal_bezpravil": "Марьяна Лиходей", "loginoff_ivan": "Иван Логинов", "autogenerator_reels": "Денис, контент-завод",
    "Nikita_raykov": "Никита Райков", "artamonov_proreels": "Кирилл Артамонов", "sashakomovich": "Саша Комович",
    "try_cgi": "Try CGI", "chistyakov": "Тимофей Чистяков (архивный канал, 20 постов с TGStat)",
}
MAIN = ["ty_postroil", "chistyakov", "try_cgi", "raingvala"]  # на них опирались посты
BRANDS = ["ChatGPT", "GPT", "Claude", "Midjourney", "Sora", "Veo", "VEO", "Kling", "Runway", "Suno", "ElevenLabs", "HeyGen",
          "Higgsfield", "Nano Banana", "Gemini", "Grok", "DeepSeek", "CapCut", "Premiere", "After Effects", "Blender",
          "Unreal", "YouTube", "Shorts", "TikTok", "Reels", "Instagram", "VK", "RuTube", "Дзен", "MAX", "Telegram",
          "MrBeast", "Маск", "Дуров", "Дудь", "OpenAI", "Anthropic", "Google", "Apple", "Netflix", "Сбер", "Яндекс",
          "Wildberries", "Ozon", "Тинькофф", "Т-Банк", "Нетология", "Skillbox", "GetCourse", "Notion", "Cursor"]
CTA = {  # ярлык → регулярка по тексту в нижнем регистре; границы слов, чтобы «бот» не ловил «работу»
    "🔥": r"🔥", "ставь": r"\bставь", "пиши в коммент": r"\bпиш\w* .{0,20}коммент", "бот": r"\bбот", "бесплатно": r"\bбесплатн",
    "гайд": r"\bгайд", "урок": r"\bурок", "эфир": r"\bэфир", "места": r"\bмест[ао]?\b", "ученик": r"\bученик",
    "кейс": r"\bкейс", "₽": r"₽|\bруб", "$": r"\$", "реклама": r"\bреклам", "сохрани": r"\bсохран", "опрос": r"\bопрос",
    "розыгрыш": r"\bрозыгр"}


def views(v):
    if not v:
        return 0
    v = str(v).replace(",", ".").strip()
    m = {"K": 1e3, "k": 1e3, "M": 1e6, "m": 1e6}
    return int(float(v[:-1]) * m[v[-1]]) if v[-1] in m else int(float(v))


def load(h):
    if h == "chistyakov":
        raw = json.loads(json.loads((SRC / "chistyakov_tgstat.txt").read_text().split("\n\n(captured at")[0]))
        out = []
        for i, block in enumerate(raw):
            lines = block.strip().split("\n")
            nums = []
            while lines and re.fullmatch(r"[\d.,]+[kKmM]?|\s*", lines[-1]):
                if lines[-1].strip():
                    nums.insert(0, lines[-1].strip())
                lines.pop()
            date = dt.datetime.strptime(lines[2].strip() + " 2026", "%d %b, %H:%M %Y")
            out.append({"id": len(raw) - i, "date": date.isoformat(), "views": nums[0] if nums else None,
                        "text": "\n".join(lines[4:]).strip(), "media": [], "reactions": []})
        return sorted(out, key=lambda p: p["date"]), {"title": "Тимофей Чистяков", "description": "", "counters": []}
    posts = [json.loads(l) for l in (SRC / f"{h}.jsonl").open()]
    posts = [p for p in posts if p["date"] and (p["text"] or p["media"]) and p["views"]]
    return posts, json.loads((SRC / f"{h}.meta.json").read_text())


def med(ps):
    return int(statistics.median([views(p["views"]) for p in ps])) if ps else None


def month(ps, y, m):
    return [p for p in ps if p["date"].startswith(f"{y}-{m:02d}")]


def fmt(p):
    reac = " ".join(f"{r[0]}{r[1]}" if isinstance(r, list) else str(r) for r in p.get("reactions") or [])
    media = ", ".join(p["media"]) or "без медиа"
    head = f"### #{p['id']} · {p['date'][:10]} · {views(p['views']):,} просмотров · {media}".replace(",", " ")
    return head + (f" · реакции: {reac}" if reac else "") + "\n\n" + (p["text"] or "_(только медиа)_") + "\n"


handles = MAIN + sorted(p.stem for p in SRC.glob("*.jsonl") if p.stem not in MAIN)
rows, drops = [], {}
for h in handles:
    ps, meta = load(h)
    dates = [dt.datetime.fromisoformat(p["date"]) for p in ps]
    span = max((max(dates) - min(dates)).days, 1)
    vs = [views(p["views"]) for p in ps]
    subs = next((c[0] for c in meta.get("counters", []) if c[1] == "subscribers"), "44.7K (TGStat)")
    lens = [len(p["text"]) for p in ps]
    media = collections.Counter(m for p in ps for m in p["media"])
    text = "\n".join(p["text"] for p in ps)
    cta = {k: sum(bool(re.search(rx, p["text"].lower())) for p in ps) for k, rx in CTA.items()}
    jan = med(month(ps, 2026, 1)) or med(month(ps, 2025, 12))
    last = med([p for p in ps if dt.datetime.fromisoformat(p["date"]) > max(dates) - dt.timedelta(days=30)])
    rows.append((h, subs, len(ps), f"{min(dates):%d.%m.%Y}–{max(dates):%d.%m.%Y}", round(len(ps) / span, 2), jan, last,
                 max(vs), int(statistics.median(lens)), round(100 * sum(1 for p in ps if p["media"]) / len(ps)) if h != "chistyakov" else "—",
                 ", ".join(f"{k} {v}" for k, v in sorted(cta.items(), key=lambda kv: -kv[1])[:6] if v)))
    ats = collections.Counter(a for a in re.findall(r"@([A-Za-z]\w{3,})", text) if a.lower() != h.lower())
    brands = {b: len(re.findall(rf"(?<![\w]){re.escape(b)}", text)) for b in BRANDS}
    nums = re.findall(r"[^\n]{0,40}\b\d[\d  .,]*\s?(?:млн|миллион\w*|тыс\w*|000|\$|₽|руб\w*|просмотр\w*)[^\n]{0,30}", text)
    drops[h] = (ats.most_common(12), sorted(((b, n) for b, n in brands.items() if n), key=lambda x: -x[1])[:15], list(dict.fromkeys(n.strip() for n in nums)))

    top = sorted(ps, key=lambda p: -views(p["views"]))[:15]
    lastp = ps[-10:]
    body = [f"# {NAMES.get(h, h)} — @{h}" if h != "chistyakov" else f"# {NAMES[h]}",
            "", f"Название: {meta.get('title', '')}", "", "Описание канала:", "", "> " + (meta.get("description") or "—").replace("\n", "\n> "),
            "", f"Подписчиков: {subs} · постов в выборке: {len(ps)} ({min(dates):%d.%m.%Y}–{max(dates):%d.%m.%Y}) · "
            f"медиана просмотров: {int(statistics.median(vs))} · средняя длина текста: {int(statistics.median(lens))} знаков",
            "", "Медиа: " + (", ".join(f"{k} {v}" for k, v in media.most_common()) or "—"),
            "", "Все посты целиком — `arhiv/" + h + ".md`.", "", "## 15 самых просмотренных постов", ""]
    body += [fmt(p) for p in top] + ["## 10 последних постов", ""] + [fmt(p) for p in lastp]
    (OB / f"{h}.md").write_text("\n".join(body))
    (OB / "arhiv" / f"{h}.md").write_text(f"# {NAMES.get(h, h)} — все посты ({len(ps)})\n\n" + "\n".join(fmt(p) for p in ps))

vtt = SRC / "yt" / "-G77liwMOHc.ru.vtt"
if vtt.exists():
    seen, out = set(), []
    for l in vtt.read_text().splitlines():
        l = re.sub(r"<[^>]+>", "", l).strip()
        if not l or "-->" in l or l.startswith(("WEBVTT", "Kind:", "Language:")) or l in seen:
            continue
        seen.add(l); out.append(l)
    (OB / "try_cgi-youtube-G77liwMOHc.md").write_text(
        "# Try CGI — YouTube https://www.youtube.com/watch?v=-G77liwMOHc (автосубтитры, без медиа)\n\n" + " ".join(out) + "\n")

hdr = ("| Канал | Подп. | Постов | Период | В день | Медиана просм., янв 2026 | Медиана, последние 30 дней | Макс. | Длина текста (медиана) | С медиа, % | Слова-призывы: в скольких постах |\n"
       "|---|---|---|---|---|---|---|---|---|---|---|\n")
(OUT / "cifry.md").write_text(
    "# Цифры каналов-образцов\n\nПосчитано скриптом `scripts/build_library.py` по скачанным лентам (замер 1.12.2026, Try CGI — 3.12). "
    "Чистяков — только 20 последних постов архивного канала (TGStat без входа больше не даёт). "
    "Жирным — каналы, на которые опирались наши посты.\n\n" + hdr +
    "\n".join("| " + " | ".join([f"**{NAMES.get(r[0], r[0])}**" if r[0] in MAIN else NAMES.get(r[0], r[0])] +
                                [str(x if x is not None else "—") for x in r[1:]]) + " |" for r in rows) + "\n")
nd = ["# Неймдропы каналов-образцов", "",
      "Кого и что называют в постах, чтобы занять чужой вес: @-ники (свои каналы, боты, коллеги), бренды и сервисы, "
      "фразы с крупными цифрами. Посчитано скриптом по всем постам выборки; число — сколько раз встречается.", ""]
for h in handles:
    ats, brands, nums = drops[h]
    nd += [f"## {NAMES.get(h, h)}", "",
           "**@-ники:** " + (", ".join(f"@{a} {n}" for a, n in ats) or "—"), "",
           "**Бренды и сервисы:** " + (", ".join(f"{b} {n}" for b, n in brands) or "—"), "",
           f"**Цифры в тексте** (всего {len(nums)} фраз; первые 12):", ""]
    nd += [f"- {n.strip()}" for n in nums[:12]] + [""]
(OUT / "neymdropy.md").write_text("\n".join(nd))
print("ok", len(handles))
