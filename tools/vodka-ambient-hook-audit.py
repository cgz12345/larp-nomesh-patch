import argparse
from pathlib import Path
import json

def audit(root, expected):
    src=root/'crates/larp-gpu/src'
    draw=(src/'draw.rs').read_text()
    pipe=(src/'pipeline.rs').read_text()
    ambient=(src/'ambient.rs').read_text()
    host=(src/'host.rs').read_text()
    result={
        'ambient_shader_exists': 'const SOURCE: &str' in ambient,
        'runtime_dispatch_call_sites': draw.count('self.ambient_after_dispatch(list, p)'),
        'shader_role_classifier_connected': 'crate::ambient::role(&self.container)' in pipe,
        'compute_runtime_pass_connected': 'crate::ambient::after(list, role,' in draw,
        'shared_cross_queue_fence_present': 'ambient_fence[other]' in host,
    }
    print(json.dumps(result,indent=2))
    assert result['ambient_shader_exists'] and result['shared_cross_queue_fence_present']
    restored=expected=='restored'
    assert result['runtime_dispatch_call_sites']==(2 if restored else 0)
    assert result['shader_role_classifier_connected']==restored
    assert result['compute_runtime_pass_connected']==restored

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('expected',choices=['missing','restored'])
    a=p.parse_args()
    audit(a.root,a.expected)
