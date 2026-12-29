#import <AppKit/AppKit.h>
#import <QuartzCore/QuartzCore.h>
#import <Metal/Metal.h>
#include <atomic>

// Premultiplied source pixels. Interpolate motion in both directions with
// a small inverse-warp refinement. Never expose an empty intermediate surface.
static const char *source = R"MSL(
#include <metal_stdlib>
using namespace metal;
struct Out {float4 position [[position]]; float2 uv;};
vertex Out vert(uint i [[vertex_id]]) {
    float2 coord=float2((i<<1)&2,i&2);
    return {float4(coord*float2(2,-2)+float2(-1,1),0,1),coord};
}
fragment float4 interp(Out in [[stage_in]], texture2d<float> a [[texture(0)]],
 texture2d<float> b [[texture(1)]],texture2d<float> motion [[texture(2)]],
 constant float *p [[buffer(0)]]) {
    constexpr sampler s(filter::linear,address::clamp_to_zero);
    float2 uv=float2(dot(float3(in.uv,1),float3(p[1],p[2],p[3])),
                     dot(float3(in.uv,1),float3(p[4],p[5],p[6])));
    float t=p[0];
    if (t<=0.0001) return a.sample(s,uv);
    float k=127.0/(4.0*256.0);
    float4 v=motion.sample(s,uv)*k;
    float2 x=uv-v.xy*t, y=uv-v.zw*(1-t);
    float2 va=motion.sample(s,x).xy*k, vb=motion.sample(s,y).zw*k;
    float2 velocity=(va-vb)*0.5;
    float confidence=1.0-smoothstep(.004,.045,length(va+vb));
    x=uv-t*mix((v.xy+va)*0.5,velocity,confidence);
    y=uv-(1-t)*mix((v.zw+vb)*0.5,-velocity,confidence);
    float4 ca=a.sample(s,x),cb=b.sample(s,y);
    float weight=mix(smoothstep(0.0,1.0,t),t,confidence);
    return mix(ca,cb,weight);
}
)MSL";
typedef void (*FrameFn)(double);
@interface PetMotion : NSObject {
@public
    __weak NSView *view;
    CAMetalLayer *layer;
    CADisplayLink *link;
    id<MTLCommandQueue> queue;
    id<MTLRenderPipelineState> pipeline;
    id<MTLTexture> first,second,field;
    FrameFn step;
    float params[7];
    double startTime,lastTime;
    int samples;
    std::atomic<int> fps,shown,missed;
    bool rendering;
}
@end
@implementation PetMotion
-(void)frame:(CADisplayLink*)sender {
    if(rendering || !view.window.visible || !step) return;
    rendering=true;
    @autoreleasepool {
        step(sender.targetTimestamp-CACurrentMediaTime());
        if(!first || sender.paused){rendering=false;return;}
        CGRect bounds=view.bounds;
        CGFloat r=view.window.backingScaleFactor;
        CGSize size=CGSizeMake(round(bounds.size.width*r),round(bounds.size.height*r));
        if(!CGSizeEqualToSize(size,layer.drawableSize) || !CGRectEqualToRect(layer.frame,bounds)){
            [CATransaction begin]; [CATransaction setDisableActions:YES];
            layer.frame=bounds;layer.contentsScale=r;layer.drawableSize=size;
            [CATransaction commit];
        }
        id<CAMetalDrawable> dst=[layer nextDrawable];
        if(dst){
            MTLRenderPassDescriptor *pass=[MTLRenderPassDescriptor renderPassDescriptor];
            pass.colorAttachments[0].texture=dst.texture;
            pass.colorAttachments[0].loadAction=MTLLoadActionDontCare;
            pass.colorAttachments[0].storeAction=MTLStoreActionStore;
            id<MTLCommandBuffer> cmd=[queue commandBuffer];
            id<MTLRenderCommandEncoder> enc=[cmd renderCommandEncoderWithDescriptor:pass];
            [enc setRenderPipelineState:pipeline];
            [enc setFragmentTexture:first atIndex:0];
            [enc setFragmentTexture:second atIndex:1];
            [enc setFragmentTexture:field atIndex:2];
            [enc setFragmentBytes:params length:sizeof(params) atIndex:0];
            [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
            [enc endEncoding];
            [dst addPresentedHandler:^(id<MTLDrawable> d) {
                double stamp=d.presentedTime;
                if(stamp<=0){self->missed++;return;}
                @synchronized(self) {
                    if(stamp<=self->lastTime)return;
                    self->shown++;
                    if(!self->startTime || stamp-self->lastTime>0.5){
                        self->startTime=stamp; self->samples=0;
                    } else self->samples++;
                    self->lastTime=stamp;
                    double dt=stamp-self->startTime;
                    if(dt>=1.5){
                        self->fps=round(10*self->samples/dt);
                        self->samples=0;self->startTime=stamp;
                    }
                }
            }];
            [cmd presentDrawable:dst];[cmd commit];
        }
    }
    rendering=false;
}
@end
static id<MTLTexture> upload(PetMotion *o,void *p,int n,MTLPixelFormat fmt){
    MTLTextureDescriptor *d=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:fmt width:n height:n mipmapped:NO];
    d.storageMode=MTLStorageModeShared;d.usage=MTLTextureUsageShaderRead;
    id<MTLTexture> tx=[o->layer.device newTextureWithDescriptor:d];
    [tx replaceRegion:MTLRegionMake2D(0,0,n,n) mipmapLevel:0 withBytes:p bytesPerRow:n*4];
    return tx;
}
extern "C" void *petCreate(void *ptr,FrameFn fn) {
    NSView *v=(__bridge NSView*)ptr;
    if(!v.window || !v.layer)return nullptr;
    id<MTLDevice> gpu=MTLCreateSystemDefaultDevice();
    if(!gpu)return nullptr;
    NSError *error=nil;
    id<MTLLibrary> lib=[gpu newLibraryWithSource:[NSString stringWithUTF8String:source] options:nil error:&error];
    if(!lib){NSLog(@"%@",error);return nullptr;}
    MTLRenderPipelineDescriptor *pd=[MTLRenderPipelineDescriptor new];
    pd.vertexFunction=[lib newFunctionWithName:@"vert"];pd.fragmentFunction=[lib newFunctionWithName:@"interp"];
    pd.colorAttachments[0].pixelFormat=MTLPixelFormatBGRA8Unorm;
    PetMotion *o=[PetMotion new];
    o->pipeline=[gpu newRenderPipelineStateWithDescriptor:pd error:&error];
    if(!o->pipeline){NSLog(@"%@",error);return nullptr;}
    o->view=v; o->step=fn;o->queue=[gpu newCommandQueue];
    CAMetalLayer *l=[CAMetalLayer layer];l.device=gpu;l.opaque=NO;l.pixelFormat=MTLPixelFormatBGRA8Unorm;
    l.frame=v.bounds;l.contentsScale=v.window.backingScaleFactor;l.zPosition=100;
    l.backgroundColor=NSColor.clearColor.CGColor;
    l.displaySyncEnabled=YES;l.maximumDrawableCount=3;
    o->layer=l;
    [v.layer addSublayer:l];
    CADisplayLink *dl=[v displayLinkWithTarget:o selector:@selector(frame:)];
    dl.preferredFrameRateRange=CAFrameRateRangeMake(120,120,120);
    o->link=dl;
    [dl addToRunLoop:[NSRunLoop mainRunLoop] forMode:NSRunLoopCommonModes];
    return (__bridge_retained void*)o;
}
extern "C" void petPixels(void *p,void *a,void *b,void *f,int n){
    PetMotion *o=(__bridge PetMotion*)p;
    o->first= a?upload(o,a,n,MTLPixelFormatBGRA8Unorm):o->second;
    o->second= b?upload(o,b,n,MTLPixelFormatBGRA8Unorm):o->first;
    o->field=upload(o,f,128,MTLPixelFormatRGBA8Snorm);
}
extern "C" void petTransform(void *p, float *v){
    PetMotion *o=(__bridge PetMotion*)p;
    memcpy(o->params,v,sizeof(o->params));
}
extern "C" void petPause(void *p,int pause){
    PetMotion *o=(__bridge PetMotion*)p;
    o->link.paused=pause;
    [CATransaction begin];[CATransaction setDisableActions:YES];o->layer.hidden=pause;[CATransaction commit];
}
extern "C" void petStats(void *p,int *out){
    PetMotion *o=(__bridge PetMotion*)p;
    out[0]=o->fps.load();out[1]=o->shown.load();out[2]=o->missed.load();
}
extern "C" void petEnd(void *p){
    PetMotion *o=(__bridge_transfer PetMotion*)p;
    [o->link invalidate];o->step=nullptr;
    [o->layer removeFromSuperlayer];
}
