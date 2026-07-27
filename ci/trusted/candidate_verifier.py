#!/usr/bin/env python3
from __future__ import annotations
import hashlib, json, subprocess, sys
from pathlib import Path

def main() -> int:
    artifact = Path(sys.argv[1])
    test_cmd = [sys.executable, '-S', '-m', 'unittest', 'discover', '-s', 'tests', '-v']
    proc = subprocess.run(test_cmd, text=True, capture_output=True)
    payload = {
        'command': test_cmd,
        'exit_status': proc.returncode,
        'stdout_sha256': hashlib.sha256(proc.stdout.encode()).hexdigest(),
        'stderr_sha256': hashlib.sha256(proc.stderr.encode()).hexdigest(),
    }
    artifact.write_text(json.dumps(payload, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps(payload, sort_keys=True))
    return proc.returncode

if __name__ == '__main__':
    raise SystemExit(main())
