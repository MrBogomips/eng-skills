import json, subprocess, sys, concurrent.futures as cf, os, tempfile
W=os.path.dirname(os.path.abspath(__file__)); PLUGIN='/Users/mr/git/MrBogomips/eng-skills'
items=json.load(open(os.path.join(W,'trigger-eval.json')))
def run(args):
    i, model, rep = args
    q=items[i]['query']; d=tempfile.mkdtemp(prefix='trig-', dir=os.path.join(W,'real'))
    try:
        out=subprocess.run(['claude','-p',q,'--model',model,'--plugin-dir',PLUGIN,'--max-turns','3',
            '--output-format','stream-json','--verbose','--allowedTools','Read','Glob','Grep','Skill','Agent'],
            cwd=d,capture_output=True,text=True,timeout=240).stdout
    except subprocess.TimeoutExpired as e:
        out=(e.stdout or b'').decode() if isinstance(e.stdout,bytes) else (e.stdout or '')
    hit=False
    for line in out.splitlines():
        try: ev=json.loads(line)
        except Exception: continue
        if ev.get('type')=='assistant':
            for c in ev['message'].get('content',[]):
                if c.get('type')=='tool_use':
                    inp=c.get('input',{})
                    if c['name']=='Skill' and 'adr' in str(inp.get('skill','')).split(':')[-1]=='adr' or c['name']=='Skill' and str(inp.get('skill','')).endswith(':adr'): hit=True
                    if c['name'] in ('Agent','Task') and 'adr-reviewer' in str(inp.get('subagent_type','')): hit=True
    return i, model, hit
jobs=[(i,m,r) for i in range(len(items)) for m,r in (('sonnet',1),('opus',1))]
res={}
with cf.ThreadPoolExecutor(8) as ex:
    for i,m,hit in ex.map(run,jobs): res.setdefault(i,[]).append((m,hit))
ok=0
for i,it in enumerate(items):
    rate=sum(h for _,h in res[i])/len(res[i]); p=(rate>=0.5)==it['should_trigger']; ok+=p
    print(('OK ' if p else 'XX '), it['should_trigger'], res[i], it['query'][:70])
print(f'{ok}/{len(items)} correct')
