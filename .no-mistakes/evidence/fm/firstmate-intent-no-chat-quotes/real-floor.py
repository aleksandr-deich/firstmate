import os, pathlib, subprocess, tempfile, shutil, tarfile, hashlib, json
R=pathlib.Path.cwd()
E=pathlib.Path('~/.no-mistakes/evidence/01M7Z5V6MFW31QK984CYEG2Z8B')
lab=pathlib.Path(tempfile.mkdtemp(prefix='.real-floor-', dir=R))
env=os.environ.copy()
for k in list(env):
    if k.startswith('FM_') or k in ('TMUX','TMUX_PANE','HERDR_ENV','HERDR_SESSION','HERDR_PANE_ID','HERDR_SOCKET_PATH'):
        env.pop(k,None)
env.update(FM_HOME=str(lab/'home'),FM_ROOT_OVERRIDE=str(R),FM_CONFIG_OVERRIDE=str(lab/'home/config'),FM_STATE_OVERRIDE=str(lab/'home/state'),FM_DATA_OVERRIDE=str(lab/'home/data'),FM_PROJECTS_OVERRIDE=str(lab/'home/projects'),FM_BOOTSTRAP_DETECT_ONLY='1',FM_BOOTSTRAP_NETWORK='skip')
results=[]
try:
    (lab/'home/config').mkdir(parents=True)
    (lab/'home/config/backlog-backend').write_text('manual\n')
    for version in ('1.79.0','1.80.0'):
        name=f'no-mistakes-v{version}-darwin-arm64.tar.gz'
        url=f'https://github.com/kunchenguid/no-mistakes/releases/download/v{version}/'
        archive=lab/name
        for remote, dest in [(name,archive),('checksums.txt',lab/'checksums.txt')]:
            subprocess.run(['curl','-fSL','--max-time','120',url+remote,'-o',str(dest)],check=True,capture_output=True)
        checksum=hashlib.sha256(archive.read_bytes()).hexdigest()
        assert any(line.split()==[checksum,name] for line in (lab/'checksums.txt').read_text().splitlines())
        bindir=lab/('bin-'+version); bindir.mkdir()
        with tarfile.open(archive) as t:
            members=[m for m in t.getmembers() if m.isfile() and pathlib.PurePosixPath(m.name).name=='no-mistakes']
            assert len(members)==1
            binary=bindir/'no-mistakes'; binary.write_bytes(t.extractfile(members[0]).read()); binary.chmod(0o755)
        v=subprocess.run([str(binary),'--version'],env=env,capture_output=True,text=True,timeout=20)
        assert v.returncode==0 and ('v'+version) in v.stdout
        p=subprocess.run(['bin/fm-bootstrap.sh'],env=dict(env,PATH=str(bindir)+os.pathsep+env['PATH']),cwd=R,capture_output=True,text=True,timeout=90)
        (E/f'bootstrap-real-{version}.log').write_text(f'Downloaded official release: {url+name}\nSHA256 verified: {checksum}\n$ no-mistakes --version\n{v.stdout}\n$ FM_BOOTSTRAP_DETECT_ONLY=1 FM_BOOTSTRAP_NETWORK=skip bin/fm-bootstrap.sh\nexit={p.returncode}\n{p.stdout}{p.stderr}')
        assert p.returncode==0
        lines=[s for s in p.stdout.splitlines() if 'no-mistakes' in s]
        if version=='1.79.0':
            assert lines==['OUTDATED: no-mistakes (installed: 1.79.0; requires 1.80.0; upgrade: no-mistakes update)']
        else: assert lines==[]
        results.append({'official_release':version,'sha256':checksum,'bootstrap_no_mistakes_diagnostics':lines})
    (E/'real-floor-results.json').write_text(json.dumps(results,indent=2)+'\n')
finally:
    shutil.rmtree(lab)
