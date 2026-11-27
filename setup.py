from pathlib import Path

ROOT = Path.cwd() if Path.cwd().name == "orvanne-specai" else Path.cwd() / "orvanne-specai"
FILES = ["app.py", "state.py", "llm.py", "agents.py", "graph.py", "utils.py"]
DIRS = ["output"]

ROOT.mkdir(parents=True, exist_ok=True)
for d in DIRS:
    (ROOT / d).mkdir(exist_ok=True)
    (ROOT / d / ".gitkeep").touch(exist_ok=True)
for f in FILES:
    p = ROOT / f
    if not p.exists():
        p.write_text("", encoding="utf-8")
        print(f"créé   {p}")
    else:
        print(f"existe {p}")
print(f"Arborescence prête : {ROOT}")