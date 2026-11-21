#!/usr/bin/env python3
"""Run real Firstmate CLIs with synthetic publication text and real gh over a local TLS forge emulator.
Oracle: accepted narrowed path policy and recorded URL-boundary repair decisions.
No live GitHub/Relay traffic, credential access, fleet lifecycle, or source mutations.
"""
import hashlib, json, os, pathlib, re, shutil, socketserver, ssl, subprocess, tempfile, threading

ROOT = pathlib.Path.cwd()
E = pathlib.Path(__file__).resolve().parent
TRANSCRIPT = []
RESULTS = []
base = {k:v for k,v in os.environ.items() if not k.startswith(('FM_', 'FMX_', 'GH_', 'GITHUB_', 'GIT_', 'HERDR_', 'TASKS_AXI_')) and k not in ('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY','NO_PROXY','http_proxy','https_proxy','all_proxy','no_proxy')}
work = pathlib.Path(tempfile.mkdtemp(prefix='disposable-', dir=E))
base.update(HOME=str(work/'user'), GH_CONFIG_DIR=str(work/'gh'), GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_TERMINAL_PROMPT='0', TMPDIR=str(work), FM_HOME=str(work/'home'), FM_STATE_OVERRIDE=str(work/'home/state'), FM_CONFIG_OVERRIDE=str(work/'home/config'), FM_DATA_OVERRIDE=str(work/'home/data'))
for name in ['user', 'gh', 'home/state', 'home/config', 'home/data']:
    (work/name).mkdir(parents=True, exist_ok=True)

def run(args, text=None, env=None, expected=None, label=None):
    cp = subprocess.run([str(a) for a in args], input=text, text=True, capture_output=True, cwd=ROOT, env={**base, **(env or {})}, timeout=60)
    TRANSCRIPT.append({'step': label or str(args[0]), 'command': [str(a).replace(str(work), '<disposable>').replace(str(ROOT), '<code-root>') for a in args], 'input': text, 'exit': cp.returncode, 'stdout': cp.stdout.replace(str(work), '<disposable>').replace(str(ROOT), '<code-root>'), 'stderr': cp.stderr.replace(str(work), '<disposable>').replace(str(ROOT), '<code-root>')})
    if expected is not None:
        assert cp.returncode == expected, (label,args,cp.returncode,cp.stdout,cp.stderr)
    return cp

def record(name):
    RESULTS.append({'scenario':name,'result':'pass'})
    print('PASS:', name, flush=True)

UNSAFE = [
 'Private proof: ~/private/report.md',
 'Reproduced from ~', 'Reproduced from `~`.',
 'Reproduced from "~".',
 'Evidence: /workspace/firstmate/data/task/report.md',
 'Evidence: .no-mistakes/runs/example/proof.md',
 'Evidence: ~/report.md',
 'Evidence: /private/var/folders/example/session/report.md',
 'Working directory: /private/tmp/claude-501',
 'Working directory: `/tmp/claude-501`',
 'Evidence: **http://192.168.1.20**',
 '[http://localhost](https://example.org)',
 '|https://example.org/results|http://192.168.1.20/report|',
 '|https://example.org/results|~/report|',
 'Evidence: http://reader:p*ss@192.168.1.20/report',
 'Evidence: http://reader:p(ss)@192.168.1.20/report',
 "Evidence: http://reader:p'ss@192.168.1.20/report",
 'Evidence: http://localhost?report=1',
 'Evidence: http://benchmark.localhost.:8080/report',
 'Evidence: http://nested.benchmark.localhost/report',
 'Evidence: http://169.254.1.20/report',
 'Evidence: http://10.0.0.5/report',
 'Evidence: http://172.31.255.254/report',
 'Evidence: http://[fd12::1]/report',
 'Evidence: http://[fe80::1%25en0]/report',
 'Evidence: http://[::ffff:c0a8:114]/report',
 'Evidence: http://[::ffff:7f00:1]/report',
 'Evidence: http://0.0.0.0:8000/report',
 'Evidence: http://[::]:8000/report',
 'Evidence: http://[0:0:0:0:0:0:0:0]/report',
 'Evidence: http://[::ffff:0.0.0.0]/report',
 'Evidence: http://[::ffff:0:0]/report',
]
SAFE = '''Benchmarks passed 50 iterations with zero oracle mismatches.
Repository references: tests/benchmark.test.sh; data/schema/report.md.
Generic examples: ~/.factory/settings.json, ~/.config/app/settings.json, /opt/homebrew, /tmp/, /tmp/example.txt.
System examples: /usr/bin/env, /etc/hosts, /dev/null. Route: /api/v1/users.
Placeholders: /Users/<user>/project, /home/<name>, C:\\Users\\<name>, /tmp/claude-<session>.
URL paths: https://example.org/docs/(v1)~, https://example.org/docs/o'brien/Users/alice.
URL credentials: https://reader:p*ss@example.org/home/alice, https://reader:p(ss)@example.org/home/alice.
Public-host lookalikes: https://localhost.example.org/report, https://benchmark.localhost.example.org/report, https://0.0.0.0.example.org/report.
Public IPv6: https://[2606:4700:4700::1111]/report, http://[::ffff:808:808]/report.
Public Markdown: **https://example.org/home/alice**, [https://example.org/results](https://example.net/home/alice).
'''
server = None
thread = None
try:
    # Exact text input is a runtime product interface, not a source snapshot.
    for i, text in enumerate(UNSAFE):
        f = work/'outgoing.md'; f.write_text(text+'\n'); before = f.read_bytes()
        cp = run([ROOT/'bin/fm-public-text-check.sh',f], expected=1, label=f'refuse-private-{i}')
        assert f.read_bytes() == before
        assert 'line 1' in cp.stderr and text not in cp.stderr
        assert not cp.stdout
    record('Checker rejects concrete private paths and adversarial local URLs without mutation or disclosure')
    f.write_text(SAFE); before = f.read_bytes()
    run([ROOT/'bin/fm-public-text-check.sh',f], expected=0, label='accept-safe-file')
    run([ROOT/'bin/fm-public-text-check.sh','-'], text=SAFE, expected=0, label='accept-safe-stdin')
    assert f.read_bytes() == before
    run([ROOT/'bin/fm-public-text-check.sh',work/'missing.md'], expected=1, label='unreadable-input')
    record('Checker accepts narrowed generic examples, public URL components, and factual evidence through file and stdin')

    for mode in ['direct-PR','no-mistakes']:
        cp = run([ROOT/'bin/fm-brief.sh','privacy-'+mode,'synthetic-example','--mode',mode], expected=0, label='generate-'+mode)
        brief = work/'home/data'/('privacy-'+mode)/'brief.md'
        if not brief.exists():
            matches = list((work/'home').rglob('brief.md'))
            raise AssertionError(('brief location', matches, cp.stdout))
        content = brief.read_text()
        (E/('generated-'+mode+'.md')).write_text(content.replace(str(ROOT),'<code-root>').replace(str(work),'<disposable>'))
        line = next(s for s in content.splitlines() if 'owns the public-evidence policy' in s)
        cmd = re.match(r'`([^`]+)`', line).group(1)
        run(['bash','-c',cmd+' -'], text=UNSAFE[0]+'\n', expected=1, label='generated-refuse-'+mode)
        run(['bash','-c',cmd+' -'], text=SAFE, expected=0, label='generated-accept-'+mode)
    record('Both generated ship briefs deliver an executable publication command that rejects private proof and accepts safe facts')

    for endpoint in ['answer','followup']:
        h = work/('relay-'+endpoint); h.mkdir()
        relayenv = dict(FM_HOME=str(h), FM_STATE_OVERRIDE=str(h/'state'), FM_DATA_OVERRIDE=str(h/'data'), FM_CONFIG_OVERRIDE=str(h/'config'), FMX_DRY_RUN='1', FMX_REPLY_PLATFORM='x', FMX_REPLY_MAX_CHARS='280', FMX_RELAY_URL='http://127.0.0.1:9')
        args = [ROOT/'bin/fm-x-reply.sh','synthetic-'+endpoint]+(['--followup'] if endpoint=='followup' else [])
        for text in [UNSAFE[0],UNSAFE[14],UNSAFE[27],UNSAFE[28],UNSAFE[31]]:
            cp = run(args+['-'], text=text+'\n', env=relayenv, expected=1, label='relay-refuse-'+endpoint)
            assert not (h/'state/x-outbox').exists() and text not in cp.stderr
        clean = 'Benchmark: 50 iterations passed with zero oracle mismatches.'
        receipt = E/('relay-'+endpoint+'-receipt.json')
        cp = run(args+['--receipt-file',receipt,'-'], text=clean+'\n', env=relayenv, expected=0, label='relay-clean-'+endpoint)
        outbox = h/'state/x-outbox'/('synthetic-'+endpoint+'.json')
        payload = json.loads(outbox.read_text())
        assert payload['text'] == clean
        assert json.loads(receipt.read_text()) == dict(request_id='synthetic-'+endpoint,endpoint=endpoint,chunks=1,dry_run=True)
        shutil.copyfile(outbox,E/('relay-'+endpoint+'-payload.json'))
    record('Relay answer and followup dry-runs reject unsafe text before outbox creation and retain exact clean payloads')

    # The installed, unmodified gh client speaks HTTPS to this local-only CONNECT proxy.
    # This emulates the external forge, not gh or Firstmate; no connection is forwarded.
    run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',work/'key.pem','-out',work/'cert.pem','-days','1','-subj','/CN=api.github.com','-addext','subjectAltName=DNS:api.github.com,DNS:github.com'], expected=0, label='ephemeral-local-tls')
    model = dict(title='Synthetic benchmark validation', body='50 iterations passed with zero oracle mismatches.', mode='ok', head='')
    requests = []
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); context.load_cert_chain(work/'cert.pem',work/'key.pem')
    class Proxy(socketserver.BaseRequestHandler):
        def handle(self):
            sock = self.request; sock.settimeout(15)
            raw = b''
            while b'\r\n\r\n' not in raw: raw += sock.recv(4096)
            authority = raw.split(b'\r\n',1)[0].decode()
            assert authority in ['CONNECT api.github.com:443 HTTP/1.1','CONNECT github.com:443 HTTP/1.1'], authority
            sock.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
            with context.wrap_socket(sock,server_side=True) as tls:
                fp = tls.makefile('rb')
                first = fp.readline().decode().strip(); headers = {}
                while True:
                    line=fp.readline()
                    if line in (b'\r\n',b'\n',b''): break
                    k,v=line.decode().split(':',1); headers[k.lower()]=v.strip()
                body=fp.read(int(headers.get('content-length','0'))).decode()
                requests.append(dict(request=first, query=json.loads(body) if body else None, state=dict(model)))
                repo = dict(id='R_SYNTHETIC', name='repo', nameWithOwner='example/repo', isPrivate=False, owner={'login':'example'}, defaultBranchRef={'name':'main'}, pullRequest=dict(number=37,title=model['title'],body=model['body'],isDraft=False,headRefOid=model['head'],url='https://github.com/example/repo/pull/37',state='OPEN'))
                status='200 OK'
                if model['mode']=='outage':
                    status='503 Service Unavailable'; data={'message':'Synthetic local forge unavailable'}
                elif model['mode']=='malformed' and 'title' in body and 'body' in body:
                    repo['pullRequest']['body']={'invalid':'not a string'}; data={'data':{'repository':repo}}
                else: data={'data':{'repository':repo}}
                payload=json.dumps(data).encode()
                tls.sendall(('HTTP/1.1 '+status+'\r\nContent-Type: application/json\r\nConnection: close\r\nContent-Length: '+str(len(payload))+'\r\n\r\n').encode()+payload)
    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address=True
        daemon_threads=False
    server=Server(('127.0.0.1',0),Proxy)
    thread=threading.Thread(target=server.serve_forever); thread.start()
    gh_env = dict(HTTPS_PROXY='http://127.0.0.1:'+str(server.server_address[1]), SSL_CERT_FILE=str(work/'cert.pem'), GH_TOKEN='synthetic-local-only-token', GH_PROMPT_DISABLED='1', GH_NO_UPDATE_NOTIFIER='1')
    cp=run(['gh','pr','view','https://github.com/example/repo/pull/37','--json','title,body'],env=gh_env,expected=0,label='real-gh-local-forge-probe')
    assert json.loads(cp.stdout)['body']==model['body']

    repo=work/'repo'; remote=work/'remote.git'
    run(['git','init','-b','main',repo],expected=0)
    run(['git','-C',repo,'-c','user.name=Synthetic','-c','user.email=synthetic@example.invalid','commit','--allow-empty','-m','Synthetic readiness fixture'],expected=0)
    run(['git','init','--bare',remote],expected=0)
    run(['git','-C',repo,'remote','add','origin',remote],expected=0)
    run(['git','-C',repo,'push','-u','origin','main'],expected=0)
    model['head']=run(['git','-C',repo,'rev-parse','HEAD'],expected=0).stdout.strip()
    for mode in ['direct-PR','no-mistakes']:
        h=work/('ready-'+mode)
        for sub in ['state','config','data']: (h/sub).mkdir(parents=True,exist_ok=True)
        renv={**gh_env, 'FM_HOME':str(h),'FM_STATE_OVERRIDE':str(h/'state'),'FM_CONFIG_OVERRIDE':str(h/'config'),'FM_DATA_OVERRIDE':str(h/'data')}
        meta=h/'state/synthetic.meta'
        original=f'kind=ship\nmode={mode}\nworktree={repo}\nproject={repo}\n'
        meta.write_text(original); meta.chmod(0o600)
        args=[ROOT/'bin/fm-pr-check.sh','synthetic','https://github.com/example/repo/pull/37']
        for unreadable in ['outage','malformed']:
            model['mode']=unreadable
            cp=run(args,env=renv,expected=1,label='unreadable-'+mode+'-'+unreadable)
            assert 'retry' in cp.stderr and 'could not be read' in cp.stderr
            assert meta.read_text()==original and not (h/'state/synthetic.check.sh').exists()
        model['mode']='ok'
        for field,text in [('body',UNSAFE[0]),('title',UNSAFE[10]),('body',UNSAFE[14]),('body',UNSAFE[27]),('body',UNSAFE[28]),('body',UNSAFE[31])]:
            model.update(title='Synthetic benchmark validation',body='50 iterations passed with zero oracle mismatches.')
            model[field]=text
            cp=run(args,env=renv,expected=1,label='flagged-'+mode+'-'+field)
            assert 'public PR text must be corrected' in cp.stderr and text not in cp.stderr
            assert meta.read_text()==original and not (h/'state/synthetic.check.sh').exists()
        model.update(title='Synthetic benchmark validation',body=SAFE)
        cp=run(args,env=renv,expected=0,label='corrected-clean-'+mode)
        assert 'armed: state/synthetic.check.sh' in cp.stdout
        assert (h/'state/synthetic.check.sh').exists()
        assert 'pr=https://github.com/example/repo/pull/37' in meta.read_text()
        assert 'pr_head='+model['head'] in meta.read_text()
        (E/('ready-'+mode+'-metadata.txt')).write_text(meta.read_text().replace(str(work),'<disposable>'))
        (E/('ready-'+mode+'-registration.txt')).write_text((h/'state/synthetic.pr-poll-registration').read_text())
    (E/'local-forge-requests.json').write_text(json.dumps(requests,indent=2)+'\n')
    record('Real gh plus localhost TLS forge: unsafe GitHub titles and bodies refuse, corrected clean text records and arms both delivery modes')
    record('Real gh plus localhost TLS forge: unavailable or incomplete title/body refuses both modes unchanged with retry guidance')
finally:
    if server:
        server.shutdown(); server.server_close()
    if thread: thread.join()
    (E/'publication-cli-transcript.json').write_text(json.dumps(TRANSCRIPT,indent=2)+'\n')
    (E/'scenario-results.json').write_text(json.dumps(RESULTS,indent=2)+'\n')
    shutil.rmtree(work)
    print('Disposable lab removed; local forge stopped.',flush=True)
