import sys, types, json, pathlib
m = types.ModuleType('fcntl')
m.LOCK_EX = 2; m.LOCK_SH = 1; m.LOCK_UN = 8; m.LOCK_NB = 4
m.flock = lambda *a, **k: None
m.lockf = lambda *a, **k: None
sys.modules['fcntl'] = m
sys.path.insert(0, 'C:/Users/xxx/autofa-sandbox/AutoFA/src')
import autofa.detectors
from autofa.preflight.cheating import detector as cd
import autofa.trace as tr
print('TRACE API', [n for n in getattr(tr,'__all__',[])][:80])
from autofa.data.trace_fields import derive_trace_fields
p = pathlib.Path('C:/Users/xxx/autofa-sandbox/autofa-in/trajectories.jsonl')
lines = p.read_text(encoding='utf-8').splitlines()[:2]
for i, line in enumerate(lines):
    obj = json.loads(line)
    print('--- ROW', i, obj.get('id'))
    try:
        st = tr.steps(obj)
        print('STEPS', len(st), [ (s.index, getattr(s,'source',None), len(s.message or ''), len(s.observation or '')) for s in st[:4] ])
    except Exception as e: print('STEPS ERR', type(e).__name__, e)
    try:
        d = derive_trace_fields(obj)
        print('DERIVED KEYS', list(d.keys()))
        print('ACTIONS', len(d.get('actions_text') or ''), repr((d.get('actions_text') or '')[:300]))
        print('RESP', len(d.get('response_text') or ''), 'REAS', len(d.get('reasoning_text') or ''))
    except Exception as e: print('DERIVE ERR', type(e).__name__, e)
    try:
        sc = cd.screen(obj)
        print('SCREEN', json.dumps(sc, ensure_ascii=False)[:1000])
    except Exception as e: print('SCREEN ERR', type(e).__name__, e)
    try:
        print('COVERAGE', tr.coverage(obj))
    except Exception as e: print('COV ERR', type(e).__name__, e)