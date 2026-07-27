#!/usr/bin/env python3
from __future__ import annotations
import argparse, hashlib, json, re
from pathlib import Path
HEX40=re.compile(r'^[0-9a-f]{40}$'); HEX64=re.compile(r'^[0-9a-f]{64}$')

def digest(path: Path) -> str: return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(args):
    errors=[]
    receipt=json.loads(Path(args.receipt).read_text(encoding='utf-8'))
    artifact=Path(args.artifact); capsule=Path(args.task_capsule); verifier=Path(args.trusted_verifier)
    artifact_sha=digest(artifact); capsule_sha=digest(capsule); verifier_sha=digest(verifier)
    expected_verifier=Path(args.expected_verifier_sha256_file).read_text(encoding='utf-8').strip()
    checks=[
      ('SCHEMA_VERSION', receipt.get('schema_version')=='1.1'),
      ('TASK_ID', receipt.get('task_id')==json.loads(Path(args.task_capsule).read_text(encoding='utf-8')).get('task_id')),
      ('REPOSITORY', receipt.get('repository')==args.expected_repository),
      ('PULL_REQUEST_NUMBER', receipt.get('pull_request_number')==args.expected_pull_request_number),
      ('CANDIDATE_SHA', receipt.get('candidate_sha')==args.expected_head_sha),
      ('ARTIFACT_SHA256', receipt.get('artifact_sha256')==artifact_sha),
      ('TASK_CAPSULE_SHA256', receipt.get('task_capsule_sha256')==capsule_sha),
      ('VERIFIER_EXIT_STATUS', receipt.get('verifier_exit_status')==0),
      ('PIN_FILE_FORMAT', bool(HEX64.fullmatch(expected_verifier))),
      ('PIN_MATCHES_TRUSTED_SOURCE', verifier_sha==expected_verifier),
      ('VERIFIER_DIGEST_MISMATCH', receipt.get('verifier_sha256')==expected_verifier),
    ]
    for code, ok in checks:
        if not ok: errors.append(code)
    for field in ('candidate_sha','base_sha'):
        if not HEX40.fullmatch(str(receipt.get(field,''))): errors.append(field.upper()+'_FORMAT')
    for field in ('artifact_sha256','verifier_sha256','task_capsule_sha256'):
        if not HEX64.fullmatch(str(receipt.get(field,''))): errors.append(field.upper()+'_FORMAT')
    if not isinstance(receipt.get('workflow_run_id'),int) or receipt['workflow_run_id']<1: errors.append('WORKFLOW_RUN_ID')
    return {'status':'FAIL' if errors else 'PASS','errors':errors,'candidate_sha':receipt.get('candidate_sha'),'artifact_sha256':artifact_sha,'trusted_verifier_sha256':verifier_sha}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--receipt',required=True); ap.add_argument('--artifact',required=True)
    ap.add_argument('--task-capsule',required=True); ap.add_argument('--trusted-verifier',required=True)
    ap.add_argument('--expected-verifier-sha256-file',required=True)
    ap.add_argument('--expected-repository',required=True); ap.add_argument('--expected-head-sha',required=True)
    ap.add_argument('--expected-pull-request-number',required=True,type=int)
    a=ap.parse_args(); out=validate(a); print(json.dumps(out,indent=2,sort_keys=True)); return 1 if out['errors'] else 0
if __name__=='__main__': raise SystemExit(main())
