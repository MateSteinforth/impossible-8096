"""A small LZ packer for the load image; `unlz` in build.py is its counterpart.
bits: after literals 0 = copy from the last distance, 1 = from a new one; after a copy 0 = literals, 1 = copy from a new one.
numbers are Elias gamma codes, at most 255. a new distance is (high byte + 1) as a number, then its low byte; high byte + 1 = 64 ends the data"""
g=[0]+[2*n.bit_length()-1 for n in range(1,256)]
def pack(D,chain=24):
    D=bytes(D); n=len(D); INF=1e9; H={}
    L=[(INF,)]*(n+1); M=[(INF,)]*(n+1)                     # cost, last distance, where from, state there, kind, length
    M[0]=(0,0,0,0,'',0); M[0]=M[0]
    for i in range(n):
        for st,c in((0,L[i]),(1,M[i])):
            if c[0]>=INF: continue
            if st or i==0:
                if st:
                    for k in range(1,min(255,n-i)+1):
                        q=c[0]+(1 if i else 0)+g[k]+8*k
                        if q<L[i+k][0]: L[i+k]=(q,c[1],i,st,'l',k)
                        if k>40 and q>min(L[i+k][0],M[i+k][0])+60: break
            if not st and c[1]:
                d=c[1]; k=0
                while i+k<n and k<255 and D[i+k]==D[i+k-d]:
                    k+=1; q=c[0]+1+g[k]
                    if q<M[i+k][0]: M[i+k]=(q,d,i,st,'r',k)
        b=min((L[i],0),(M[i],1),key=lambda x:x[0][0]); c=b[0]; C=[1] if i else []
        C+=[i-j for j in H.get(D[i:i+2],[])[-chain:][::-1]]
        if i and c[0]<INF:
            for d in dict.fromkeys(C):
                if d>=62*256: continue
                k=0
                while i+k<n and k<255 and D[i+k]==D[i+k-d]: k+=1
                for x in(range(1,k+1) if k<20 else [*range(1,20),k]):
                    q=c[0]+1+g[(d>>8)+1]+8+g[x]
                    if q<M[i+x][0]: M[i+x]=(q,d,i,b[1],'m',x)
        H.setdefault(D[i:i+2],[]).append(i)
    t=[]; i=n; st=0 if L[n][0]<M[n][0] else 1
    while i>0: c=(L,M)[st][i]; t.append((c[4],c[5],c[1],c[2])); i,st=c[2],c[3]
    out=[]; cur=[None,8]
    def bit(b):
        if cur[1]==8: cur[0]=len(out); out.append(0); cur[1]=0
        out[cur[0]]|=b<<7-cur[1]; cur[1]+=1
    def num(v):
        k=v.bit_length()
        for j in range(k-2,-1,-1): bit(1); bit(v>>j&1)        # a 1 before each further bit, 0 at the end
        bit(0)
    for a,(kind,k,d,frm) in enumerate(t[::-1]):
        if kind=='l':
            if a: bit(0)
            num(k); out+=D[frm:frm+k]
        elif kind=='r': bit(0); num(k)
        else: bit(1); num((d>>8)+1); out.append(d&255); num(k)
    bit(1); num(64); return out
def unpack(P):
    i=0; cur=[0,8]; o=[]
    def byte():
        nonlocal i; i+=1; return P[i-1]
    def bit():
        if cur[1]==8: cur[0]=byte(); cur[1]=0
        cur[1]+=1; return cur[0]>>8-cur[1]&1
    def num():
        v=1
        while bit(): v=v*2+bit()
        return v
    lit=True; d=0
    while 1:
        if lit:
            for _ in range(num()): o.append(byte())
            lit=False; new=bit()
        else:
            if not bit(): lit=True; continue
            new=1
        if new:
            h=num()
            if h==64: return o
            d=(h-1)*256+byte()
        for _ in range(num()): o.append(o[-d])
