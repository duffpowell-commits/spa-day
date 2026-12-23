"""Delete the old branches named in list.tsv, and nothing else.

  cleanup.py check    only says what would happen (the default; deletes nothing)
  cleanup.py delete   deletes, one branch at a time, only if it is still at the listed version

Run by branch-cleanup.yml. "delete" runs only after Duff adds the label duff-delete-old-branches.
A branch is left alone when it moved, when an open pull request uses it, or when it is main, the default branch or
a public page. The version check is made by GitHub itself at the moment of deleting (--force-with-lease).
"""
import json
import os
import subprocess
import sys

NEVER = {'main', 'master', 'gh-pages', 'stats'}


def git(*a):
    return subprocess.run(['git', *a], capture_output=True, text=True)


def api(path):
    out, page = [], 1
    while True:
        r = subprocess.run(['gh', 'api', f'{path}{"&" if "?" in path else "?"}per_page=100&page={page}'],
                           capture_output=True, text=True)
        if r.returncode:
            sys.exit(f'GitHub did not answer, so nothing was deleted: {r.stderr.strip()[:300]}')
        d = json.loads(r.stdout)
        if isinstance(d, dict):
            return d
        out += d
        if len(d) < 100:
            return out
        page += 1


def heads():
    r = git('ls-remote', '--heads', 'origin')
    if r.returncode or not r.stdout.strip():
        sys.exit(f'Could not read the branches, so nothing was deleted: {r.stderr.strip()[:300]}')
    return {l.split('\t')[1][len('refs/heads/'):]: l.split('\t')[0] for l in r.stdout.splitlines()}


def rows(path):
    out = []
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        f = line.rstrip('\n').split('\t')
        if len(f) != 3 or len(f[1]) != 40 or not all(c in '0123456789abcdef' for c in f[1]) or not f[0]:
            sys.exit(f'Line {n} of the list is damaged, so nothing was deleted.')
        out.append(f)
    if len({f[0] for f in out}) != len(out):
        sys.exit('A branch is on the list twice, so nothing was deleted.')
    return out


def plan(repo, listed, own=()):
    now = heads()
    never = NEVER | {api(f'repos/{repo}')['default_branch']}
    used = {}
    for p in api(f'repos/{repo}/pulls?state=open'):
        for ref in (p['head']['ref'], p['base']['ref']):
            used.setdefault(ref, set()).add(p['number'])
    go, left = [], []
    for branch, sha, why in listed:
        others = used.get(branch, set()) - set(own)
        if branch in never:
            left.append((branch, 'never deleted: main or a public page'))
        elif branch not in now:
            left.append((branch, 'already gone'))
        elif now[branch] != sha:
            left.append((branch, 'changed since the list was made'))
        elif others:
            left.append((branch, 'used by open pull request #' + ', #'.join(map(str, sorted(others)))))
        else:
            go.append((branch, sha, why))
    return go, left


def delete(go):
    failed = []
    for branch, sha, _ in go:
        ref = f'refs/heads/{branch}'
        r = git('push', f'--force-with-lease={ref}:{sha}', 'origin', f':{ref}')
        if r.returncode:
            failed.append((branch, (r.stderr.strip().splitlines() or ['no reason given'])[-1][:160]))
    return failed


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'check'
    if mode not in ('check', 'delete'):
        sys.exit('Say check or delete.')
    here = os.path.dirname(os.path.abspath(__file__))
    listed = rows(os.path.join(here, 'list.tsv'))
    own = [int(os.environ['PR'])] if os.environ.get('PR') else []   # this pull request sits on one of the old branches
    go, left = plan(os.environ['REPO'], listed, own)
    out = []
    if mode == 'check':
        out.append(f'CHECK ONLY: {len(go)} of {len(listed)} listed branches would be deleted. Nothing was deleted.')
        failed = []
    else:
        failed = delete(go)
        after = heads()
        still = [b for b, _, _ in go if b in after]
        out.append(f'DELETED {len(go) - len(still)} of {len(listed)} listed branches.')
        if still and not failed:
            failed = [(b, 'still there') for b in still]
    out += [f'- would delete `{b}` {s[:7]}: {w}' for b, s, w in go] if mode == 'check' else \
        [f'- deleted `{b}`, was {s}' for b, s, _ in go if b not in dict(failed)]
    out += [f'- left alone `{b}`: {w}' for b, w in left]
    out += [f'- could not delete `{b}`: {w}' for b, w in failed]
    print('\n'.join(out))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        open(os.environ['GITHUB_STEP_SUMMARY'], 'a', encoding='utf-8').write('\n'.join(out) + '\n')
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
