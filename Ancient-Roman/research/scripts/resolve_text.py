from queue_text import pending
from reconcile import *
from hashlib import sha256
labels=dict(names,**{'娘':'姑娘','子供':'孩子','隊長':'队长','レイク':'雷克','長老':'长老','青年':'青年','老人':'老人','おば':'大婶','おじ':'大叔','主人':'老板','お姉さん':'姑娘','船乗り':'水手','おやじ':'老板'})
def wrap(t,width=16):
    if len(t)<=width:return t
    lines=[]
    while len(t)>width:
        k=width
        if t[k] in '，。？！）》、：…」':k+=1
        elif len(t)<2*width:
            k=next((j for j in range(width, max(len(t)-width,width//2)-1,-1) if t[j-1] in '，。、？！'),width)
        lines.append(t[:k])
        t=t[k:]
    return '\n'.join(lines+[t])
def prepare():
    todo=pending()
    patch={}
    for p in sorted(P('edits').glob('*.txt'),key=lambda p:int(p.stem)):
        assert len(patch)==int(p.stem)
        for t in p.read_text(encoding='utf8').splitlines():
            j=todo[len(patch)]
            prefix=labels[speaker(j)]+'：' if speaker(j) else ''
            patch[j]=wrap(prefix+t)
    assert len(todo)==len(patch)==553
    return patch
def resolved():
    ss=reconcile()
    patch=read(P('edits/repaired.json'))
    extra=read(P('edits/extra.json')) if P('edits/extra.json').exists() else {}
    for d,rows_ in ss.items():
        for x in rows_:
            t=x['resolved']
            j=jp(x)
            if defect(x,t) in ('placeholder','mixed','filler') and j in patch:
                t=patch[j]
                x['from']='edits/repaired.json'
            if ref(d,x) in extra:
                assert extra[ref(d,x)][0]==j
                t=wrap(extra[ref(d,x)][1])
                x['from']='edits/extra.json'
            x['resolved']=t
    return ss
if __name__=='__main__':
    if not P('edits/repaired.json').exists():dump(P('edits/repaired.json'),prepare())
    for d,ss in resolved().items():
        print(d,collections.Counter(defect(x,x['resolved']) for x in ss))
        print(collections.Counter(x['from'].split('/')[-1] if 'edits/' in x['from'] or x['from'].endswith('match') else 'old' for x in ss))
        print([(jp(x),x['resolved']) for x in ss if '（场景对白）' in x['resolved'] or '内容内容' in x['resolved']][:3])
        print([(ref(d,x),jp(x)[:11],x['resolved'][:11]) for x in ss if defect(x,x['resolved'])=='mixed'][:4])
