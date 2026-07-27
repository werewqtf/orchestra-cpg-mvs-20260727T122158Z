#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json
from pathlib import Path

def digest(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main() -> int:
    p=argparse.ArgumentParser()
    p.add_argument('--output',required=True); p.add_argument('--artifact',required=True)
    p.add_argument('--task-capsule',required=True); p.add_argument('--verifier',required=True)
    p.add_argument('--repository',required=True); p.add_argument('--pull-request-number',required=True,type=int)
    p.add_argument('--candidate-sha',required=True); p.add_argument('--base-sha',required=True)
    p.add_argument('--workflow-run-id',required=True,type=int)
    a=p.parse_args()
    capsule=json.loads(Path(a.task_capsule).read_text(encoding='utf-8'))
    task_id=capsule.get('task_id')
    if not isinstance(task_id,str) or not task_id: raise SystemExit('TASK_ID_MISSING_FROM_CAPSULE')
    receipt={'schema_version':'1.1','task_id':task_id,'repository':a.repository,
      'pull_request_number':a.pull_request_number,'candidate_sha':a.candidate_sha,
      'base_sha':a.base_sha,'workflow_run_id':a.workflow_run_id,
      'artifact_sha256':digest(a.artifact),'task_capsule_sha256':digest(a.task_capsule),
      'verifier_sha256':digest(a.verifier),'verifier_exit_status':0}
    payload=(json.dumps(receipt,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
    out=Path(a.output); out.write_bytes(payload)
    raw=out.read_bytes()
    if not raw.endswith(b'\n') or raw.endswith(b'\\n'): raise SystemExit('INVALID_NEWLINE_BYTES')
    if json.loads(raw.decode('utf-8')) != receipt: raise SystemExit('ROUND_TRIP_MISMATCH')
    print(json.dumps({'status':'PASS','output':str(out),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},sort_keys=True))
    return 0
if __name__=='__main__': raise SystemExit(main())
