#!/usr/bin/env python3
from __future__ import annotations
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

def load_policy(path):
    p=json.loads(Path(path).read_text(encoding='utf-8'))
    return tuple(p['protected_prefixes'])

def assess(files, prefixes):
    protected=sorted({f for f in files if any(f==p.rstrip('/') or f.startswith(p) for p in prefixes)})
    return protected

def api_json(url, token):
    req=urllib.request.Request(url,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'orchestra-cpg-mvs-v1.1'})
    with urllib.request.urlopen(req,timeout=30) as r: return json.load(r)

def live(args):
    token=os.environ.get(args.github_token_env,'')
    if not token: return {'status':'FAIL','errors':['GITHUB_TOKEN_UNAVAILABLE'],'changed_files':[],'protected_matches':[]}
    base='https://api.github.com/repos/'+args.repository
    pr=api_json(base+'/pulls/'+str(args.pull_request_number),token)
    errors=[]
    if pr.get('head',{}).get('sha')!=args.expected_head_sha: errors.append('HEAD_SHA_MISMATCH')
    files=[]; page=1
    while True:
        rows=api_json(base+'/pulls/'+str(args.pull_request_number)+'/files?per_page=100&page='+str(page),token)
        if not isinstance(rows,list): errors.append('FILES_RESPONSE_SHAPE'); break
        files.extend(str(x.get('filename','')) for x in rows)
        if len(rows)<100: break
        page+=1
        if page>20: errors.append('FILES_PAGINATION_LIMIT'); break
    protected=assess(files,load_policy(args.policy))
    if protected: errors.append('PROTECTED_PATH_CHANGED')
    return {'status':'FAIL' if errors else 'PASS','errors':errors,'repository':args.repository,'pull_request_number':args.pull_request_number,'expected_head_sha':args.expected_head_sha,'observed_head_sha':pr.get('head',{}).get('sha'),'base_sha':pr.get('base',{}).get('sha'),'changed_files':sorted(files),'protected_matches':protected}

def local(args):
    obj=json.loads(Path(args.changed_files_json).read_text(encoding='utf-8'))
    files=obj['changed_files'] if isinstance(obj,dict) else obj
    protected=assess(files,load_policy(args.policy)); errors=[]
    if protected: errors.append('PROTECTED_PATH_CHANGED')
    return {'status':'FAIL' if errors else 'PASS','errors':errors,'changed_files':sorted(files),'protected_matches':protected}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--policy',required=True); ap.add_argument('--write-report')
    g=ap.add_mutually_exclusive_group(required=True); g.add_argument('--changed-files-json'); g.add_argument('--repository')
    ap.add_argument('--pull-request-number',type=int); ap.add_argument('--expected-head-sha'); ap.add_argument('--github-token-env',default='GITHUB_TOKEN')
    a=ap.parse_args()
    if a.repository and (not a.pull_request_number or not a.expected_head_sha): ap.error('live mode requires --pull-request-number and --expected-head-sha')
    try: out=live(a) if a.repository else local(a)
    except (urllib.error.URLError,TimeoutError,ValueError,json.JSONDecodeError) as e:
        out={'status':'FAIL','errors':['API_OR_INPUT_ERROR'],'detail':type(e).__name__,'changed_files':[],'protected_matches':[]}
    text=json.dumps(out,indent=2,sort_keys=True); print(text)
    if a.write_report: Path(a.write_report).write_text(text+'\n',encoding='utf-8')
    return 1 if out.get('errors') else 0
if __name__=='__main__': raise SystemExit(main())
