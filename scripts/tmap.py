import json
_k=json.load(open('src/keeps.json'))
K=_k['keeps']
VOICE_END=_k.get('voice_end')   # cut-timeline second the voice stops (None before v1.10)
def m(t):
    acc=0
    for a,b in K:
        if t<a: return acc
        if t<=b: return acc+(t-a)
        acc+=b-a
    return acc
