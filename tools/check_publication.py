"""Small review aid for the exact staged/tracked publication set, not a security guarantee."""
import json
import pathlib
import re
import subprocess

root = pathlib.Path(__file__).resolve().parents[1]
actual = subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], cwd=root, text=True).strip()
if pathlib.Path(actual).resolve() != root:
    raise SystemExit('Refusing to inspect a parent repository; initialize this standalone directory first')
names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0')
names = [n for n in names if n]
patterns = {
    'private key': r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
    'GitHub token': r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b|github_pat_[A-Za-z0-9_]{30,}',
    'OpenAI-style key': r'\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}\b',
    'local user path': r'[A-Z]:[\\/]Users[\\/][^\s/\\]+',
    'email address': r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}',
}
problems = []
for name in names:
    path = root / name
    if name.startswith(('runs/', 'data/', '.venv/', 'build/')) or path.suffix.lower() in ('.zip', '.sqlite', '.db', '.pem', '.key', '.docx', '.pdf') or '.local.' in name or path.name.startswith('.env'):
        problems.append({'file': name, 'kind': 'unexpected publication file'})
    if path.suffix.lower() == '.jpg':
        if not path.read_bytes().startswith(b'\xff\xd8\xff'):
            problems.append({'file': name, 'kind': 'invalid screenshot format'})
        continue
    text = path.read_text(encoding='utf-8')
    for kind, pattern in patterns.items():
        matches = list(re.finditer(pattern, text))
        if kind == 'email address':
            # Reserved example-domain credentials in security tests are fictional.
            matches = [m for m in matches if not m[0].endswith(('@example.org', '@example.com', '@example.net'))]
        if matches: problems.append({'file': name, 'kind': kind})
demo = json.loads((root/'examples/jobs.example.json').read_text(encoding='utf-8'))
for row in demo:
    if not row.get('is_demo') or not row['company'].startswith('Example ') or not row['source_url'].startswith('https://example.org/jobs/'):
        problems.append({'file': 'examples/jobs.example.json', 'kind': 'non-fictional fixture'})
print(json.dumps({'files_checked': len(names), 'problems': problems}, indent=2))
raise SystemExit(bool(problems))
