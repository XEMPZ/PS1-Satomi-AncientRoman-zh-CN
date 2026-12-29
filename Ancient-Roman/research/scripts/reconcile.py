from align import *
def key(x):
    return bytes.fromhex(x['original']).strip(b' ').hex()
def ref(d,x):return 'D%d/%s/%X'%(d,x['file'],x['field'])
def aligned():
    discs={d:read(W/f'D{d}/text.json') for d in (1,2)}
    for d,ss in discs.items():
        assert filehash(W/f'D{d}/text.json')==read(W/f'D{d}/recover.json')['hashes']['text.json']
        for x in ss:
            x['resolved']=x['zh']
            x['from']=ref(d,x)
    g=[x for x in discs[1] if x['file']=='S001.DAT']
    assert len(g)==334 and jp(g[21])=='ミシリア：ルーンマルナ？' and jp(g[238]).startswith('ケンキュウ')
    split={19:'伯克：对。为了防住这片森林里的\n魔兽，',20:'以前人们建了这道关卡，保护北边\n的城镇，尤其是符文马尔纳。',21:'米希莉亚：符文马尔纳？',237:'布＝雷：有个魔导师在研究这种',238:'会让人变成怪物的病。',239:'我想请你们去见那位魔导师，',240:'问问研究到什么程度了。'}
    for i,x in enumerate(g):
        j=i-(0 if i<=19 else 1 if i<=237 else 2 if i<=239 else 3)
        if i==240:j=237
        x['resolved']=split.get(i,g[j]['zh'])
        x['from']=ref(1,g[j])+('/split' if i in split else '')
    return discs
def reconcile():
    discs=aligned()
    good=collections.defaultdict(list)
    for d,ss in discs.items():
        for x in ss:
            if not defect(x,x['resolved']) and not re.search(r'[ぁ-んァ-ヴ]',x['resolved']):
                good[key(x)].append((d,x))
    for d,ss in discs.items():
        for x in ss:
            why=defect(x,x['resolved'])
            if why in ('mixed','placeholder','filler','speaker'):
                candidates=[(i,y) for i,y in good[key(x)] if i!=d and y['resolved']!=x['resolved']]
                if why=='speaker' and speaker(x['resolved']) in ('男人','女人','老板','老爹','店主','大叔','父亲'):continue
                if candidates:
                    _,y=min(candidates,key=lambda p:(p[1]['file']!=x['file'],abs(p[1]['field']-x['field'])))
                    x['resolved']=y['resolved']
                    x['from']=y['from']+'/match'
    return discs
if __name__=='__main__':
 for d,ss in reconcile().items():
    print(d,sum(x['zh']!=x['resolved'] for x in ss),collections.Counter(defect(x,x['resolved']) for x in ss))
    bad={key(x):x for x in ss if defect(x,x['resolved']) in ('placeholder','filler','mixed')}
    print(len(bad),collections.Counter(x['file'] for x in bad.values()).most_common(8))
    print([(jp(x)[:15],x['resolved'][:10]) for x in list(bad.values())[:4]])
