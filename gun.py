"""The shotgun as its owner sees it: two barrels that get narrower towards the front, and the breech. It is made of half rows. A cell of the lower rows
has two characters, one for its upper and one for its lower half. python3 gun.py out.png draws all its pictures."""
import functools,monsters
W,FL,H=10,3,4; GR=FL+H; SW=3                                # cells; rows for the flash, rows of the gun, and how many of these, from below, have halves
LEFT=[0x20,0x65,0x74,0x75,0x61,0xf6,0xea,0xe7,0xa0]; RIGHT=[0x20,0x67,0x6a,0x76,0xe1,0xf5,0xf4,0xe5,0xa0]      # bars of 0 to 8 pixels, from the left and from the right
LINE=[0xe5,0xd4,0xc7,0xc2,0xdd,0xc8,0xd9,0xe7]              # a dark line in column 0..7
def half(w,gap=1,line=None,top=False):
    """a half row, w pixels to both sides of the middle, with a gap there, a dark line at a distance from it, or a dark line on top. 0: nothing, 32: black"""
    r=[0]*W
    for s in(0,1):
        for c in range(W//2):
            n=min(8,w-8*c); i=W//2+c if s else W//2-1-c
            if n<=0: r[i]=32 if n>-8 else 0
            elif n<8: r[i]=(LEFT if s else RIGHT)[n]
            elif c==0 and gap: r[i]=(RIGHT if s else LEFT)[8-gap]
            elif line is not None and 0<=line-8*c<8: r[i]=LINE[line-8*c if s else 7-line+8*c]
            else: r[i]=0xe3 if top else 0xa0
    return r
TIP=[0]*2+[32,0x6c,0x62,0x62,0x7b,32]+[0]*2                 # the muzzles: in the lower half of their row, so that there is a black edge above them
GUN=[TIP,TIP,half(14),half(16),half(18,1,11),half(20,1,13),half(24,0,None,True),half(27,1,10)]
FLASH=[[0,0x4d,32,0xe9,0xdf,0xe9,0xdf,32,0x4e,0],[0,0x40,0xe9,0xa0,0xa0,0xa0,0xa0,0xdf,0x40,0],[0,0x4e,0x5f,0xa0,0xa0,0xa0,0xa0,0x69,0x4d,0],[0,0,32,0xe1,0xa0,0xa0,0x61,32,0,0]]      # the last one is the row of the muzzles
def one(u,l):
    """the same character for both halves, if there is one that looks like this"""
    G=monsters.glyphs(); return next(((c,c) for c in(u,l,*range(256)) if G[c][:4]==G[u][:4] and G[c][4:]==G[l][4:]),(u,l))
def moved(dx,dy):
    """the gun, moved by whole cells to the side and by half rows down"""
    if dy&1: G=[[32 if v else 0 for v in TIP]]*2+[half(12)]+GUN[2:]        # the muzzles come to the upper half of a row
    else: G=GUN
    G=([[0]*W]*(dy&~1)+G)[:2*H]; return [[r[c-dx] if 0<=c-dx<W else 0 for c in range(W)] for r in G]
@functools.lru_cache(None)
def pictures():
    """at rest, swaying to the right, to the left, kicked back, shot: rows of (upper half, lower half)"""
    def cells(G): return [[one(u or 32,l or 32) if u or l else (0,0) for u,l in zip(*G[i:i+2])] for i in range(0,2*H,2)]
    P=[cells(moved(*v)) for v in((0,0),(1,1),(-1,1),(0,2))]; assert all(u==l for p in P for r in p[:H-SW] for u,l in r)
    return [[[(0,0)]*W]*FL+p for p in P]+[[[(c,c) for c in r] for r in FLASH]+P[0][1:]]
def data():
    """for the program: the upper halves, then the lower ones, 0 where both are the same"""
    return [v for p in pictures() for v in [u for r in p for u,l in r]+[l if l!=u else 0 for r in p for u,l in r]]
if __name__=='__main__':
    import subprocess,sys
    G=monsters.glyphs(); P=pictures(); o=[]; w=(W*8+8)*len(P)
    for p in P: print('characters changed per row',[sum(u!=l for u,l in r) for r in p],'cells',sum(u>0 for r in p for u,l in r))
    for y in range(GR*8): o+=[v for p in P for u,l in p[y//8]+[(0,0)] for v in(G[u if y%8<4 else l][y%8] if u else [.12]*8)]
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{GR*8}','-i','-','-vf',f"format=rgb24,lutrgb=r='val*0.40':g='val*0.84':b='val*0.27',scale={w*4}:{GR*64}:flags=neighbor",'-frames:v','1',sys.argv[1]],input=bytes(int(255*v) for v in o))
