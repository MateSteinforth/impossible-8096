"""the letters of the title: D O M W, 24 x 18 dots each, two by two to a character (art.QUAD). the title reads DOOM, WOOD, MOOD"""
import math
def inside(L,x,y):       # one letter, x 0..34, y 0..21
    if L=='W': return inside('M',x,21-y)
    if L=='D': return 0<=x<33-max(0,(5-y))*1.6-max(0,(y-14))*1.9 and not(9<=x<23 and 5<=y<15)
    if L=='O': return max(0,5-y)*1.6+max(0,y-14)*1.4<=x<34-max(0,5-y)*1.6-max(0,y-14)*1.4 and not(10<=x<24 and 5<=y<15)
    d=abs(x-17); return (d>8.5 or (y<13-d*.7 and y>7-d*.9)) and d<=17.5
def dots(L):
    g=[[0]*24 for _ in range(18)]
    for y in range(18):
        for x in range(24):
            u=(x-1.5+.5)*35/21-.5; v=(y+.5)*22/18-.5
            if 0<=u<=35 and inside(L,u,v): g[y][x]=1
    for x in range(24): g[round(10+1.05*math.sin(2*math.pi*(x+3)/24))][x]=0      # a crack of darkness through the metal, the same through all letters
    return g
def nibbles():
    """two bits by two bits, column by column: 12 columns of 9 for each letter"""
    o=[]
    for L in 'DOMW':
        g=dots(L); o+=[g[2*r][2*c]|g[2*r][2*c+1]<<1|g[2*r+1][2*c]<<2|g[2*r+1][2*c+1]<<3 for c in range(12) for r in range(9)]
    return o
WORDS=[0,1,1,2, 3,1,1,0, 2,1,1,0]
