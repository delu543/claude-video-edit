import json
_k=json.load(open('src/keeps.json'))
K=_k['keeps']
DROPS=_k.get('drops',[])   # source ranges removed on purpose (spec.DROPS): their words are not captioned
VOICE_END=_k.get('voice_end')   # cut-timeline second the voice stops (None before v1.10)
def m(t):
    acc=0
    for a,b in K:
        if t<a: return acc
        if t<=b: return acc+(t-a)
        acc+=b-a
    return acc
def dropped(a,b):
    """True when most of the source span a..b was removed on purpose (a false start, a hesitation)"""
    if b<=a: return any(x<=a<=y for x,y in DROPS)
    return sum(max(0,min(b,y)-max(a,x)) for x,y in DROPS)>=0.4*(b-a)   # v2.8.1: a word 40 % cut is not heard as a word
