import sys, types, json, pathlib
m = types.ModuleType('fcntl')
m.LOCK_EX = 2; m.LOCK_SH = 1; m.LOCK_UN = 8; m.LOCK_NB = 4
m.flock = lambda *a, **k: None
m.lockf = lambda *a, **k: None
sys.modules['fcntl'] = m
sys.path.insert(0, 'C:/Users/xxx/autofa-sandbox/AutoFA/src')
try:
    import autofa.detectors as d
    print('IMPORT OK', d.__file__)
    print('ATTRS', [a for a in dir(d) if not a.startswith('_')])
except Exception as e:
    print('IMPORT ERR', type(e).__name__, e)
p = pathlib.Path('C:/Users/xxx/autofa-sandbox/autofa-in/trajectories.jsonl')
lines = p.read_text(encoding='utf-8').splitlines()
print('LINES', len(lines))
obj = json.loads(lines[0])
print('KEYS', list(obj.keys()))
print('ID', obj.get('id'))
print('ROLLOUT', json.dumps(obj.get('rollout'), ensure_ascii=False)[:500])
print('MESSAGES', type(obj.get('messages')), len(obj.get('messages') or []))
print('EVENTS', type(obj.get('events')), len(obj.get('events') or []))
print('EVENT0', json.dumps((obj.get('events') or [None])[0], ensure_ascii=False)[:600])
print('TOOLCALLS', type(obj.get('tool_calls')), len(obj.get('tool_calls') or []))
print('AVAIL', json.dumps(obj.get('availability'), ensure_ascii=False)[:300])