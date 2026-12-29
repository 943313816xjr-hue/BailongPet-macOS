#include <algorithm>
#include <cstdint>
#include <vector>
#include <cmath>

static inline float ramp(float x) {
    x=std::clamp(x,0.f,1.f);
    return x*x*(3.f-2.f*x);
}
// Clean the coverage and colour of the outer contour before premultiplication.
// Keep the original WebM and the colours of the opaque interior untouched.
extern "C" void cleanEdges(uint8_t *rgba,int n) {
    const int N=n*n;
    if(n<16)return;
    thread_local std::vector<uint8_t> a,src;
    thread_local std::vector<uint16_t> h;
    a.resize(N);src.assign(rgba,rgba+N*4);h.resize(N);
    for(int i=0;i<N;i++)a[i]=src[4*i+3];
    for(int i=2;i<N-2;++i)
        h[i]=a[i-2]+4*a[i-1]+6*a[i]+4*a[i+1]+a[i+2];
    for(int i=2*n+2;i<N-2*n-2;i++){
        int z=h[i-n*2]+4*h[i-n]+6*h[i]+4*h[i+n]+h[i+n*2];
        uint8_t *p=rgba+4*i;
        if(z>=65280)continue;
        if(z<31*256){p[3]=0;continue;}
        if(z>=251*256 && a[i]>247){p[3]=255;continue;}
        if(i%n<2||i%n>=n-2)continue;
        // Rebuild a smooth subpixel silhouette from a 5x5 coverage filter.
        float smoothed=z/256.f;
        float coverage=ramp((smoothed-42.f)/196.f);
        if(!coverage){p[3]=0;continue;}
        p[3]=uint8_t(255.f*coverage+.5f);
        // VP9 chroma in transparent texels can be very bright. Estimate the
        // stroke from fully covered dark neighbours, never from the matte.
        float edge=1.f-ramp((smoothed-155.f)/94.f);
        if(edge<.001f)continue;
        float r=45*3,g=34*3,b=80*3,weights=3;
        int maxAlpha=0;
        float lr=0,lg=0,lb=0,lw=0;
        for(int dy=-2;dy<=2;++dy)for(int dx=-2;dx<=2;++dx){
            int j=i+dy*n+dx;
            maxAlpha=std::max(maxAlpha,int(a[j]));
            if(a[j]<222)continue;
            const uint8_t *q=src.data()+4*j;
            if(q[1]>112 && abs(int(q[0])-int(q[1]))<55 && abs(int(q[2])-int(q[1]))<65){
                float support=(3-abs(dx))*(3-abs(dy));
                lr+=support*q[0];lg+=support*q[1];lb+=support*q[2];lw+=support;
            }
            if(q[1]>100 || q[2]<q[1]+8 || q[2]>q[1]+88 || q[0]>q[1]+45 || q[0]+16<q[1])continue;
            float w=(3-abs(dx))*(3-abs(dy));
            r+=w*q[0];g+=w*q[1];b+=w*q[2];weights+=w;
        }
        // Suppress weak, unsupported dots. Bright effects (feathers, sparks)
        // use their local highlights rather than the darker outline palette.
        if(maxAlpha<165)p[3]=uint8_t(p[3]*ramp((maxAlpha-80.f)/85.f)+.5f);
        if(lw>0){
            float t=ramp((lw-6)/12.f)*ramp((lg-lb+4*lw)/(12.f*lw))*ramp((15-weights)/12.f);
            r=r*(1-t)+t*weights*lr/lw;
            g=g*(1-t)+t*weights*lg/lw;
            b=b*(1-t)+t*weights*lb/lw;
        }
        float amount=edge*(.92f+.08f*(1-coverage));
        p[0]=uint8_t(p[0]*(1-amount)+amount*r/weights+.5f);
        p[1]=uint8_t(p[1]*(1-amount)+amount*g/weights+.5f);
        p[2]=uint8_t(p[2]*(1-amount)+amount*b/weights+.5f);
    }
}
