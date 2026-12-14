"""Run from the repo root to publish saved frontend edits. Ctrl+C stops it."""
from pathlib import Path
import subprocess
import time

APP = 'notebooks/streamlit_app.py'
BRANCH = 'MS/feature/streamlit-frontend'


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


def check_branch():
    if git('branch', '--show-current') != BRANCH:
        raise SystemExit(f'Stopped. Expected {BRANCH}.')
    if git('ls-files', '-u') or git('diff', '--cached', '--name-only', '--', APP):
        raise SystemExit('Resolve conflicts or staged frontend edits before publishing.')
    if git('rev-parse', 'HEAD') != git('rev-parse', 'origin/' + BRANCH):
        raise SystemExit('Sync your branch before publishing.')


def watch():
    check_branch()
    print(f'Publishing {APP} on save to {BRANCH}. Ctrl+C stops sharing.', flush=True)
    previous = git('show', 'HEAD:' + APP)
    while True:
        time.sleep(2)
        source = Path(APP).read_text()
        if source.strip() == previous.strip():
            continue
        time.sleep(2)
        if source != Path(APP).read_text():
            continue
        check_branch()
        try:
            compile(source, APP, 'exec')
        except SyntaxError as exc:
            print('Skipped invalid edit:', exc, flush=True)
            previous = source
            continue
        if not source.strip() or source != Path(APP).read_text():
            continue
        print(git('commit', '--only', '-m', 'Update AeroEase frontend', '--', APP), flush=True)
        git('push', 'origin', 'HEAD:refs/heads/' + BRANCH)
        previous = source


if __name__ == '__main__':
    try:
        watch()
    except KeyboardInterrupt:
        print('Stopped publishing.')
