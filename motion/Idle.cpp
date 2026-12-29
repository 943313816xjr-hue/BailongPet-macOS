#include <algorithm>
#include <cstdint>
#include <vector>
#include <cmath>
// The two base loops have no detached accessories. Remove floating matte
// components while keeping the translucent rim around the main silhouette.
extern "C" void isolateIdle(uint8_t *p,int n) {
    const int count=n*n;
    std::vector<uint8_t> mask(count);
    std::vector<int> q;q.reserve(count/2);
    int seed=n*(n/2)+n/2;
    if(p[seed*4+3]<128)return;
    mask[seed]=1;q.push_back(seed);
    for(size_t k=0;k<q.size();++k){
        int i=q[k];
        if(i<n||i>=count-n||i%n==0||i%n==n-1)continue;
        for(int dy=-n;dy<=n;dy+=n)for(int dx=-1;dx<=1;++dx){
            int j=i+dy+dx;
            if(mask[j] || p[j*4+3]<100)continue;
            mask[j]=1;q.push_back(j);
        }
    }
    if(q.size()<size_t(count/6))return;
    for(int i=0;i<count;i++){
        auto &a=p[4*i+3];
        if(mask[i]||!a)continue;
        if(a>=100 || i<2*n+2 || i>=count-2*n-2){a=0;continue;}
        bool keep=false;
        for(int dy=-n;dy<=n;dy+=n)for(int dx=-1;dx<=1;dx++)keep|=mask[i+dy+dx];
        if(!keep)a=0;
    }
}
struct Sample {float c[4]={};};
// Cubic reconstruction preserves eyelashes and fine lines in a repaired frame.
static inline void cubic(float t,float w[4]){
    float t2=t*t,t3=t2*t;
    w[0]=-.5f*t+t2-.5f*t3;
    w[1]=1.f-2.5f*t2+1.5f*t3;
    w[2]=.5f*t+2*t2-1.5f*t3;
    w[3]=.5f*(t3-t2);
}
static inline Sample sample(const uint8_t *p,int n,float x,float y){
    x=std::clamp(x,1.f,float(n-3));y=std::clamp(y,1.f,float(n-3));
    int ix=int(x),iy=int(y);float wx[4],wy[4];
    cubic(x-ix,wx);cubic(y-iy,wy);
    Sample out;
    for(int v=0;v<4;v++)for(int u=0;u<4;u++){
        const auto *a=p+4*((iy+v-1)*n+ix+u-1);
        float w=wx[u]*wy[v]*a[3];
        for(int j=0;j<3;j++)out.c[j]+=a[j]*w;
        out.c[3]+=w;
    }
    return out;
}
static inline float vel(const int16_t *f,int n,float x,float y,int k){
    x=std::clamp((x+.5f)*256.f/n-.5f,0.f,254.999f);
    y=std::clamp((y+.5f)*256.f/n-.5f,0.f,254.999f);
    int u=int(x),v=int(y);x-=u;y-=v;
    f+=4*(v*256+u)+k;
    return ((1-y)*((1-x)*f[0]+x*f[4])+y*((1-x)*f[1024]+x*f[1028]))*n/(512.f*128.f);
}
// Motion-compensated repair across the short corrupt bursts at source cadence.
// Interpolate in premultiplied space to avoid transparent colour bleeding.
extern "C" void bridgeIdle(uint8_t *dst,const uint8_t *a,const uint8_t *b,const int16_t *flow,int n,float t){
    for(int y=0;y<n;y++)for(int x=0;x<n;x++,dst+=4){
        float ax=x,ay=y,bx=x,by=y;
        for(int k=0;k<3;k++){
            float dx=vel(flow,n,ax,ay,0),dy=vel(flow,n,ax,ay,1);
            float rx=vel(flow,n,bx,by,2),ry=vel(flow,n,bx,by,3);
            ax=x-t*dx;ay=y-t*dy;bx=x-(1-t)*rx;by=y-(1-t)*ry;
        }
        Sample u=sample(a,n,ax,ay),v=sample(b,n,bx,by);
        float alpha=(1-t)*u.c[3]+t*v.c[3];
        dst[3]=std::clamp(int(alpha+.5f),0,255);
        for(int j=0;j<3;j++)dst[j]=alpha<.5f?0:std::clamp(int(((1-t)*u.c[j]+t*v.c[j])/alpha+.5f),0,255);
    }
}

// Extra idle scenes contain legitimate particles. Only drop tiny isolated
// components unsupported by both neighbouring frames, on known burst frames.
extern "C" void clearTransient(uint8_t *p,const uint8_t *prev,const uint8_t *next,int n){
    const int count=n*n;
    std::vector<uint8_t> seen(count);
    std::vector<int> q;q.reserve(count/2);
    for(int i=0;i<count;i++){
        if(seen[i] || p[i*4+3]<=15)continue;
        q.clear();q.push_back(i);seen[i]=1;
        for(size_t k=0;k<q.size();++k){
            int v=q[k];
            if(v<n||v>=count-n||v%n==0||v%n==n-1)continue;
            for(int dy=-n;dy<=n;dy+=n)for(int dx=-1;dx<=1;dx++){
                int j=v+dy+dx;
                if(seen[j]||p[j*4+3]<=15)continue;
                seen[j]=1;q.push_back(j);
            }
        }
        if(q.size()>size_t(std::max(10,n*n/4096)))continue;
        int shared=0;
        for(int v:q){
            if(v<2*n+2 || v>=count-2*n-2)continue;
            bool found=false;
            for(int dy=-2*n;dy<=2*n;dy+=n)for(int dx=-2;dx<=2;++dx){
                int j=4*(v+dy+dx)+3;
                if(prev[j]>=60 || next[j]>=60)found=true;
            }
            if(found)shared++;
        }
        if(2*shared>=int(q.size()))continue;
        for(int v:q){
            p[4*v+3]=0;
            if(v<=n||v>=count-n-1)continue;
            for(int dy=-n;dy<=n;dy+=n)for(int dx=-1;dx<=1;++dx){
                auto &a=p[4*(v+dy+dx)+3];
                if(a<=15)a=0;
            }
        }
    }
}
