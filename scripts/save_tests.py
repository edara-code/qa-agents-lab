"""Save Gemini's test file from the clipboard to tests_generated/test_weather_skill.py.

Copy Gemini's reply first (the whole reply or just the code), then run this script.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "tests_generated" / "test_weather_skill.py"

text = subprocess.run(["pbpaste"], capture_output=True, text=True).stdout
blocks = re.findall(r"```(?:python)?\n(.*?)```", text, re.S)
code = max(blocks, key=len) if blocks else text
if "def test_" not in code:
    sys.exit("No tests found on the clipboard. Copy Gemini's reply first, then run this again.")
try:
    compile(code, str(OUT), "exec")
except SyntaxError as e:
    sys.exit(f"The copied code has a syntax error (line {e.lineno}): {e.msg}. Copy the full reply again.")
OUT.write_text(code)
n = len(re.findall(r"^\s*def test_", code, re.M))
print(f"Saved {n} tests to {OUT.relative_to(ROOT)}")
