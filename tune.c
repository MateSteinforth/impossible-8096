// looks for the proportions of the monsters that the PET characters can show best. usage: tune seconds kind rows split seed (see tune.py)
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include "tune_g.h"
enum{B,HW,EG,EW,EH,ES,HX,HY,DX,DY,NP};
static const char*NM[]={"b","hw","eg","ew","eh","es","hx","hy","dx","dy"};
static int kind,n,split,W; static double HEADN[]={0,0,.62,.56,.50,.46,.43,.41,.40}; static int SZ[]={0,0,4,5,6,7,9,9,11};
static double seg(double x,double y,double x0,double y0,double x1,double y1,double*q){double dx=x1-x0,dy=y1-y0,L=dx*dx+dy*dy; *q=L?fmax(0,fmin(1,((x-x0)*dx+(y-y0)*dy)/L)):0; return hypot(x-x0-*q*dx,y-y0-*q*dy);}
static double demon(double u,double v,double*p){
  double b=p[B],w=v/b,q,d; for(int s=-1;s<2;s+=2){ d=seg(u,v*1.5,s*.34,b*.6,s*p[HX],b*p[HY],&q); if(d<.12-.03*q)return 1; d=seg(u,v*1.5,s*p[HX],b*p[HY],s*(p[HX]-.06),0,&q); if(d<.09*(1-q*.85))return 1; }
  double a=w<1?p[HW]-.20*fmax(0,w-.55)/.45:0;
  if(b*.2<v&&v<b&&fabs(u)<a*(w>.34?1:.8)){ double e=fabs(u)-p[EG],y=w-.5; if(fabs(e)<p[EW]&&fabs(y+e*p[ES])<p[EH])return 0; if(n>4&&fabs(u)<.25&&.745<w&&w<.885)return 0; return 1; }
  if(b*.9<v&&v<b*1.05&&fabs(u)<.22)return 1;
  double l[3][2]={{.42,b+.06},{.74,b+.17},{.80,b+.36}}; for(int s=-1;s<2;s+=2){ if(hypot(u*s-l[2][0],(v-l[2][1])*1.5)<.13)return 1; for(int i=0;i<2;i++)if(seg(u*s,v*1.5,l[i][0],l[i][1]*1.5,l[i+1][0],l[i+1][1]*1.5,&q)<.10)return .5; }
  if(b<v&&v<.74&&fabs(u)<.44-(v-b)*.5)return .5; return -1; }
static double guard(double u,double v,double*p){
  double b=p[B],w=v/b,x=u/p[HW],y=(w-.52)/.52,q; if(w<p[HY]+.08&&x*x+y*y<1)return 1; if(p[HY]<w&&w<p[HY]+.12&&fabs(u)<p[HX])return 1;
  if(p[HY]+.12<=w&&w<.84&&fabs(u)<.38)return (fabs(fabs(u)-p[EG])<p[EW]&&fabs(w-p[HY]-.23)<p[EH])||fabs(u)>.30; if(.84<=w&&w<1.02&&fabs(u)<.30)return 1;
  double g=b+.2,d=seg(u,v*1.5,-.8,(g-.13)*1.5,.55,(g+.1)*1.5,&q); if(d<.075)return 1; if(d<.14)return 0;
  for(int s=-1;s<2;s+=2){ double l[3][2]={{.44,b+.08},{.66,b+.22},{s>0?.40:.50,b+.30}}; for(int i=0;i<2;i++)if(seg(u*s,v*1.5,l[i][0],l[i][1]*1.5,l[i+1][0],l[i+1][1]*1.5,&q)<.11)return 1; }
  if(b<v&&v<.72&&fabs(u)<.46-(v-b)*.25)return .5; return -1; }
static int feats(double P[8][8],int h,double*o){ int c=0; for(int y=0;y<h;y++)for(int x=0;x<8;x++)o[c++]=P[y][x]*(h==4?.8:.45); static const int S[4][2]={{2,2},{4,2},{4,4},{8,4}}; static const double K[4]={1.6,1.3,1.6,1.1};
  for(int k=0;k<4;k++){int w=S[k][0],g=S[k][1]; for(int y=0;y+g<=h;y+=g)for(int x=0;x<8;x+=w){double s=0; for(int j=0;j<g;j++)for(int i=0;i<w;i++)s+=P[y+j][x+i]; o[c++]=s/(w*g)*K[k]*sqrt(w*g)*.7;}} return c; }
static double F[3][256][128]; static int NF[3],ok[3][256],mir[3][256]; static const int PA[3][2]={{0,8},{0,4},{4,4}};
static double T[24][96],O[24][96];
static double err1(double*p,int split);
static double err(double*p){ return n==8?err1(p,0)*.5+err1(p,1):err1(p,split); }
static double err1(double*p,int split){
  int rows=ceil(HEADN[n]*n-.3); if(rows<1)rows=1; if(rows>3)rows=3; double tot=0;
  for(int y=0;y<rows*8;y++)for(int x=0;x<W*8;x++){ double s=0;int c=0; for(int i=0;i<3;i++)for(int j=0;j<3;j++){double v=(kind?guard:demon)((x+(i+.5)/3)/(W*8)*2-1-p[DX]*2/W,(y+(j+.5)/3)/(n*8)-p[DY]/n,p); if(v>=0){s+=v;c++;}} T[y][x]=s/9; O[y][x]=c>=3&&s/9<.3; }
  for(int r=0;r<rows;r++)for(int a=split?1:0;a<(split?3:1);a++){ int h=PA[a][1],y0=r*8+PA[a][0]; double q[12][128],k[12],D[12][256];
    for(int c=0;c<W;c++){ double P[8][8]; k[c]=0; for(int y=0;y<h;y++)for(int x=0;x<8;x++){P[y][x]=T[y0+y][c*8+x]; k[c]+=O[y0+y][c*8+x];} k[c]=1+5*k[c]/h/8; feats(P,h,q[c]); for(int g=0;g<256;g++){ if(!ok[a][g]){D[c][g]=1e9;continue;} double e=0; for(int i=0;i<NF[a];i++){double z=q[c][i]-F[a][g][i];e+=z*z;} D[c][g]=e; } }
    for(int c=(n==8&&split)?3:0;c<=W-1-c;c++){ int m=W-1-c; double e=1e9; int sy=c!=m; for(int y=0;y<h&&sy;y++)for(int x=0;x<8;x++)if(fabs(T[y0+y][c*8+x]-T[y0+y][W*8-1-c*8-x])>=.12){sy=0;break;}
      if(c==m){ for(int g=0;g<256;g++)e=fmin(e,D[c][g]); tot+=e*k[c]; }
      else if(sy){ for(int g=0;g<256;g++)if(mir[a][g]>=0)e=fmin(e,D[c][g]+D[m][mir[a][g]]); tot+=e*(k[c]+k[m])/2; }
      else { double f=1e9; for(int g=0;g<256;g++)e=fmin(e,D[c][g]),f=fmin(f,D[m][g]); tot+=e*k[c]+f*k[m]; } } }
  return tot/rows; }
static double rnd(void){return rand()/(RAND_MAX+1.0);} static double gs(void){return sqrt(-2*log(1-rnd()))*cos(6.2831853*rnd());}
int main(int c,char**v){ double sec=atof(v[1]); kind=atoi(v[2]); n=atoi(v[3]); split=atoi(v[4]); W=SZ[n]; srand(kind*100+n*10+split+1000*atoi(v[5]));
  for(int a=0;a<3;a++){ int h=PA[a][1]; for(int g=0;g<256;g++){ double P[8][8]; for(int y=0;y<h;y++)for(int x=0;x<8;x++)P[y][x]=GL[g][PA[a][0]+y]>>(7-x)&1; NF[a]=feats(P,h,F[a][g]); ok[a][g]=a?1:OK[g]; }
    for(int g=0;g<256;g++){ int be=99,b=-1; for(int d=0;d<256;d++)if(ok[a][d]){int e=0; for(int y=0;y<h;y++)for(int x=0;x<8;x++)e+=(GL[g][PA[a][0]+y]>>(7-x)&1)!=(GL[d][PA[a][0]+y]>>x&1); if(e<be)be=e,b=d;} mir[a][g]=ok[a][g]&&be<=h/2?b:-1; } }
  double h=HEADN[n]*(kind?.92:1);
  double R[2][NP][2]={{{h*.9,h*1.12},{.44,.60},{.17,.34},{.09,.19},{.09,.17},{0,1},{.54,.82},{.25,.46},{0,0},{-.25,.25}},{{h*.9,h*1.15},{.38,.54},{.13,.22},{.06,.11},{.05,.10},{0,0},{.48,.72},{.40,.56},{0,0},{-.2,.2}}};
  double p0[2][NP]={{h,.5,.235,.14,.11,.5,.66,.36,0,0},{h,.44,.16,.085,.07,0,.52,.50,0,0}},best[NP],p[NP]; memcpy(best,p0[kind],sizeof best); double be=err(best),e0=be; int k=0; clock_t t=clock();
  for(double f;(f=(double)(clock()-t)/CLOCKS_PER_SEC/sec)<1;k++){ for(int i=0;i<NP;i++){double*r=R[kind][i]; p[i]=f<.5?r[0]+rnd()*(r[1]-r[0]):rnd()<.5?fmin(r[1],fmax(r[0],best[i]+gs()*(r[1]-r[0])*.25*(1.05-f))):best[i];}
    if(!kind&&n==8&&(p[EH]<.13||p[EW]<.13||p[ES]<.35))continue; if(!kind&&(p[EG]-p[EW]<.07||p[EW]*p[EH]<.0125||p[EG]+p[EW]>p[HW]-.07||p[HX]<p[HW]+.05))continue; if(kind&&(p[EG]-p[EW]<.06||p[EG]+p[EW]>.29||p[HX]<p[HW]+.07))continue;
    double e=err(p); if(e<be)be=e,memcpy(best,p,sizeof p); }
  fprintf(stderr,"%s %d rows, %s: error %.0f -> %.0f after %d tries\n",kind?"guard":"demon",n,split?"two to a cell":"whole",e0,be,k);
  printf(" ('%s',%d,%d):dict(",kind?"guard":"demon",n,split); for(int i=0,z=0;i<NP;i++)if(i!=DX&&!(kind&&i==ES))printf("%s%s=%.3f",z++?",":"",NM[i],best[i]); printf("),\n"); }
