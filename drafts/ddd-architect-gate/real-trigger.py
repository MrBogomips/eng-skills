"""Trigger test for ddd-architect: one fresh headless session per query and model, real plugin.
Usage: python3 real-trigger.py <workdir outside the project>"""
import json, subprocess, sys, concurrent.futures as cf, os, tempfile
W = os.path.dirname(os.path.abspath(__file__)); PLUGIN = os.path.abspath(os.path.join(W, '..', '..'))
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
items = json.load(open(os.path.join(W, 'trigger-eval.json')))
def run(args):
    i, model = args
    d = tempfile.mkdtemp(prefix='trig-', dir=OUT)
    try:
        out = subprocess.run(['claude', '-p', items[i]['query'], '--model', model, '--plugin-dir', PLUGIN,
            '--max-turns', '3', '--output-format', 'stream-json', '--verbose',
            '--allowedTools', 'Read', 'Glob', 'Grep', 'Skill', 'Agent'],
            cwd=d, capture_output=True, text=True, timeout=240).stdout
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or '')
    hit = False
    for line in out.splitlines():
        try: ev = json.loads(line)
        except ValueError: continue
        if ev.get('type') != 'assistant': continue
        for c in ev['message'].get('content', []):
            if c.get('type') != 'tool_use': continue
            inp = c.get('input', {})
            if c['name'] == 'Skill' and str(inp.get('skill', '')).split(':')[-1] == 'ddd-architect': hit = True
            if c['name'] in ('Agent', 'Task') and 'ddd-reviewer' in str(inp.get('subagent_type', '')): hit = True
    return i, model, hit
jobs = [(i, m) for i in range(len(items)) for m in ('sonnet', 'opus')]
res = {}
with cf.ThreadPoolExecutor(8) as ex:
    for i, m, hit in ex.map(run, jobs): res.setdefault(i, []).append((m, hit))
ok = 0
for i, it in enumerate(items):
    rate = sum(h for _, h in res[i]) / len(res[i]); p = (rate >= 0.5) == it['should_trigger']; ok += p
    print(('OK ' if p else 'XX '), it['should_trigger'], res[i], it['query'][:80])
print(f'{ok}/{len(items)} correct')
