import json
_k=json.load(open('src/keeps.json'))
K=_k['keeps']
DROPS=_k.get('drops',[])   # source ranges removed on purpose (spec.DROPS): their words are not captioned
VOICE_END=_k.get('voice_end')   # cut-timeline second the voice stops (None before v1.10)
# v2.14: inserts = [[src_t, dur], ...] -- a real clip plays with its own sound for dur seconds in a pause after the keep
# that ends at src_t; the voice track holds silence there and everything after it moves later by dur
INS=[tuple(x) for x in _k.get('inserts',[])]
TOTAL=sum(b-a for a,b in K)+sum(d for _,d in INS)   # edited length including inserts
def _base(t):
    acc=0
    for a,b in K:
        if t<a: return acc
        if t<=b: return acc+(t-a)
        acc+=b-a
    return acc
def m(t): return _base(t)+sum(d for at,d in INS if t>at+1e-6)
def ins_at(at):
    """cut-timeline start of the insert placed after source second at"""
    return _base(at)+sum(d for a_,d in INS if a_<at-1e-6)
def dropped(a,b):
    """True when most of the source span a..b was removed on purpose (a false start, a hesitation)"""
    if b<=a: return any(x<=a<=y for x,y in DROPS)
    return sum(max(0,min(b,y)-max(a,x)) for x,y in DROPS)>=0.4*(b-a)   # v2.8.1: a word 40 % cut is not heard as a word
