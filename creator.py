import json, re
from agent import review
from grid import build, SIZE, ACROSS
from llm import ask
from log import get_logger

logger = get_logger(__name__)

def trim(text):
    return " ".join(text.split()[:400])

def extract(cfg, settings, news, attempt):
    articles = "\n\n".join(
        f"[{i}] ({a['topic']}) {a['title']}\n{trim(a['text'])}" for i, a in enumerate(news))
    prompt = f"""Create crossword candidates from these articles only.
Return JSON: {{"candidates": [{{"answer": "WORD", "clue": "...", "article": 0}}]}}
Give 40 candidates across all three topics. Each answer is one word, letters A-Z only,
appearing in its article. Mostly 3-6 letters, a few 7-9.
The clue must be supported by the article and must not contain the answer.
Difficulty by topic (1 very easy, 5 very hard): {json.dumps(settings['difficulty'])}
About {settings['headline_share']:.0%} of answers should appear in a headline.
Writing rules: {json.dumps(settings['rules'])}
Attempt {attempt}.

{articles}"""
    return ask(cfg, "creator", prompt).get("candidates", [])

def add_valid(pool, candidates, news):
    for c in candidates:
        try:
            answer, clue, a = c["answer"].upper(), c["clue"], news[int(c["article"])]
            source_text = f"{a['title']} {trim(a['text'])}".upper()
            if not re.fullmatch(r"[A-Z]{3,9}", answer):
                continue
            if not re.search(rf"\b{answer}\b", source_text):
                continue
            if answer.lower() in re.sub(r"[^a-z]", "", clue.lower()):
                continue
            if len(answer) >= 7 and sum(len(w) >= 7 for w in pool) >= 4:
                continue
            pool.setdefault(answer, {
                "clue": clue, "topic": a["topic"],
                "in_headline": bool(re.search(rf"\b{answer}\b", a["title"].upper())),
                "source": {k: a[k] for k in ("title", "url", "published_date")}})
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            continue

def distance(placed, pool, settings):
    picked = [pool[w] for w, *_ in placed]
    mix = sum(abs(sum(p["topic"] == t for p in picked) - n)
              for t, n in settings["topic_mix"].items())
    return mix + abs(sum(p["in_headline"] for p in picked) - 8 * settings["headline_share"])

def make_puzzle(cfg, settings, news, date, puzzle_id):
    pool = {}

    def choose_grid():
        if len(pool) < 8:
            return None
        grids = [g for s in range(6) if (g := build(list(pool), seconds=5, seed=s))]
        return min(grids, key=lambda g: distance(g[1], pool, settings)) if grids else None

    grid = None
    for attempt in range(3):
        add_valid(pool, extract(cfg, settings, news, attempt), news)
        logger.info("%s: %d candidates", date, len(pool))
        grid = choose_grid()
        if grid:
            break
    if not grid:
        raise RuntimeError(f"No grid for {date} from {len(pool)} candidates")

    log = []
    if settings.get("use_test_clue"):
        grid, log = review(cfg, pool, news, choose_grid)

    cells, placed = grid
    rows = ["".join(cells[(r, c)][0] if (r, c) in cells else "#" for c in range(SIZE))
            for r in range(SIZE)]
    starts = sorted({(r, c) for _, r, c, _ in placed})
    words = [{
        "id": f"{starts.index((r, c)) + 1}{'A' if d == ACROSS else 'D'}",
        "direction": "across" if d == ACROSS else "down",
        "row": r + 1, "col": c + 1, "answer": w,
        "clue": pool[w]["clue"], "topic": pool[w]["topic"], "source": pool[w]["source"]
    } for w, r, c, d in placed]
    return {"puzzle_id": puzzle_id, "news_date": date, "grid": rows,
            "words": words, "agent_log": log}