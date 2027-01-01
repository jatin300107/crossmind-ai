import json, re
from concurrent.futures import ThreadPoolExecutor
from creator import trim
from llm import ask
from log import get_logger

logger = get_logger(__name__)

PERSONAS = {"sports_fan": ("sports", 3), "entertainment_fan": ("entertainment", 4),
            "current_affairs_fan": ("current_affairs", 6)}

def cells(w):
    dr, dc = (0, 1) if w["direction"] == "across" else (1, 0)
    return [(w["row"] + dr * i, w["col"] + dc * i) for i in range(len(w["answer"]))]

def play(cfg, puzzle, news, persona, run=0, blind=False):
    interest, limit = PERSONAS[persona]
    reading = "" if blind else "\n".join(
        f"{a['title']}\n{trim(a['text'])}" if a["topic"] == interest else a["title"]
        for a in news)
    letters, solved, tried, wrong = {}, set(), {}, {}
    attempts, streak = [], 0
    while streak < limit and len(solved) < 8:
        open_words = {}
        for w in puzzle["words"]:
            pattern = "".join(letters.get(p, "_") for p in cells(w))
            if w["id"] not in solved and tried.get(w["id"]) != pattern:
                open_words[w["id"]] = {"length": len(pattern), "pattern": pattern,
                                       "clue": w["clue"], "wrong": wrong.get(w["id"], [])}
        if not open_words:
            break
        prompt = f"""You are a {persona.replace('_', ' ')} solving a crossword.
Use only the reading below and hints in the clues. If you do not know, return an empty guess.
Pick the ONE open word you are most sure of.
Return JSON: {{"word": "1A", "guess": "ANSWER"}}

Reading:
{reading}

Open words:
{json.dumps(open_words)}"""
        reply = ask(cfg, "player", prompt, run)
        word = reply.get("word")
        guess = re.sub(r"[^A-Z]", "", str(reply.get("guess", "")).upper())
        if word not in open_words:
            word, guess = next(iter(open_words)), ""
        entry = next(w for w in puzzle["words"] if w["id"] == word)
        attempts.append({"word": word, "guess": guess})
        tried[word] = open_words[word]["pattern"]
        if guess == entry["answer"]:
            solved.add(word)
            streak = 0
            letters.update(zip(cells(entry), entry["answer"]))
        else:
            streak += 1
            wrong.setdefault(word, []).append(guess)
    logger.info("%s solved %d on %s", persona, len(solved), puzzle["news_date"])
    return {"persona": persona, "attempts": attempts,
            "gave_up": streak >= limit, "words_solved": len(solved)}

def play_all(cfg, puzzle, news, run=0):
    with ThreadPoolExecutor(3) as pool:
        return list(pool.map(lambda p: play(cfg, puzzle, news, p, run), PERSONAS))