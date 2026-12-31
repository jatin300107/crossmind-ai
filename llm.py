import hashlib, json, threading, time
from pathlib import Path
from google import genai

client = genai.Client()  
lock = threading.Lock()
next_slot = {}

def wait(model, rpm):
    with lock:
        slot = max(time.time(), next_slot.get(model, 0))
        next_slot[model] = slot + 60 / rpm * 1.1
    time.sleep(max(0, slot - time.time()))

def ask(cfg, role, prompt, run=0):
    model = cfg["models"][role]
    key = hashlib.sha256(f"{model}|{run}|{prompt}".encode()).hexdigest()
    path = Path("cache") / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    config = {"response_mime_type": "application/json"}
    if role == "player":
        config["thinking_config"] = {"thinking_level": "low"}
    for attempt in range(6):
        wait(model, cfg["rpm"][role])
        try:
            res = client.models.generate_content(model=model, contents=prompt, config=config)
            data = json.loads(res.text)
            if not isinstance(data, dict):
                raise ValueError("expected a JSON object")
            path.parent.mkdir(exist_ok=True)
            path.write_text(json.dumps(data), encoding="utf-8")
            print(role, "tokens:", res.usage_metadata.total_token_count)
            return data
        except Exception as e:
            print("retry:", e)
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"{role} call failed 6 times")