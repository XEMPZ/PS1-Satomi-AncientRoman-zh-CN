from cutscenes import *
import cv2
E=P('caption')
font=ImageFont.truetype(str(FONT/'QYNFLAVORGROTESKGB-BOLD.TTF'),64)
def stamp(im,text,x,y,size=16,ink='white',stroke=1.45,style=font,opacity=1):
    a=Image.new('RGBA',((len(text)+2)*64,104))
    ImageDraw.Draw(a).text((a.width//2,52),text,fill=ink,anchor='mm',stroke_width=round(stroke*64/size),stroke_fill='black',font=style)
    a=a.crop(a.getbbox())
    a=a.resize((round(a.width*size/64),round(a.height*size/64)),Image.Resampling.LANCZOS)
    assert a.width<=292,(text,a.width)
    im.paste(a,(x-a.width//2,y-a.height//2),a.getchannel('A').point(lambda v:round(v*opacity)))
def render():
    E.mkdir(exist_ok=True)
    jobs=[];table=[];limits={}
    for d in (1,2):
        for name,_ in assets(d):
            limits[name]=max(struct.unpack_from('<H',a[0][1],44)[0] for a in index(src(d),name).values())
    song=ImageFont.truetype(str(FONT/'SIMSUN.TTC'),64)
    star=Image.open(D/f"decoded{next(t[0] for t in read(D/'table.json') if t[2:4]==['PROG',737])}.png").convert('RGB')
    for fid,d,name,n,cap,caption in read(D/'table.json'):
        if name=='PROG' and not(738<=n<=780 or 2007<=n<=2066):continue
        orig=Image.open(D/f'decoded{fid}.png').convert('RGB')
        im=orig.copy()
        if name=='PROG':
            if n<1000:
                caption='一千年过去了……'
                alpha=min(1,(n-737)/8,(781-n)/7)
                im.paste(Image.blend(star,Image.new('RGB',star.size),alpha).crop((40,91,294,128)),(40,91))
                stamp(im,caption,160,109,21,stroke=0,opacity=alpha)
            else:
                # Keep "１７年" exactly where the camera put it. Replace only the final kanji.
                caption='１７年后'
                a=np.array(im)
                mask=np.zeros(a.shape[:2],np.uint8)
                mask[188:216,184:213]=(a[188:216,184:213,1]<125)*255
                im=Image.fromarray(cv2.inpaint(a,cv2.dilate(mask,np.ones((3,3),np.uint8)),4,cv2.INPAINT_TELEA))
                stamp(im,'后',198,202,26,ink='black',stroke=0,style=song)
        else:
            caption=caption.replace('我们会为它提供治疗。请跟我来。','我们会治好它的。请跟我来。').replace('1,000','一千').replace('！！','！').replace('~？','？').replace('你、你是谁？','你、你是谁？').replace('干得好，我的儿子。你真的长大了，不是吗？','干得好，儿子。你真的长大了。').replace('我将把蕴藏于我体内的伟大力量赐予你！','我将体内的强大力量赐予你！').replace('我相信他一定会继承我们对这个王国的热爱','我相信，他会继承我们对王国的爱').replace('啊啊，真高兴看到你们这些孩子平安无事……','孩子们，看到你们平安无事，\n我真高兴……').replace('你敬爱的父亲和朋友们的灵魂都被困在黑暗中。','你敬爱的父亲和朋友们的灵魂\n都被困在黑暗中。').replace('嗯，我们一直在旅途中，寻找这个女孩的出生地。','嗯，我们一路走来，\n都在找这个女孩的出生地。').replace('在岛中央使用它……就能解开村子的封印……','在岛中央使用它……\n就能解开村子的封印……').replace('对不起……拜托，请代替我拯救世界……','对不起……拜托你，\n代我拯救这个世界……')
            lines=caption.splitlines()
            for j,line in enumerate(lines):stamp(im,line,160,213-20*(len(lines)-1-j))
        blocks=np.any((np.asarray(orig)!=np.asarray(im)).reshape(15,16,20,16,3),axis=(1,3,4))
        im.save(E/f'{fid}.png',compress_level=1)
        jobs.append(f'{fid} {cap} {limits[name]} '+' '.join(map(str,np.flatnonzero(blocks)))+'\n')
        table.append([fid,d,name,n,cap,caption])
    dump(E/'table.json',table)
    (E/'jobs.txt').write_text(''.join(jobs))
def encode():
    subprocess.run(['javac','-cp',JAR,'CaptionCodec.java'],check=True)
    with open(E/'encode.csv','w') as log:subprocess.run(['java','-Xmx512m','-Djava.awt.headless=true','-cp',f'.;{JAR}','CaptionCodec'],check=True,stdout=log)
    codec(E)
if __name__=='__main__':render();encode()
