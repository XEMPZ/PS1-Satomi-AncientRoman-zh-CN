from recover import *
import collections,re
a,b=[read(W/f'D{d}/text.json') for d in (1,2)]
def bad(x):
 s=x['zh']
 return ('内容' in s or '场景对白' in s or '这件事' in s and s.count('这件事')>=2 or re.search(r'我明白了。$|^(.{1,12}：)?……[。？]?$|^(.{1,12}：)?[！？]$',s)!=None and len(s)*4+8<len(x['original']) or (' ' in s or "'" in s or re.search('[a-zA-Z]',s)!=None))
for src,target in [(a,b),(b,a)]:
 lookup={(x['file'],x['field'],x['original']):x for x in src}
 jp=collections.defaultdict(set)
 for x in src:
    if not bad(x):jp[x['original']].add(x['zh'])
 pairs=[(lookup[(x['file'],x['field'],x['original'])],x) for x in target if (x['file'],x['field'],x['original']) in lookup]
 print(len(pairs),sum(x['zh']==y['zh'] for x,y in pairs),sum(bad(x) for x in target),sum(not bad(x) and bad(y) for x,y in pairs),sum(bad(x) and len(jp[x['original']])==1 for x in target))
 print('examples',[(bytes.fromhex(y['original']).decode('cp932','replace'),y['zh'],x['zh']) for x,y in pairs if bad(y) and not bad(x)][-5:])
 print('files',collections.Counter(x['file'] for x in target if bad(x)).most_common(10))
 print('diff clean',[(x['zh'],y['zh']) for x,y in pairs if x['zh']!=y['zh'] and not bad(x) and not bad(y)][:8])
print('s00')
a,b=[(W/f'D{d}/jp/S00/S000.DAT').read_bytes()[:280576] for d in [1,2]]
diff=[i for i,(x,y) in enumerate(zip(a,b)) if x!=y]
print(len(diff),diff[:6],diff[-6:])
