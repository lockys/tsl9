#!/usr/bin/env python3
"""Fresh stock baseline followed by B3DA diagnostic graph; not stock integration."""
import hashlib
import importlib.util
import json
import subprocess
import full_graph_probe as graph
import owner_split_diagnostic as owner
import verify_compiled as v

HELPER=v.ROOT/'experiments/v4160-ab72-offline/fresh_graph_probe.py'
HELPER_SHA='467aafd97f90c67d078218859682532eb596f11259a00e0d4d85dbe23c5c3772'


def need(ok,message):
    if not ok: raise ValueError(message)


def experiment():
    original=HELPER.read_bytes()
    need(hashlib.sha256(original).hexdigest()==HELPER_SHA,'fresh helper identity')
    spec=importlib.util.spec_from_file_location('b3da_fresh_helper',HELPER)
    helper=importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
    # Its imports intentionally resolve to this directory's B3DA modules.
    # Fail closed rather than silently running the sibling AB72 graph.
    need(helper.graph is graph and helper.owner is owner and helper.v is v,'helper module binding')
    result=helper.experiment()
    need(HELPER.read_bytes()==original,'fresh helper changed')
    result['candidate']='B3DA'
    result['limitations'].append('fresh graph helper reused from pinned AB72 script; transitive imports not all pinned')
    return result

if __name__=='__main__':
    try: print(json.dumps(experiment(),indent=2))
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as e:
        print(json.dumps({'passed':False,'error':str(e)}))
    raise SystemExit(1)
