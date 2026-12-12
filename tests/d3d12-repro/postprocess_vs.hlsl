struct Output {
    float4 pos : SV_Position;
    float4 tc0 : TEXCOORD0;
    float tc1 : TEXCOORD1;
};
Output main(uint id : SV_VertexID) {
    Output o;
    float2 uv = float2((id << 1) & 2, id & 2);
    o.pos = float4(uv * float2(2,-2) + float2(-1,1),0,1);
    o.tc0 = float4(uv,1,0);
    o.tc1 = 0;
    return o;
}
