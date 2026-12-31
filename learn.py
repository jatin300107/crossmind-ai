import copy, json
from llm import ask

def learn(cfg, settings, puzzle, history):
    results = {p["persona"]: p["words_solved"] for p in puzzle["plays"]}
    words = [{k: w[k] for k in ("id", "answer", "clue", "topic")} for w in puzzle["words"]]
    prompt = f"""You improve a news crossword creator. Target: every persona solves 5 or 6 of 8.
Under 5 means too hard, over 6 means too easy. Each persona reads full articles only on its topic.
Current settings: {json.dumps(settings)}
Solved: {json.dumps(results)}
Words: {json.dumps(words)}
Attempts: {json.dumps(puzzle['plays'])}
Earlier rounds (changes and results): {json.dumps(history)}
Make small changes. Rules must be general, never about one story.
Return JSON: {{"difficulty": {{"sports": 0, "entertainment": 0, "current_affairs": 0}},
"headline_share": 0.0, "topic_mix": {{...}}, "rules": [...], "reason": "..."}}
difficulty holds changes of -1, 0 or 1. headline_share holds a change from -0.1 to 0.1.
topic_mix and rules (at most 5) are the full new values."""
    reply = ask(cfg, "creator", prompt)
    new = copy.deepcopy(settings)
    for topic in new["difficulty"]:
        step = max(-1, min(1, int(reply.get("difficulty", {}).get(topic, 0))))
        new["difficulty"][topic] = max(1, min(5, new["difficulty"][topic] + step))
    step = max(-0.1, min(0.1, float(reply.get("headline_share", 0))))
    new["headline_share"] = round(max(0, min(1, new["headline_share"] + step)), 2)
    mix = reply.get("topic_mix", {})
    if set(mix) == set(new["topic_mix"]) and sum(mix.values()) == 8 and min(mix.values()) >= 1:
        new["topic_mix"] = mix
    if isinstance(reply.get("rules"), list):
        new["rules"] = [str(r) for r in reply["rules"]][:5]
    changes = {k: {"from": settings[k], "to": new[k]} for k in new if new[k] != settings[k]}
    return new, {"changes": changes, "reason": reply.get("reason", "")}