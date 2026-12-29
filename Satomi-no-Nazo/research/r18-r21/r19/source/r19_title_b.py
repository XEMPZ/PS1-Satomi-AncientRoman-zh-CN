from inspect13 import *
# Independent title-UI proof. Native large-font upload and sprite renderer already
# used by r18 subtitles; only title menu task activates this overlay.
VA=0x8000f800
A=0x6d164
def build(dirname):
 src=P('r19-small'); stem='satomi-cn-'+dirname; image=bytearray((src/'satomi-cn-r19-small.bin').read_bytes())
 info=json.loads((src/'build.json').read_text()); assert b.sha256_bytes(image)==info['bin']
 x=bytearray(b.extract_file(image,*files[EXE])); edits=b.read_csv(src/'edits.csv')
 def put(i,s,why):
  old=x[i:i+len(s)];assert old!=s and len(old)==len(s)
  x[i:i+len(s)]=s;edits.append(dict(file=EXE,offset=hex(i),kind=why,jp='',cn='',before=old.hex(),after=s.hex()))
 base=A+VA
 ptr=base; flag=base+4; txt=base+8
 words=[0,0]+list(struct.unpack('<6I',b''.join(info['codes'][c].to_bytes(2,'big') for c in '开始游戏继续游戏声音设置')))
 labels={};branches=[]
 def pc():return base+4*len(words)
 def emit(*v):words.extend(v)
 def mark(n):labels[n]=pc()
 def im(op,d,s,n):return op<<26|s<<21|d<<16|(n&65535)
 def add(d,s,n):emit(im(9,d,s,n))
 def lui(d,n):emit(im(15,d,0,n))
 def ori(d,s,n):emit(im(13,d,s,n))
 def li(d,n):lui(d,n>>16);ori(d,d,n&65535)
 def lw(d,n,s):emit(im(35,d,s,n))
 def sw(d,n,s):emit(im(43,d,s,n))
 def sh(d,n,s):emit(im(41,d,s,n))
 def branch(l,s,t=0,ne=False):branches.append((len(words),l));emit(im(5 if ne else 4,t,s,0))
 def j(a):return 0x08000000|((a>>2)&0x3ffffff)
 def jal(a):return j(a)|0x04000000
 def at(d,a):lui(d,a>>16);ori(d,d,a&65535)
 mark('setup')
 at(8,ptr);sw(16,0,8);emit(0x03e00008);sw(0,4,8)
 # Called at main title/sound menu cursor draw; no field path touched.
 mark('draw')
 add(29,29,-96)
 for k,v in enumerate([31,16,17,18,19,20,4,5,6,7]):sw(v,44+4*k,29)
 at(8,ptr)
 lw(9,4,8);emit(0)
 branch('drawSprites',9,0,True);emit(0)
 # Upload 3 rows x4 native 12px glyphs into the known lower scratch texture
 # page (same region used by native r18 opening subtitles).
 at(16,txt);add(17,0,208);add(20,0,3)
 mark('row')
 add(18,0,16);add(19,0,4)
 mark('glyph')
 emit(jal(0x1ea50));add(4,16,0)
 add(4,2,0);add(5,18,0);emit(jal(0x1d574));add(6,17,0)
 add(18,18,12);add(19,19,-1)
 branch('glyph',19,0,True);add(16,16,2)
 add(20,20,-1);branch('row',20,0,True);add(17,17,16)
 at(8,ptr);add(9,0,1);sw(9,4,8)
 mark('drawSprites')
 add(17,0,40);add(18,0,208);add(19,0,3)
 # GsSPRITE from the same proven r18 subtitle routine. Set 48px x12px. 
 mark('sprite')
 sw(0,16,29);add(9,0,32);sh(9,20,29);sh(17,22,29);add(9,0,48);sh(9,24,29);add(9,0,12);sh(9,26,29)
 emit(18<<16|9<<11|24<<6);li(10,0x0010001f);emit(9<<21|10<<16|9<<11|0x25);sw(9,28,29)
 li(9,0x00f003c0);sw(9,32,29);li(9,0x00808080);sw(9,36,29)
 lui(5,0x801b);lw(5,0x5d9c,5);add(4,29,16)
 emit(jal(0x65d4c));add(6,0,10)
 add(17,17,16);add(19,19,-1);branch('sprite',19,0,True);add(18,18,16)
 for k,v in enumerate([31,16,17,18,19,20,4,5,6,7]):lw(v,44+4*k,29)
 add(29,29,96)
 mark('tail');emit(j(0x8001c3c4),0)
 for i,l in branches:words[i]|=((labels[l]-base)//4-i-1)&65535
 assert pc()<=VA+0x6d350,(hex(pc()),len(words))
 for n in [*range(0x8140,0x84bf),*range(0x889f,0x9873)]:
  off=loc(x,n)
  if off:assert not(off<pc()-VA and off+22>A),(hex(n),hex(off))
 put(A,struct.pack('<%dI'%len(words),*words),'title native renderer')
 def call(addr,new,old):
  a=addr-0x8000f800
  assert struct.unpack_from('<I',x,a)[0]==jal(old),(hex(addr),x[a:a+4].hex())
  put(a,struct.pack('<I',jal(new) if new else 0),'title hook')
 call(0x80055c9c,labels['setup'],0x8001c3c4)
 call(0x80055cb4,0,0x8001c3c4);call(0x80055ccc,0,0x8001c3c4)
 call(0x80055d48,labels['draw'],0x8001c3c4);call(0x80057ff0,labels['draw'],0x8001c3c4)
 sect=b.put_file(image,*files[EXE],x); assert b.extract_file(image,*files[EXE])==x
 d=P(dirname);d.mkdir(exist_ok=False)
 (d/(stem+'.bin')).write_bytes(image);(d/(stem+'.cue')).write_bytes((src/'satomi-cn-r19-small.cue').read_bytes().replace(b'satomi-cn-r19-small',stem.encode()))
 info.update(bin=b.sha256_bytes(image),base=json.loads(P('r18/build.json').read_text())['bin'],sectors=sorted(set(info['sectors']+sect)),title={'labels':labels,'bytes':4*len(words)})
 (d/'build.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8');b.write_csv(d/'edits.csv',edits,list(edits[0]))
 print(info['bin'],info['title'])
if __name__=='__main__':build(sys.argv[1])
