/* A small PET 8096: 6502 with exact cycle counts, 32K + 64K memory, frame interrupt, CRTC registers. VIA timer 1, and a check for
   characters that change on the page being shown before the beam has passed them (tears).
   Built and driven by sim.py. Counts cycles per instruction address and per subroutine. */
#include <stdint.h>
#include <string.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint64_t u64;
typedef struct { u8 ram[0x8000],scr[0x800],ext[0x10000],io[0x800],crtc[18],ctrl,a,x,y,s,p,irq,idx,pad; u16 pc; u8 pad2[2];
 u64 cyc,nexti,period,acc[0x10000],hit[0x10000],inc[0x10000],calls[0x10000]; u8 brk[0x10000];
 u64 t0[512]; u16 tgt[512]; u8 sp0[512]; int depth; u64 t1,fs,tears; int t1on,t1arm,latch; u16 pc0,tpc; int tline; u8 kb[16],port,ier; int lo[18][256],hi[18][256]; u64 nl; int ch,yc,adj,ma,row,de,line,lost,len; u16 da[2][600]; u8 dy[2][600],don[2][600],cap[2][600][48];  int s0,s1,slo,shi; u64 sn,sbad,sfar,smiss; int sh[64]; u8 sg[0x10000];} M;
int msize(void){return sizeof(M);}
static u8 rd(M*m,u16 a){
 if(a<0x8000)return m->ram[a];
 if((m->ctrl&0x20||!(m->ctrl&0x80))&&a<0x9000)return m->scr[a&0x7ff];
 if((m->ctrl&0x40||!(m->ctrl&0x80))&&a>=0xe800&&a<0xf000){
  if(a==0xe812){m->irq=0;return ~m->kb[m->io[0x10]&15];}
  if(a==0xe84f)return m->port;
  if(a==0xe840)return m->line<16?0xdf:0xff;
  if(a==0xe881)return m->idx<18?m->crtc[m->idx]:0;
  if(a==0xe844){m->t1on&=~2;return m->t1-m->cyc-4;}
  if(a==0xe845)return (m->t1-m->cyc-4)>>8;
  if(a==0xe84d)return m->t1on&2?0x40:0;
  return m->io[a&0x7ff];}
 if(m->ctrl&0x80)return a<0xc000?m->ext[(m->ctrl&4?0x4000:0)+(a-0x8000)]:m->ext[0x8000+(m->ctrl&8?0x4000:0)+(a-0xc000)];
 return 0x60; }
/* one scanline of a 6545. da, dy, don: what the lines of a video frame, counted from the sync, have shown */
static void chip(M*m){ u8*r=m->crtc; int nf=0;
 if(m->adj>=0){ if(++m->adj>=r[5])nf=1; }
 else if(m->yc==r[9]){ m->yc=0;m->row+=r[1]; if(m->ch==r[4]){ m->ch=(m->ch+1)&127; if(r[5])m->adj=0; else nf=1; } else m->ch=(m->ch+1)&127; }
 else m->yc=(m->yc+1)&31;
 if(nf){ m->adj=-1;m->ch=m->yc=0;m->ma=m->row=(r[12]&3)<<8|r[13];m->de=1; if(m->ma==0||m->ma==432){m->latch=m->ma;m->fs=m->nl;} }
 if(m->ch==r[6])m->de=0;
 if(m->ch==r[7]&&m->yc==0&&m->adj<1&&(m->line>16)){ m->irq=1;m->len=m->line;m->line=0;memcpy(m->da[1],m->da[0],sizeof m->da[0]);memcpy(m->dy[1],m->dy[0],600);memcpy(m->don[1],m->don[0],600);memcpy(m->cap[1],m->cap[0],sizeof m->cap[0]);memset(m->don[0],0,600); }
 if(m->line<600){if(m->de&&m->adj<0)for(int k=0;k<48;k++)m->cap[0][m->line][k]=m->scr[(m->row*2+k)&0x7ff];m->da[0][m->line]=m->row;m->dy[0][m->line]=m->yc;m->don[0][m->line]=m->de&&m->adj<0;}
 m->line++; m->nl+=r[0]+1; }
int shown(M*m,int l){return m->don[1][l]?m->da[1][l]<<5|m->dy[1][l]:-1;}
u8*caught(M*m,int l){return m->cap[1][l];}
int framelen(M*m){return m->len;}
static void wr(M*m,u16 a,u8 v){
 if(a<0x8000){m->ram[a]=v;return;}
 if(a==0xfff0){m->ctrl=v;return;}
 if(a<0xe800&&(m->pc0>=0x200&&m->pc0<0x400||m->sg[m->pc0]&&(m->ctrl&8))&&!(a<0x9000&&(m->ctrl&0x20)))m->smiss++;
 if((m->ctrl&0x20||!(m->ctrl&0x80))&&a<0x9000){
  int o=a&0x7ff,w=m->crtc[1]*2,pg=o>=864; if(w==48&&m->fs&&o<1728&&pg==(m->latch!=0)){ /* the view, on the page being shown */
   int line=(int)(m->cyc-m->fs)/51; if(m->pc0>=m->s0&&m->pc0<m->s1||m->sg[m->pc0]&&(m->ctrl&8)){ if(m->scr[o]!=v){ /* the lower half of a character of a head: how long after the beam has left its fourth line? the fifth begins 51 cycles later */
    int q=o-864*pg,d=(int)(m->cyc+4-m->fs)-((q/48*8+3)*51+q%48/2+1); m->sn++; if(d<0||d>=51)m->sbad++; if(d<m->slo)m->slo=d; if(d>m->shi)m->shi=d; if(d<-4||d>54)m->sfar++; m->sh[d<0?0:d>63?63:d]++; }}
   else if(line<8*((o-864*pg)/48+1)&&m->scr[o]!=v){m->tears++;m->tpc=m->pc0;m->tline=line;}}
  m->scr[o]=v;
  if(m->line>0&&m->line<=600&&m->don[0][m->line-1]){ int k=(o-m->da[0][m->line-1]*2)&0x7ff; if(k<48&&m->nl-51+k/2>m->cyc+4)m->cap[0][m->line-1][k]=v; } /* still ahead of the beam on this line */
  return;}
 if((m->ctrl&0x40||!(m->ctrl&0x80))&&a>=0xe800&&a<0xf000){
  if(a==0xe84e){if(v&0x80)m->ier|=v&0x7f;else m->ier&=~v;}
  if(a==0xe845){m->t1=m->cyc+5+(m->io[0x44]|v<<8);m->t1on=m->t1arm=1;m->io[0x47]=v;}
  if(a==0xe844)m->io[0x46]=v; if(a==0xe846)m->io[0x44]=v; if(a==0xe847)m->t1on&=~2;
  if(a==0xe880)m->idx=v; else if(a==0xe881){if(m->idx<18){u8*r=m->crtc;r[m->idx]=v;if(m->ier&&m->fs){int c=(int)((m->cyc+4-m->fs)%(392*51));int*l=&m->lo[m->idx][v],*h=&m->hi[m->idx][v];if(!*l||c<*l)*l=c;if(c>*h)*h=c;}}} else m->io[a&0x7ff]=v; return;}
 if(m->ctrl&0x80){ if(a<0xc000){if(!(m->ctrl&1))m->ext[(m->ctrl&4?0x4000:0)+(a-0x8000)]=v;} else if(!(m->ctrl&2))m->ext[0x8000+(m->ctrl&8?0x4000:0)+(a-0xc000)]=v; } }
u8 peek(M*m,int a){int q=m->irq,o=m->t1on;u8 v=rd(m,a);m->irq=q;m->t1on=o;return v;}
void poke(M*m,int a,int v){wr(m,a,v);}
void setup(M*m,int pc,u64 period){memset(m,0,sizeof *m);m->pc=pc;m->s=0xff;m->p=0x34;m->period=period;m->port=0xff;m->adj=-1;{static const u8 k[14]={49,40,41,15,40,3,25,33,0,7,0,0,16,0};memcpy(m->crtc,k,14);}}
void key(M*m,int row,int bits){m->kb[row&15]=bits;}        /* keys held down in a row of the keyboard */
void port(M*m,int v){m->port=v;}                          /* lines of the user port */
#define NZ(v) (m->p=(m->p&0x7d)|((v)&0x80)|((v)?0:2))
#define PUSH(v) (m->ram[0x100+m->s--]=(v))
#define POP() (m->ram[0x100+ ++m->s])
static u16 rd16(M*m,u16 a){return rd(m,a)|rd(m,a+1)<<8;}
static void adc(M*m,u8 v){ int c=m->p&1,r=m->a+v+c; m->p=(m->p&~0x41)|(r>255)|(((m->a^r)&(v^r)&0x80)?0x40:0); m->a=r; NZ(m->a);}
static void cmpr(M*m,u8 r,u8 v){ int d=r-v; m->p=(m->p&~1)|(d>=0); NZ((u8)d);}
static const u8 CY[256]={
7,6,0,0,0,3,5,0,3,2,2,0,0,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0, 6,6,0,0,3,3,5,0,4,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
6,6,0,0,0,3,5,0,3,2,2,0,3,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0, 6,6,0,0,0,3,5,0,4,2,2,0,5,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0,
0,6,0,0,3,3,3,0,2,0,2,0,4,4,4,0, 2,6,0,0,4,4,4,0,2,5,2,0,0,5,0,0, 2,6,2,0,3,3,3,0,2,2,2,0,4,4,4,0, 2,5,0,0,4,4,4,0,2,4,2,0,4,4,4,0,
2,6,0,0,3,3,5,0,2,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0, 2,6,0,0,3,3,5,0,2,2,2,0,4,4,6,0, 2,5,0,0,0,4,6,0,2,4,0,0,0,4,7,0};
/* runs until a break address is about to be executed (returns 1), `max` cycles are over (0) or an unknown opcode (-1) */
int run(M*m,u64 max){
 u64 end=m->cyc+max; int first=1;
 while(1){
  while(m->cyc>=m->nl)chip(m);
  if(m->t1arm&&m->cyc>=m->t1){ m->t1on|=2; if(m->io[0x4b]&0x40)m->t1+=(m->io[0x46]|m->io[0x47]<<8)+2; else m->t1arm=0; }  /* (io 46, 47: the latches) */
  if((m->irq||(m->ier&0x40&&m->t1on&2))&&!(m->p&4)){
   PUSH(m->pc>>8);PUSH(m->pc);PUSH((m->p&~0x10)|0x20);m->p|=4;m->cyc+=7;
   if(m->ctrl&0x80)m->pc=rd16(m,0xfffe); else {PUSH(m->a);PUSH(m->x);PUSH(m->y);m->pc=rd16(m,0x90);m->cyc+=29;}
   if(m->depth<511){m->tgt[m->depth]=m->pc;m->t0[m->depth]=m->cyc;m->sp0[m->depth++]=m->s;} }
  u16 pc=m->pc0=m->pc; if(m->brk[pc]&&!first)return 1; first=0; if(m->cyc>=end)return 0;
  u8 op=rd(m,pc); int c=CY[op]; if(!c)return -1; u16 ea=0,b; u8 v; int px=0; m->hit[pc]++;
  int lo=op&3,md=op>>2&7,hi=op>>5; int store=(lo==1&&hi==4)||(lo==2&&hi==4)||(lo==0&&hi==4),rmw=lo==2&&hi!=4&&hi!=5;
  m->pc++;
#define IDX(b_,r) (b=(b_),ea=b+(r),px=(b^ea)>>8&1)
  if(lo==1){ switch(md){
    case 0:v=rd(m,m->pc++)+m->x;ea=m->ram[v]|m->ram[(u8)(v+1)]<<8;break; case 1:ea=rd(m,m->pc++);break; case 2:ea=m->pc++;break;
    case 3:ea=rd16(m,m->pc);m->pc+=2;break; case 4:v=rd(m,m->pc++);IDX(m->ram[v]|m->ram[(u8)(v+1)]<<8,m->y);break;
    case 5:ea=(u8)(rd(m,m->pc++)+m->x);break; case 6:IDX(rd16(m,m->pc),m->y);m->pc+=2;break; default:IDX(rd16(m,m->pc),m->x);m->pc+=2;}
   if(px&&!store)c++;
   switch(hi){ case 0:m->a|=rd(m,ea);NZ(m->a);break; case 1:m->a&=rd(m,ea);NZ(m->a);break; case 2:m->a^=rd(m,ea);NZ(m->a);break;
    case 3:adc(m,rd(m,ea));break; case 4:wr(m,ea,m->a);break; case 5:m->a=rd(m,ea);NZ(m->a);break; case 6:cmpr(m,m->a,rd(m,ea));break; default:adc(m,~rd(m,ea));}
  } else if((op&0x1f)==0x10){ static const u8 fl[4]={0x80,0x40,1,2}; int t=!!(m->p&fl[op>>6]); int8_t d=rd(m,m->pc++);
   if(t==(op>>5&1)){c++;b=m->pc;m->pc+=d;if((b^m->pc)>>8)c++;}
  } else if(lo==2&&(md==1||md==3||md==5||md==7||(md==0&&hi==5))){
   int yy=hi==4||hi==5; u8 r=yy?m->y:m->x;
   switch(md){case 0:ea=m->pc++;break;case 1:ea=rd(m,m->pc++);break;case 3:ea=rd16(m,m->pc);m->pc+=2;break;case 5:ea=(u8)(rd(m,m->pc++)+r);break;default:IDX(rd16(m,m->pc),r);m->pc+=2;}
   if(hi==4)wr(m,ea,m->x); else if(hi==5){m->x=rd(m,ea);NZ(m->x);if(px)c++;}
   else { v=rd(m,ea); int cy=m->p&1; switch(hi){case 0:m->p=(m->p&~1)|v>>7;v<<=1;break;case 1:m->p=(m->p&~1)|v>>7;v=v<<1|cy;break;case 2:m->p=(m->p&~1)|(v&1);v>>=1;break;
     case 3:m->p=(m->p&~1)|(v&1);v=v>>1|cy<<7;break;case 6:v--;break;default:v++;} NZ(v);wr(m,ea,v);}
  } else if(lo==0&&hi>=4&&(md==0||md==1||md==3||md==5||md==7)){
   switch(md){case 0:ea=m->pc++;break;case 1:ea=rd(m,m->pc++);break;case 3:ea=rd16(m,m->pc);m->pc+=2;break;case 5:ea=(u8)(rd(m,m->pc++)+m->x);break;default:IDX(rd16(m,m->pc),m->x);m->pc+=2;}
   if(hi==4)wr(m,ea,m->y); else if(hi==5){m->y=rd(m,ea);NZ(m->y);if(px)c++;} else cmpr(m,hi==6?m->y:m->x,rd(m,ea));
  } else switch(op){
   case 0x24:case 0x2c: if(op==0x24)ea=rd(m,m->pc++);else{ea=rd16(m,m->pc);m->pc+=2;} v=rd(m,ea);m->p=(m->p&0x3d)|(v&0xc0)|((v&m->a)?0:2);break;
   case 0x4c:m->pc=rd16(m,m->pc);break; case 0x6c:m->pc=rd16(m,rd16(m,m->pc));break;
   case 0x20:ea=rd16(m,m->pc);b=m->pc+1;PUSH(b>>8);PUSH(b);m->pc=ea;m->calls[ea]++;if(m->depth<511){m->tgt[m->depth]=ea;m->t0[m->depth]=m->cyc;m->sp0[m->depth++]=m->s;}break;
   case 0x60:case 0x40: {if(op==0x40)m->p=POP(); u8 l=POP();m->pc=(l|POP()<<8)+(op==0x60);
     while(m->depth&&m->sp0[m->depth-1]<m->s){m->depth--;m->inc[m->tgt[m->depth]]+=m->cyc+c-m->t0[m->depth];} break;}
   case 0x08:PUSH(m->p|0x30);break;case 0x28:m->p=POP();break;case 0x48:PUSH(m->a);break;case 0x68:m->a=POP();NZ(m->a);break;
   case 0x18:m->p&=~1;break;case 0x38:m->p|=1;break;case 0x58:m->p&=~4;break;case 0x78:m->p|=4;break;case 0xb8:m->p&=~0x40;break;case 0xd8:m->p&=~8;break;
   case 0x88:m->y--;NZ(m->y);break;case 0xa8:m->y=m->a;NZ(m->y);break;case 0xc8:m->y++;NZ(m->y);break;case 0xe8:m->x++;NZ(m->x);break;case 0xca:m->x--;NZ(m->x);break;
   case 0x8a:m->a=m->x;NZ(m->a);break;case 0x98:m->a=m->y;NZ(m->a);break;case 0xaa:m->x=m->a;NZ(m->x);break;case 0x9a:m->s=m->x;break;case 0xba:m->x=m->s;NZ(m->x);break;case 0xea:break;
   case 0x0a:m->p=(m->p&~1)|m->a>>7;m->a<<=1;NZ(m->a);break;case 0x4a:m->p=(m->p&~1)|(m->a&1);m->a>>=1;NZ(m->a);break;
   case 0x2a:v=m->p&1;m->p=(m->p&~1)|m->a>>7;m->a=m->a<<1|v;NZ(m->a);break;case 0x6a:v=m->p&1;m->p=(m->p&~1)|(m->a&1);m->a=m->a>>1|v<<7;NZ(m->a);break;
   default:m->pc=pc;return -1;}
  m->cyc+=c;m->acc[pc]+=c;
 }}
u64 tears(M*m,int*pc,int*line){*pc=m->tpc;*line=m->tline;return m->tears;}
int regs(M*m){return m->pc;}
int span(M*m,int r,int v,int hi){return hi?m->hi[r][v]:m->lo[r][v];}
void swaps(M*m,int a,int b){m->s0=a;m->s1=b;m->slo=999;m->shi=-999;m->sn=m->sbad=m->sfar=m->smiss=0;memset(m->sh,0,sizeof m->sh);}   /* where the code is that changes heads; starts counting */
void swapg(M*m,int a,int b){for(;a<b;a++)m->sg[a]=1;}                /* and the code that changes the gun */
int swapped(M*m,int*o){o[0]=m->slo;o[1]=m->shi;o[2]=(int)(m->sbad+m->smiss);memcpy(o+3,m->sh,sizeof m->sh);return (int)m->sn;}
