import json, re
from llm import ask
from log import get_logger

logger = get_logger(__name__)

MAX_TURNS = 6

def clean(text):
    return re.sub(r"[^A-Z]", "", str(text).upper())

def excerpt(news, url):
    article = next(a for a in news if a["url"] == url)
    return " ".join(article["text"].split()[:400])

def test_clue(cfg, words, pool, news):
    """Tool: can each clue be solved without the news, and with its article?"""
    results = {w: {} for w in words}
    for mode in ("without_news", "with_article"):
        items = []
        for i, w in enumerate(words):
            item = {"n": str(i), "clue": pool[w]["clue"], "length": len(w)}
            if mode == "with_article":
                item["article"] = excerpt(news, pool[w]["source"]["url"])
            items.append(item)
        prompt = f"""Solve each crossword clue on its own. Guess "" if you do not know.
Return JSON: {{"guesses": {{"0": "ANSWER"}}}}
{json.dumps(items)}"""
        guesses = ask(cfg, "player", prompt).get("guesses", {})
        for i, w in enumerate(words):
            guess = clean(guesses.get(str(i), ""))
            results[w][mode] = {"guess": guess, "solved": guess == w}
    return results

def review(cfg, pool, news, choose_grid):
    grid = choose_grid()
    tests, log = {}, []
    for turn in range(MAX_TURNS):
        words = [w for w, *_ in grid[1]]
        state = [{"answer": w, "topic": pool[w]["topic"], "clue": pool[w]["clue"],
                  "article": excerpt(news, pool[w]["source"]["url"]),
                  "test": tests.get((w, pool[w]["clue"]), "not tested")} for w in words]
        prompt = f"""You are finishing a news crossword. A good clue cannot be solved
without the news but can be solved with its article.
Turns left including this one: {MAX_TURNS - turn}
Words: {json.dumps(state)}
Choose ONE action and return JSON:
{{"action": "test_clue", "words": ["..."], "reason": "..."}}
{{"action": "edit", "rewrite": {{"WORD": "new clue"}}, "drop": ["WORD"], "reason": "..."}}
{{"action": "publish", "reason": "..."}}
Rewrite when the word is fine but the clue is not. Drop when no clue can make it fair."""
        reply = ask(cfg, "creator", prompt)
        log.append(reply)
        logger.info("agent: %s, %s", reply.get("action"), reply.get("reason"))
        action = reply.get("action")
        if action == "publish":
            break
        if action == "test_clue":
            chosen = [w for w in reply.get("words", []) if w in words]
            if chosen:
                for w, result in test_clue(cfg, chosen, pool, news).items():
                    tests[(w, pool[w]["clue"])] = result
                    log.append({"tool": "test_clue", "word": w,
                                "clue": pool[w]["clue"], "result": result})
        elif action == "edit":
            for w, clue in reply.get("rewrite", {}).items():
                if w in words and w.lower() not in re.sub(r"[^a-z]", "", str(clue).lower()):
                    pool[w]["clue"] = str(clue)
            for w in reply.get("drop", []):
                if w in pool:
                    removed = pool.pop(w)
                    new_grid = choose_grid()
                    if new_grid:
                        grid = new_grid
                    else:
                        pool[w] = removed
    return grid, log
