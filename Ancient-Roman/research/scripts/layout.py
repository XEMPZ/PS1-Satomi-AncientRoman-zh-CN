from recover import *
def exe(d):return next((W/f'D{d}/jp').glob('SLPS*')).read_bytes()
def locate(a,n=12):
    x=exe(1)[a-0xf800:a-0xf800+n]
    b=exe(2)
    p=b.find(x)
    assert p!=-1 and b.count(x)==1,(hex(a),p,b.count(x))
    return p+0xf800
if __name__=='__main__':
    for a in [0x17d64,0x1f208,0x1b2d8,0x3e31c,0x3fdbc,0x80440,0x95eac,0x93170,0x83b78]:
        try:print(hex(a),hex(locate(a)))
        except Exception as e:print(e)
