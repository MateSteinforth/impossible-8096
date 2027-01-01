"""The status bar. The video chip shows it as five rows of four scanlines, which only have the upper half of their characters, and one
normal row for the words. Everything is set by hand from ROM characters. Codes are in hex."""
from faces import faces
X=lambda s: [int(x,16) for r in s.split('/') for x in r.split()]
DIG=["f5 a0 ea/f4 20 a0/f4 20 a0/f5 a0 ea","76 a0 61/20 a0 61/20 a0 61/f4 a0 a0","f5 a0 ea/20 f7 a0/f4 77 77/f4 a0 a0","f5 a0 ea/20 f7 a0/20 77 a0/f5 a0 ea",
 "f4 20 a0/f4 f7 a0/20 77 a0/20 20 a0","f4 a0 a0/f4 f7 f7/20 77 a0/f5 a0 ea","f5 a0 ea/f4 f7 f7/f4 77 a0/f5 a0 ea","f4 a0 a0/20 20 a0/20 e1 61/20 a0 20",
 "f5 a0 ea/f4 f7 a0/f4 77 a0/f5 a0 ea","f5 a0 ea/f4 f7 a0/20 77 a0/f5 a0 ea","20 20 20/20 20 20/20 20 20/20 20 20"]
PCT=X("f4 20 69/20 e9 69/e9 69 20/69 20 f4")
KEY=X("e9 a0 df 20 20/a0 b8 a0 a0 a0/5f a0 69 61 e1")
digits=lambda: [X(d) for d in DIG]
AMMO,HEALTH,FACE,ARMOR,KEYX=0,7,21,28,42                                 # columns
def still():
    """what never changes"""
    B=[[32]*48 for _ in range(6)]; sc=lambda t: [ord(c)-64 for c in t]
    for r in range(6):
        for c in(6,19,27,40): B[r][c]=0x5d
    for c in(HEALTH,ARMOR):
        for r in range(4): B[r][c+9:c+12]=PCT[3*r:3*r+3]
    for c,t in((1,'AMMO'),(10,'HEALTH'),(32,'ARMOR'),(43,'KEY')): B[5][c:c+len(t)]=sc(t)
    return B
def bar(ammo,health,armor,face,key=True):
    B=still(); D=digits()
    for s,x in((ammo,AMMO),(health,HEALTH),(armor,ARMOR)):
        for i,ch in enumerate(s):
            for r in range(4): B[r][x+3*i:x+3*i+3]=D[10 if ch==' ' else int(ch)][3*r:3*r+3]
    for r in range(6): B[r][FACE:FACE+5]=faces()[face][5*r:5*r+5]
    if key:
        for r in range(3): B[r][KEYX:KEYX+5]=KEY[5*r:5*r+5]
    return B
if __name__=='__main__':
    import sys; from t import picture,pixels
    picture(pixels([[32]*48]*18+bar('98',' 86','187',6)),sys.argv[1])
