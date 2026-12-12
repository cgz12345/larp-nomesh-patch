#define RS "RootConstants(num32BitConstants=40,b0), DescriptorTable(SRV(t0,flags=DESCRIPTORS_VOLATILE)), DescriptorTable(UAV(u0)), UAV(u1), UAV(u2)"
cbuffer Frame : register(b0) {
    float4 a; float2 b; uint width; uint height;
    float4 c; float3 d; uint frame_lo;
    uint frame_hi; uint camera_valid; float camera_near; float camera_tan;
    float4 camera_right; float4 camera_up; float4 camera_forward; float4 camera_at;
    float camera_far; float camera_aspect; uint no_ray; uint time_ms;
};
static const float3 lamp = float3(3.0,0.8,5.0);
static const float3 emission = float3(3.0,0.08,0.025);
float3 ray(uint2 p) {
    float2 ndc = (float2(p)+0.5)/float2(width,height)*2-1;
    return camera_forward.xyz + ndc.x*camera_tan*camera_aspect*camera_right.xyz - ndc.y*camera_tan*camera_up.xyz;
}
#if defined(COMPLEX_SCENE) || defined(INDOOR_SCENE)
float box_hit(float3 o,float3 r,float3 low,float3 high) {
    float3 safe=float3(abs(r.x)<1e-6?1e-6:r.x,abs(r.y)<1e-6?1e-6:r.y,abs(r.z)<1e-6?1e-6:r.z);
    float3 a=(low-o)/safe,b=(high-o)/safe;
    float3 n=min(a,b),f=max(a,b);
    float enter=max(n.x,max(n.y,n.z)),leave=min(f.x,min(f.y,f.z));
    return enter>0.001&&leave>=enter?enter:1000;
}
#endif
float3 hit(uint2 p, out float z, out bool floor_hit, out bool source) {
    float3 r = ray(p);
    float t_floor = r.y < -0.001 ? -camera_at.y/r.y : 1000;
    float t_wall = r.z > 0.001 ? (8-camera_at.z)/r.z : 1000;
    float t_lamp = r.z > 0.001 ? (lamp.z-camera_at.z)/r.z : 1000;
    float3 q = camera_at.xyz + r*t_lamp;
    source = t_lamp > 0 && distance(q.xy,lamp.xy)<0.32 && t_lamp<min(t_floor,t_wall);
    floor_hit = !source && t_floor<t_wall;
    z = source ? t_lamp : min(t_floor,t_wall);
#ifdef COMPLEX_SCENE
    float block=min(box_hit(camera_at.xyz,r,float3(-1.0,0,2.5),float3(-.25,1.7,4.5)),
                    box_hit(camera_at.xyz,r,float3(4,0,4.2),float3(4.6,1.8,5.2)));
    if(block<z){z=block;floor_hit=false;source=false;}
#endif
#ifdef INDOOR_SCENE
    float side = r.x > 0.001 ? (5.0-camera_at.x)/r.x : r.x < -0.001 ? (-5.0-camera_at.x)/r.x : 1000;
    float ceiling = r.y > 0.001 ? (3.3-camera_at.y)/r.y : 1000;
    float back = r.z < -0.001 ? (-2.0-camera_at.z)/r.z : 1000;
    float furniture = min(box_hit(camera_at.xyz,r,float3(-3.1,0,3.0),float3(-1.0,0.8,5.1)),
                          box_hit(camera_at.xyz,r,float3(4.15,0,5.3),float3(4.65,1.9,7.6)));
    float other = min(min(side, ceiling), min(back, furniture));
    if(other < z){z=other;floor_hit=false;source=false;}
#endif
    return camera_at.xyz+r*z;
}
float3 surface_radiance(float3 p,bool fl,bool src) {
    if(src)return emission;
#ifdef INDOOR_SCENE
    float checker=frac(floor(p.x*1.4)*.5+floor(p.z*1.4)*.5)*2;
    float3 base=fl?lerp(float3(.11,.078,.043),float3(.049,.035,.026),checker):float3(.12,.135,.152);
    bool window=abs(p.z-8.0)<.015 && p.x>-3.5 && p.x<-1.4 && p.y>1.2 && p.y<2.65;
    if(window){
        bool mullion=abs(p.x+2.45)<.035 || abs(p.y-1.925)<.035;
        return mullion?float3(.045,.045,.04):float3(.24,.35,.56);
    }
    if(p.y<.805 && p.x>-3.11 && p.x<-0.99 && p.z>2.99 && p.z<5.11)base=float3(.028,.08,.105);
    if(p.x>4.14 && p.x<4.66 && p.z>5.29 && p.z<7.61)base=float3(.14,.072,.036);
    float falloff=0.15+0.85/(1.0+dot(p-lamp,p-lamp)*.12);
    return base*falloff;
#elif defined(COMPLEX_SCENE)
    float stripe=step(.5,frac(p.x*.8+p.z*.18));
    float checker=frac(floor(p.x*1.1)*.5+floor(p.z*1.1)*.5)*2;
    float3 warm=float3(.13,.085,.05),cool=float3(.033,.068,.14);
    float3 color=lerp(warm,cool,fl?checker:stripe);
    float falloff=.45+.55*saturate((p.z+1.0)/8.0);
    return color*falloff;
#else
    return .045;
#endif
}
float source_visibility() {
    float3 delta=lamp-camera_at.xyz;
    float z=dot(delta,camera_forward.xyz);
    float x=dot(delta,camera_right.xyz)/(max(z,0.001)*camera_tan*camera_aspect);
    float y=dot(delta,camera_up.xyz)/(max(z,0.001)*camera_tan);
    return z>0 && max(abs(x),abs(y))<1.0 ? 1.0 : 0.0;
}
float3 reflected_truth(float3 p, bool on_floor) {
    float3 v=normalize(p-camera_at.xyz);
    float3 l=lamp-p;
    float3 r=reflect(v,float3(0,1,0));
    float alignment=saturate(dot(normalize(l),r));
    return on_floor ? emission*pow(alignment,80)*0.4 : 0;
}
#ifdef SCENE_DEPTH
RWTexture2D<float> result : register(u0);
[RootSignature(RS)]
[numthreads(8,8,1)]
void main(uint3 id:SV_DispatchThreadID) {
    if(id.x>=width||id.y>=height)return;
    float z; bool fl,src;
    hit(id.xy,z,fl,src);
    result[id.xy]=saturate((camera_near*camera_far/z-camera_near)/(camera_far-camera_near));
}
#endif
#ifdef SCENE_RADIANCE
RWTexture2D<float3> result : register(u0);
[RootSignature(RS)]
[numthreads(8,8,1)]
void main(uint3 id:SV_DispatchThreadID) {
    if(id.x>=width||id.y>=height)return;
    float z; bool fl,src;
    float3 p=hit(id.xy,z,fl,src);
    result[id.xy]=surface_radiance(p,fl,src);
}
#endif
#ifdef SCENE_COMPOSITE
#define CRS "RootConstants(num32BitConstants=40,b0), DescriptorTable(SRV(t0,numDescriptors=2)), DescriptorTable(UAV(u0,numDescriptors=2))"
Texture2D<uint> diffuse : register(t0);
Texture2D<float3> fallback : register(t1);
RWTexture2D<float4> actual : register(u0);
RWTexture2D<float4> truth : register(u1);
float3 unpack_rgb(uint p) {
    return float3(p&511,(p>>9)&511,(p>>18)&511)*exp2(float(p>>27)-24);
}
[RootSignature(CRS)]
[numthreads(8,8,1)]
void main(uint3 id:SV_DispatchThreadID) {
    if(id.x>=width||id.y>=height)return;
    float z; bool fl,src;
    float3 p=hit(id.xy,z,fl,src);
    float3 base=surface_radiance(p,fl,src);
    float3 ideal=reflected_truth(p,fl);
    float3 miss=fallback[id.xy/2];
    float3 spec=fl ? lerp(miss,ideal,source_visibility()) : 0;
    float3 gi=unpack_rgb(diffuse[id.xy]);
#if defined(BASE_ONLY)
    actual[id.xy]=float4(base,0);
#elif defined(FALLBACK_ONLY)
    actual[id.xy]=float4(base+gi+(fl?miss:0),fl?miss.r-miss.g:0);
#else
    actual[id.xy]=float4(base+gi+spec,fl ? spec.r-spec.g : 0);
#endif
    truth[id.xy]=float4(base+gi+ideal,fl ? ideal.r-ideal.g : 0);
}
#endif
