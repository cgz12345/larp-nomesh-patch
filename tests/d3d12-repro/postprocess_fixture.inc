static int postprocess_fixture(ID3D12Device* dev, ID3D12InfoQueue* info, const char* vsPath, const char* psPath, const char* hdrPath, const char* outPath) {
    constexpr UINT width=256, height=144, count=width*height*4;
    auto vs=read(vsPath), ps=read(psPath), hdr=read(hdrPath);
    if(hdr.size()!=32ull*count*sizeof(float)) throw std::runtime_error("HDR input size");
    D3D12_ROOT_PARAMETER1 params[3]{};
    params[0].ParameterType=D3D12_ROOT_PARAMETER_TYPE_32BIT_CONSTANTS;
    params[0].Constants={0,0,12};
    for(UINT i=1;i<3;++i) {
        params[i].ParameterType=D3D12_ROOT_PARAMETER_TYPE_SRV;
        params[i].Descriptor={251+i,1,D3D12_ROOT_DESCRIPTOR_FLAG_DATA_VOLATILE};
    }
    D3D12_STATIC_SAMPLER_DESC samplers[3]{};
    for(UINT i=0;i<3;++i) {
        auto &s=samplers[i];
        s.Filter=D3D12_FILTER_MIN_MAG_MIP_LINEAR;
        s.AddressU=s.AddressV=s.AddressW=D3D12_TEXTURE_ADDRESS_MODE_CLAMP;
        s.MaxAnisotropy=1; s.ComparisonFunc=D3D12_COMPARISON_FUNC_ALWAYS;
        s.MaxLOD=D3D12_FLOAT32_MAX; s.ShaderRegister=i;
        s.ShaderVisibility=D3D12_SHADER_VISIBILITY_PIXEL;
    }
    D3D12_VERSIONED_ROOT_SIGNATURE_DESC rs{};
    rs.Version=D3D_ROOT_SIGNATURE_VERSION_1_1;
    rs.Desc_1_1={3,params,3,samplers,D3D12_ROOT_SIGNATURE_FLAG_CBV_SRV_UAV_HEAP_DIRECTLY_INDEXED};
    ComPtr<ID3DBlob> blob, errors;
    check(D3D12SerializeVersionedRootSignature(&rs,&blob,&errors),"post root serialize");
    ComPtr<ID3D12RootSignature> root;
    check(dev->CreateRootSignature(0,blob->GetBufferPointer(),blob->GetBufferSize(),IID_PPV_ARGS(&root)),"post root");
    D3D12_GRAPHICS_PIPELINE_STATE_DESC p{};
    p.pRootSignature=root.Get(); p.VS={vs.data(),vs.size()}; p.PS={ps.data(),ps.size()};
    auto& blend=p.BlendState.RenderTarget[0];
    blend.SrcBlend=blend.SrcBlendAlpha=D3D12_BLEND_ONE;
    blend.DestBlend=blend.DestBlendAlpha=D3D12_BLEND_ZERO;
    blend.BlendOp=blend.BlendOpAlpha=D3D12_BLEND_OP_ADD;
    blend.LogicOp=D3D12_LOGIC_OP_NOOP; blend.RenderTargetWriteMask=D3D12_COLOR_WRITE_ENABLE_ALL;
    p.SampleMask=UINT_MAX; p.RasterizerState.FillMode=D3D12_FILL_MODE_SOLID;
    p.RasterizerState.CullMode=D3D12_CULL_MODE_NONE; p.RasterizerState.DepthClipEnable=TRUE;
    p.DepthStencilState.DepthWriteMask=D3D12_DEPTH_WRITE_MASK_ZERO;
    p.DepthStencilState.DepthFunc=D3D12_COMPARISON_FUNC_ALWAYS;
    p.DepthStencilState.FrontFace={D3D12_STENCIL_OP_KEEP,D3D12_STENCIL_OP_KEEP,D3D12_STENCIL_OP_KEEP,D3D12_COMPARISON_FUNC_ALWAYS};
    p.DepthStencilState.BackFace=p.DepthStencilState.FrontFace;
    p.PrimitiveTopologyType=D3D12_PRIMITIVE_TOPOLOGY_TYPE_TRIANGLE;
    p.NumRenderTargets=1; p.RTVFormats[0]=DXGI_FORMAT_R32G32B32A32_FLOAT; p.SampleDesc.Count=1;
    ComPtr<ID3D12PipelineState> pipeline;
    check(dev->CreateGraphicsPipelineState(&p,IID_PPV_ARGS(&pipeline)),"post PSO");
    D3D12_DESCRIPTOR_HEAP_DESC hd{};
    hd.Type=D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV; hd.NumDescriptors=13; hd.Flags=D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE;
    ComPtr<ID3D12DescriptorHeap> heap,rtvHeap;
    check(dev->CreateDescriptorHeap(&hd,IID_PPV_ARGS(&heap)),"post descriptor heap");
    hd.Type=D3D12_DESCRIPTOR_HEAP_TYPE_RTV; hd.NumDescriptors=1; hd.Flags=D3D12_DESCRIPTOR_HEAP_FLAG_NONE;
    check(dev->CreateDescriptorHeap(&hd,IID_PPV_ARGS(&rtvHeap)),"post RTV heap");
    auto slot=[&](UINT i){auto h=heap->GetCPUDescriptorHandleForHeapStart();h.ptr+=SIZE_T(i)*dev->GetDescriptorHandleIncrementSize(D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV);return h;};
    auto upload=[&](const void* src,UINT size){
        auto r=make(dev,D3D12_HEAP_TYPE_UPLOAD,buffer(size),D3D12_RESOURCE_STATE_GENERIC_READ);
        void* dst=nullptr; D3D12_RANGE nr{0,0};
        check(r->Map(0,&nr,&dst),"post upload map"); std::memcpy(dst,src,size); r->Unmap(0,nullptr); return r;
    };
    auto raw=[&](const void* src,UINT size,UINT index){
        auto r=upload(src,size);
        D3D12_SHADER_RESOURCE_VIEW_DESC d{};
        d.Format=DXGI_FORMAT_R32_TYPELESS; d.ViewDimension=D3D12_SRV_DIMENSION_BUFFER;
        d.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING; d.Buffer.NumElements=size/4;
        d.Buffer.Flags=D3D12_BUFFER_SRV_FLAG_RAW;
        dev->CreateShaderResourceView(r.Get(),&d,slot(index)); return r;
    };
    std::array<UINT,128> tables{};
    constexpr UINT tabB=2048;
    tables[128/32]=3; tables[192/32]=4; tables[672/32]=5;
    tables[(tabB+1344)/32]=0; tables[(tabB+1216)/32]=1; tables[(tabB+128)/32]=2;
    tables[(tabB+32)/32]=6; tables[(tabB+1280)/32]=7;
    tables[(tabB+1312)/32]=8; tables[(tabB+1248)/32]=9;
    tables[(tabB+1184)/32]=10; tables[(tabB+928)/32]=9;
    tables[(tabB+576)/32]=10; tables[(tabB+96)/32]=11; tables[(tabB+992)/32]=12;
    auto table=upload(tables.data(),sizeof(tables));
    std::array<UINT,16> shifts{}; auto shift=upload(shifts.data(),sizeof(shifts));
    float exposure=1; auto exp=raw(&exposure,4,3);
    std::array<UINT,384> frame{}; auto frm=raw(frame.data(),sizeof(frame),4);
    std::array<float,16> output{}; output[11]=12.92f; output[12]=1.f/2.4f; output[13]=1.055f; output[14]=.055f;
    auto outcb=raw(output.data(),sizeof(output),7);
    float film[8]={0,1,1,0,1,0,1,0}; auto filmBuf=upload(film,sizeof(film));
    D3D12_SHADER_RESOURCE_VIEW_DESC fd{};
    fd.Format=DXGI_FORMAT_R32G32B32A32_FLOAT; fd.ViewDimension=D3D12_SRV_DIMENSION_BUFFER;
    fd.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING; fd.Buffer.NumElements=2;
    dev->CreateShaderResourceView(filmBuf.Get(),&fd,slot(6));
    D3D12_COMMAND_QUEUE_DESC qd{}; qd.Type=D3D12_COMMAND_LIST_TYPE_DIRECT;
    ComPtr<ID3D12CommandQueue> queue; ComPtr<ID3D12CommandAllocator> alloc; ComPtr<ID3D12GraphicsCommandList> list; ComPtr<ID3D12Fence> fence;
    check(dev->CreateCommandQueue(&qd,IID_PPV_ARGS(&queue)),"post queue");
    check(dev->CreateCommandAllocator(qd.Type,IID_PPV_ARGS(&alloc)),"post allocator");
    check(dev->CreateCommandList(0,qd.Type,alloc.Get(),pipeline.Get(),IID_PPV_ARGS(&list)),"post cmd");
    check(dev->CreateFence(0,D3D12_FENCE_FLAG_NONE,IID_PPV_ARGS(&fence)),"post fence");
    auto barrier=[&](ID3D12Resource* r,D3D12_RESOURCE_STATES a,D3D12_RESOURCE_STATES b){
        D3D12_RESOURCE_BARRIER br{}; br.Type=D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;
        br.Transition={r,D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES,a,b}; list->ResourceBarrier(1,&br);
    };
    auto texdesc=[](UINT w,UINT h){D3D12_RESOURCE_DESC d{};d.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE2D;d.Width=w;d.Height=h;d.DepthOrArraySize=d.MipLevels=1;d.Format=DXGI_FORMAT_R32G32B32A32_FLOAT;d.SampleDesc.Count=1;return d;};
    std::vector<ComPtr<ID3D12Resource>> staging;
    auto texture=[&](UINT w,UINT h,const float* src,UINT index,bool array){
        auto d=texdesc(w,h);
        auto r=make(dev,D3D12_HEAP_TYPE_DEFAULT,d,D3D12_RESOURCE_STATE_COPY_DEST);
        D3D12_PLACED_SUBRESOURCE_FOOTPRINT fp{}; UINT64 bytes;
        dev->GetCopyableFootprints(&d,0,1,0,&fp,nullptr,nullptr,&bytes);
        std::vector<char> padded(size_t(bytes),0);
        for(UINT y=0;y<h;++y)std::memcpy(padded.data()+fp.Offset+size_t(y)*fp.Footprint.RowPitch,src+size_t(y)*w*4,w*16);
        auto up=upload(padded.data(),UINT(bytes));
        D3D12_TEXTURE_COPY_LOCATION a{},b{};
        a.pResource=r.Get(); a.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
        b.pResource=up.Get(); b.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;b.PlacedFootprint=fp;
        list->CopyTextureRegion(&a,0,0,0,&b,nullptr);
        barrier(r.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE);
        D3D12_SHADER_RESOURCE_VIEW_DESC sd{};sd.Format=d.Format;sd.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING;
        if(array){sd.ViewDimension=D3D12_SRV_DIMENSION_TEXTURE2DARRAY;sd.Texture2DArray.ArraySize=1;sd.Texture2DArray.MipLevels=1;}
        else{sd.ViewDimension=D3D12_SRV_DIMENSION_TEXTURE2D;sd.Texture2D.MipLevels=1;}
        dev->CreateShaderResourceView(r.Get(),&sd,slot(index)); staging.push_back(up);return r;
    };
    float grade[20]{}; grade[17]=.001f; grade[18]=4.f; auto grad=texture(5,1,grade,2,false);
    std::array<float,20> bloomcb{}; auto bloomParams=raw(bloomcb.data(),sizeof(bloomcb),8);
    auto bloom=texture(1,1,grade,9,false);
    std::array<UINT,16> toneParams{};auto tone=raw(toneParams.data(),sizeof(toneParams),11);
    constexpr UINT dim=33;
    auto lut=[&](UINT index,bool finalLut){
        std::vector<float> data(dim*dim*dim*4);
        for(UINT z=0;z<dim;++z)for(UINT y=0;y<dim;++y)for(UINT x=0;x<dim;++x){
            size_t i=((z*dim+y)*dim+x)*4;
            for(UINT c=0;c<3;++c){
                UINT v=c==0?x:c==1?y:z;
                data[i+c]=finalLut?float(v)/float(dim-1):(float(v)+.5f)/float(dim);
            }
            data[i+3]=1;
        }
        auto d=texdesc(dim,dim);d.Dimension=D3D12_RESOURCE_DIMENSION_TEXTURE3D;d.DepthOrArraySize=dim;
        auto r=make(dev,D3D12_HEAP_TYPE_DEFAULT,d,D3D12_RESOURCE_STATE_COPY_DEST);
        D3D12_PLACED_SUBRESOURCE_FOOTPRINT f{};UINT64 bytes;
        dev->GetCopyableFootprints(&d,0,1,0,&f,nullptr,nullptr,&bytes);
        std::vector<char> padded(size_t(bytes),0);
        for(UINT z=0;z<dim;++z)for(UINT y=0;y<dim;++y)
            std::memcpy(padded.data()+f.Offset+(size_t(z)*dim+y)*f.Footprint.RowPitch,data.data()+(size_t(z)*dim+y)*dim*4,dim*16);
        auto up=upload(padded.data(),UINT(bytes));
        D3D12_TEXTURE_COPY_LOCATION a{},b{};a.pResource=r.Get();a.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
        b.pResource=up.Get();b.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;b.PlacedFootprint=f;
        list->CopyTextureRegion(&a,0,0,0,&b,nullptr);
        barrier(r.Get(),D3D12_RESOURCE_STATE_COPY_DEST,D3D12_RESOURCE_STATE_PIXEL_SHADER_RESOURCE);
        D3D12_SHADER_RESOURCE_VIEW_DESC sd{};sd.Format=d.Format;sd.ViewDimension=D3D12_SRV_DIMENSION_TEXTURE3D;
        sd.Shader4ComponentMapping=D3D12_DEFAULT_SHADER_4_COMPONENT_MAPPING;sd.Texture3D.MipLevels=1;
        dev->CreateShaderResourceView(r.Get(),&sd,slot(index));staging.push_back(up);return r;
    };
    auto lut1=lut(10,false), lutFinal=lut(12,true);
    std::vector<float> noise(64*64*4,.5f); auto blue=texture(64,64,noise.data(),5,true);
    auto rd=texdesc(width,height);rd.Flags=D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET;
    auto rt=make(dev,D3D12_HEAP_TYPE_DEFAULT,rd,D3D12_RESOURCE_STATE_RENDER_TARGET);
    auto rtv=rtvHeap->GetCPUDescriptorHandleForHeapStart();dev->CreateRenderTargetView(rt.Get(),nullptr,rtv);
    D3D12_PLACED_SUBRESOURCE_FOOTPRINT fp{};UINT64 bytes;
    dev->GetCopyableFootprints(&rd,0,1,0,&fp,nullptr,nullptr,&bytes);
    auto rb=make(dev,D3D12_HEAP_TYPE_READBACK,buffer(bytes),D3D12_RESOURCE_STATE_COPY_DEST);
    HANDLE event=CreateEvent(nullptr,FALSE,FALSE,nullptr); if(!event)throw std::runtime_error("post event");
    std::ofstream out(outPath,std::ios::binary); if(!out)throw std::runtime_error("post output");
    for(UINT k=0;k<14;++k) {
        std::vector<float> pixels(count);
        UINT srcFrame=k==1?19:k==2?31:0;
        std::memcpy(pixels.data(),hdr.data()+size_t(srcFrame)*count*4,count*4);
        for(UINT i=0;i<count;i+=4)for(UINT c=0;c<3;++c) {
            if(k==3||k==8||k==12)pixels[i+c]*=.005f;
            if(k==4||k==9||k==13)pixels[i+c]=0;
            if((k==5||k==6||k==10) && c==0){UINT bits=k==6?0x7fc00000u:0x7f800000u;std::memcpy(&pixels[i+c],&bits,4);}
        }
        std::array<float,352> cb{};
        for(UINT offset:{656u,672u,688u,724u,740u,756u})for(UINT c=0;c<3;++c)cb[offset/4+c]=((k==5||k==6||k==10)&&c==0)?0.f:1.f;
        if(k>=7){cb[1300/4]=1.f;cb[1320/4]=float(dim);}
        if(k>=11)cb[960/4]=1.f;
        auto maincb=raw(cb.data(),sizeof(cb),0);
        auto scene=texture(width,height,pixels.data(),1,false);
        ID3D12DescriptorHeap* heaps[]={heap.Get()};list->SetDescriptorHeaps(1,heaps);
        list->SetGraphicsRootSignature(root.Get());UINT ud[12]{};ud[9]=tabB;
        list->SetGraphicsRoot32BitConstants(0,12,ud,0);
        list->SetGraphicsRootShaderResourceView(1,table->GetGPUVirtualAddress());
        list->SetGraphicsRootShaderResourceView(2,shift->GetGPUVirtualAddress());
        D3D12_VIEWPORT vp{0,0,float(width),float(height),0,1};D3D12_RECT rect{0,0,LONG(width),LONG(height)};
        list->RSSetViewports(1,&vp);list->RSSetScissorRects(1,&rect);
        list->OMSetRenderTargets(1,&rtv,FALSE,nullptr);list->IASetPrimitiveTopology(D3D_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        list->DrawInstanced(3,1,0,0);
        barrier(rt.Get(),D3D12_RESOURCE_STATE_RENDER_TARGET,D3D12_RESOURCE_STATE_COPY_SOURCE);
        D3D12_TEXTURE_COPY_LOCATION a{},b{};a.pResource=rb.Get();a.Type=D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;a.PlacedFootprint=fp;
        b.pResource=rt.Get();b.Type=D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;list->CopyTextureRegion(&a,0,0,0,&b,nullptr);
        barrier(rt.Get(),D3D12_RESOURCE_STATE_COPY_SOURCE,D3D12_RESOURCE_STATE_RENDER_TARGET);
        check(list->Close(),"post close");ID3D12CommandList* lists[]={list.Get()};queue->ExecuteCommandLists(1,lists);
        check(queue->Signal(fence.Get(),k+1),"post signal");check(fence->SetEventOnCompletion(k+1,event),"post wait");
        if(WaitForSingleObject(event,120000)!=WAIT_OBJECT_0)throw std::runtime_error("post timeout");
        check(dev->GetDeviceRemovedReason(),"post device");
        void* mapped=nullptr; D3D12_RANGE rr{0,SIZE_T(bytes)};check(rb->Map(0,&rr,&mapped),"post readback");
        for(UINT y=0;y<height;++y)out.write(static_cast<char*>(mapped)+fp.Offset+size_t(y)*fp.Footprint.RowPitch,width*16);
        D3D12_RANGE nr{0,0};rb->Unmap(0,&nr);staging.clear();
        check(alloc->Reset(),"post allocator reset");check(list->Reset(alloc.Get(),pipeline.Get()),"post list reset");
    }
    CloseHandle(event);
    for(UINT64 i=0;i<info->GetNumStoredMessages();++i){
        SIZE_T n=0;info->GetMessage(i,nullptr,&n);std::vector<char> msg(n);
        auto* m=reinterpret_cast<D3D12_MESSAGE*>(msg.data());check(info->GetMessage(i,m,&n),"post debug");
        if(m->Severity==D3D12_MESSAGE_SEVERITY_ERROR||m->Severity==D3D12_MESSAGE_SEVERITY_CORRUPTION){std::fprintf(stderr,"%s\n",m->pDescription);return 1;}
    }
    return out?0:1;
}
