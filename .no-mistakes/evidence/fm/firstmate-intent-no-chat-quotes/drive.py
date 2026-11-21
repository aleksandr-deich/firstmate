import os, pathlib, subprocess, tempfile, shutil, json
ROOT = pathlib.Path.cwd()
E = pathlib.Path('~/.no-mistakes/evidence/01M7Z5V6MFW31QK984CYEG2Z8B')
lab = pathlib.Path(tempfile.mkdtemp(prefix='.intent-validation-', dir=ROOT))
env = os.environ.copy()
for k in list(env):
    if k.startswith('FM_') or k in ('TMUX','TMUX_PANE','HERDR_ENV','HERDR_SESSION','HERDR_PANE_ID','HERDR_SOCKET_PATH'):
        env.pop(k, None)
env.update(FM_HOME=str(lab), FM_ROOT_OVERRIDE=str(ROOT), FM_STATE_OVERRIDE=str(lab/'state'), FM_DATA_OVERRIDE=str(lab/'data'), FM_CONFIG_OVERRIDE=str(lab/'config'), FM_PROJECTS_OVERRIDE=str(lab/'projects'), FM_BOOTSTRAP_DETECT_ONLY='1', FM_BOOTSTRAP_NETWORK='skip')
def run(args, name, extra=None):
    p = subprocess.run(args, cwd=ROOT, env=dict(env, **(extra or {})), capture_output=True, text=True, timeout=90)
    (E/name).write_text('$ '+repr(args)+'\nexit='+str(p.returncode)+'\n'+p.stdout+p.stderr)
    if p.returncode: raise RuntimeError(name+' exited '+str(p.returncode))
    return p.stdout
try:
    (lab/'config').mkdir()
    (lab/'config'/'backlog-backend').write_text('manual\n')
    run(['bin/fm-brief.sh','privacy-probe','disposable-project','--mode','no-mistakes'], 'scaffold-command.log')
    brief=(lab/'data/privacy-probe/brief.md').read_text()
    (E/'generated-brief.md').write_text(brief)
    assert 'Start the run with `--no-publish-intent`' in brief
    assert "## Captain's intent" in brief and '## Firstmate spec' in brief
    assert "pass `--intent` as only this brief's `## Captain's intent` subsection body" in brief
    # This is synthetic private input, not operator data. Nested headings,
    # punctuation and literal shell syntax must survive the emitted interface.
    intent='Keep the exact words "don\'t simplify this" from 2026-10-20.\n\n### Boundary\nDo not expand $HOME or `printf sensitive`; preserve the requester\'s correction.\n'
    (lab/'private-intent.txt').write_text(intent)
    overlay=run(['bash','-c','source bin/fm-dod-lib.sh; intent=$(< "$1"); fm_brief_intent_overlay "$intent"','_',str(lab/'private-intent.txt')], 'overlay-command.log')
    (E/'generated-overlay.md').write_text(overlay)
    assert overlay.split('## Captain intent authorized for --intent\n',1)[1] == intent
    assert 'Start the run with `--no-publish-intent`' in overlay
    assert 'never include Firstmate specification' in overlay
    # Observe installed real dependency first, with all lifecycle and network
    # sweeps disabled and every Firstmate data path confined to the fixture.
    run(['no-mistakes','--version'], 'installed-version.log')
    out=run(['bin/fm-bootstrap.sh'], 'bootstrap-installed.log')
    assert 'OUTDATED: no-mistakes' not in out and 'MISSING: no-mistakes' not in out
    # Controlled external version-probe responses exercise the actual bootstrap
    # executable; these are supplementary mocked-boundary checks, not proof of
    # behavior of the old no-mistakes binaries themselves.
    fake=lab/'version-probe'; fake.mkdir()
    dep=fake/'no-mistakes'
    observations=[]
    for version, expected in [('1.79.4',True),('1.80.0',False),('1.81.0',False),('unparseable',True)]:
        dep.write_text('#!/bin/sh\n[ "$1" = --version ] || exit 97\nprintf "%s\\n" "no-mistakes version '+version+'"\n')
        dep.chmod(0o755)
        out=run(['bin/fm-bootstrap.sh'], 'bootstrap-probe-'+version+'.log', {'PATH':str(fake)+os.pathsep+env['PATH']})
        diagnostics=[s for s in out.splitlines() if 'no-mistakes' in s]
        if expected:
            installed=version
            assert diagnostics == ['OUTDATED: no-mistakes (installed: '+installed+'; requires 1.80.0; upgrade: no-mistakes update)']
        else: assert diagnostics == []
        observations.append({'synthetic_dependency_version':version,'bootstrap_diagnostic':diagnostics})
    (E/'version-probe-results.json').write_text(json.dumps(observations,indent=2)+'\n')
    run(['no-mistakes','axi','run','--help'], 'publication-flag-help.log')
    (E/'driver-result.json').write_text(json.dumps({'new_brief':'passed generated interface assertions','compatibility_overlay':'passed exact multiline private input and publication instruction assertions','installed_dependency':'accepted','synthetic_version_probes':'passed supplementary checks','publication':'not executed: Test phase forbids pipeline control and PR phases'}, indent=2)+'\n')
finally:
    shutil.rmtree(lab)
