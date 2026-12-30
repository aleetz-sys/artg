// Piecewise linear colour interpolation and Jacobi relaxation for a triangular gradient mesh.
#include <cstdint>
#include <cmath>
#include <algorithm>
using std::min; using std::max;
extern "C" void paint(int w,int h, int n, int *tri, float *canvas, float *colour, float *goal, float *step){
 for(int i=0;i<n;++i){
  int a=tri[3*i],b=tri[3*i+1],c=tri[3*i+2];
  int xa=a%w,xb=b%w,xc=c%w, ya=a/w,yb=b/w,yc=c/w;
  int L=min(xa,min(xb,xc)),R=max(xa,max(xb,xc)),T=min(ya,min(yb,yc)),B=max(ya,max(yb,yc));
  int d=(yb-yc)*(xa-xc)+(xc-xb)*(ya-yc);
  if(!d)continue;
  if(d<0){std::swap(a,b);std::swap(xa,xb);std::swap(ya,yb);d=-d;}
  float inv=1.f/d;
  for(int y=T;y<=B;++y){
   int p=(yb-yc)*(L-xc)+(xc-xb)*(y-yc),q=(yc-ya)*(L-xc)+(xa-xc)*(y-yc);
   for(int x=L;x<=R;++x,p+=yb-yc,q+=yc-ya){
    if(p<0||q<0||q+p>d)continue;
    int j=3*(y*w+x); float u=p*inv,v=q*inv,s=1-u-v;
    for(int k=0;k<3;++k){
     float f=colour[3*a+k]*u+colour[3*b+k]*v+colour[3*c+k]*s;
     if(!step)canvas[j+k]=f;
     else{
      float e=goal[j+k]-f;
      step[4*a+k]+=u*e;step[4*b+k]+=v*e;step[4*c+k]+=s*e;
     }
    }
    if(step){step[4*a+3]+=u;step[4*b+3]+=v;step[4*c+3]+=s;}
   }
  }
 }
}
