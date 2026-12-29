from recover import *
import collections,itertools,re
names=dict(zip('カイ ミシリア バーク ファラ ミーナ マクロード サリナ バロア ジョナサン 兵士 大臣 男 女 おやじ 医者 聖者'.split(),'凯 米希莉亚 伯克 法拉 米娜 麦克劳德 萨丽娜 巴罗亚 乔纳森 士兵 大臣 男 女 老头 医生 圣者'.split()))
def jp(x):return bytes.fromhex(x['original']).decode('cp932','replace')
def speaker(s):return re.split('[:：]',s.strip(),maxsplit=1)[0] if re.search('[:：]',s) else ''
def defect(x,s):
    t=s.replace('\n','')
    j=jp(x)
    if '内容内容' in t or '（场景对白）' in t or '这段对白' in t or t.count('内容')>=2:return 'placeholder'
    if re.search(r"[a-zA-Z]|['*]| .|[,!:?]",t) or t.count('这件事')>=2:return 'mixed'
    if ('我明白了。' in t and not re.search('わか|分か|はい|わかった|了解',j)) or (re.fullmatch('([^：]+：)?[…！？。？！]+',t) and re.search('[ぁ-んァ-ヴ一-龥]',j.split('：')[-1])):return 'filler'
    if speaker(j) in names and speaker(t)!=names[speaker(j)]:return 'speaker'
    return ''
if __name__=='__main__':
 for d in [1,2]:
    a=read(W/f'D{d}/text.json')
    for k,group in itertools.groupby(a,lambda x:x['file']):
        g=list(group)
        hits=[i for i,x in enumerate(g) if speaker(jp(x)) in names]
        vals=[sum(names[speaker(jp(g[i]))]==speaker(g[i+j]['zh']) for i in hits if 0<=i+j<len(g)) for j in range(-3,4)]
        if max(vals)>vals[3] or vals[3]<len(hits)*0.8:print(d,k,len(hits),vals)
        if d==1 and k=='S001.DAT':
            print([(i,jp(g[i])[:6],g[i]['zh'][:6]) for i in range(0,len(g),24)])
    print(collections.Counter(defect(x,x['zh']) for x in a))
