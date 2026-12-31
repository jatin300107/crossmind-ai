# crossmind-ai


A creator agent builds a 9x9, 8-word news crossword. Three player personas solve it.
The creator changes its settings and clue-writing rules from their results.

## Run
    pip install google-genai requests
    export GEMINI_API_KEY=...
    export GUARDIAN_API_KEY=...
    python run.py

Models, dates and rate limits are in `config.json`.
A full run takes hours because of rate limits. Responses are cached, so reruns resume.

## Files
- `fetch.py`: Guardian news by date, cached
- `creator.py`: candidate extraction, filtering, puzzle assembly
- `grid.py`: backtracking grid builder
- `player.py`: three personas, with limits enforced in code
- `learn.py`: updates difficulty, headline share, topic mix and rules
- `run.py`: 5 rounds, version selection, final puzzles, evaluation
- `agent.py`: experimental `test_clue` tool loop, off by default
- `compare.py`: same days with and without the tool
- `check_puzzle.py`: the provided format checker

## Outputs (`out/`)
- `improvement_log.json`, `config_v1.json` to `config_v5.json`
- `final-1.json` to `final-3.json`
- `evaluation.json`