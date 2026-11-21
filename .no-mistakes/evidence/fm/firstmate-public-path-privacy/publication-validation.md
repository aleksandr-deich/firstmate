# Publication privacy: live local CLI evidence

## Scope and result

All six scoped scenarios passed against the real Firstmate executables at the target commit.
No source changes, real PR reads/edits, public comments, production credential access, fleet operations, linters, or full-suite execution occurred.
All text, identities, repositories, tokens, and forge records below are synthetic.

Readiness used installed `gh 2.104.0` and real `jq`, with every HTTPS connection sent to an ephemeral localhost TLS/CONNECT forge emulator.
The emulator never forwards connections, so these results prove local readiness behavior, not authentication or integration with a real GitHub tenant.
Relay used its real documented dry-run mode, not a simulated Firstmate executable or live Relay service.
Generated instructions were rendered by `fm-brief.sh` and their emitted checker commands executed; this does not claim that an LLM follows the instructions.

## 1. Private paths and local URL adversaries

`bin/fm-public-text-check.sh <outgoing-file>` refused all 32 synthetic private inputs with exit 1, without changing their bytes or echoing the rejected text.
Inputs included terminal personal homes, Windows homes, private Firstmate evidence, session temporary directories, private IPv4/IPv6 and mapped IPv6, unspecified hosts, localhost subdomains, Markdown wrappers, adjacent table references, and punctuation-bearing URL credentials.

Representative input:

```text
Evidence: http://reader:p*ss@192.168.1.20/report
```

Actual diagnostic:

```text
error: publication text contains a local or private reference at line 1; retain evidence privately and supply public facts or a verified public URL
```

The terminal-directory input `Working directory: /private/tmp/claude-501` and Markdown input `Evidence: **http://192.168.1.20**` produced the same location-only refusal.
The full input/result pairs are retained in `publication-cli-transcript.json`.

## 2. Safe examples and facts

The same executable accepted a complete factual explanation through both file input and stdin, exit 0 with no diagnostics and no input mutation.
It retained generic `~/.config/app/settings.json`, `/opt/homebrew`, `/tmp/example.txt`, `/usr/bin/env`, `/etc/hosts`, `/dev/null`, `/api/v1/users`, and `<user>/<session>` placeholders.
It also accepted URL paths such as `https://example.org/docs/(v1)~`, punctuation-bearing public URL credentials, public IPv6, and `localhost.example.org` lookalikes.
These URLs are synthetic parser examples, not asserted publicly verified evidence links.
A missing input file refused with `error: publication text is unreadable`.

## 3. Generated publication commands

Executed:

```sh
bin/fm-brief.sh privacy-direct-PR synthetic-example --mode direct-PR
bin/fm-brief.sh privacy-no-mistakes synthetic-example --mode no-mistakes
```

For each generated brief, extracted the actual executable command from its public-publication section and ran it with private proof and then the safe explanation above.
Both commands refused private proof (exit 1) and accepted safe facts (exit 0).
The rendered contracts are retained as `generated-direct-PR.md` and `generated-no-mistakes.md`.
They disclose the GitHub-only automatic refusal and external no-mistakes generated-description prevention limitation.

## 4. Relay dry-run publication boundary

Ran real `bin/fm-x-reply.sh synthetic-answer -` and `bin/fm-x-reply.sh synthetic-followup --followup -` with an isolated home, `FMX_DRY_RUN=1`, explicit X platform/budget, and a non-listening localhost Relay URL.
Personal proof paths, credential-bearing private URLs, and unspecified IPv4/IPv6/mapped hosts each refused before any outbox was created.
Diagnostics did not echo rejected references.

Corrected factual text succeeded for both methods with the exact payload:

```json
{"request_id":"synthetic-answer","text":"Benchmark: 50 iterations passed with zero oracle mismatches."}
```

```json
{"request_id":"synthetic-followup","text":"Benchmark: 50 iterations passed with zero oracle mismatches.","endpoint":"followup"}
```

Receipts report the corresponding endpoint, one chunk, and `dry_run: true`.
Both payloads and receipts are retained separately.

## 5. Flagged-to-clean GitHub readiness, both delivery modes

Created a disposable git repository and local bare remote, committed/pushed a synthetic head, and configured isolated task metadata for each of `direct-PR` and `no-mistakes`.
The real `gh pr view ... --json title,body` read synthetic GraphQL records over localhost TLS.
Then ran:

```sh
bin/fm-pr-check.sh synthetic https://github.com/example/repo/pull/37
```

Flagged body, flagged title, credential-bearing private URL, and unspecified-address body cases all returned exit 1, left metadata unchanged, and created no merge-monitor executable.
Actual final diagnostic:

```text
error: public PR text must be corrected before reporting ready; original evidence stays private
```

After correcting the synthetic title/body to the safe explanation, both modes returned exit 0:

```text
armed: state/synthetic.check.sh
```

Both stored the canonical synthetic PR URL and the real disposable git head and published a registration file.
Metadata and registrations for both modes are retained.
No monitor was launched: registration creates local files only.
The isolated home emitted an expected advisory that no supervision watcher was running; none was started or needed for this registration-only check.

## 6. Unreadable GitHub text, both delivery modes

For both modes, the localhost forge returned HTTP 503 and then an invalid structured body value.
Real `gh` returned a failed read; readiness returned exit 1 with:

```text
error: public PR text could not be read; readiness is unconfirmed; retry when the forge is available
```

Each refusal left the original metadata byte-for-byte unchanged and created no merge-monitor executable.
The same task subsequently registered successfully when readable safe text was restored (scenario 5).

## Commands and retained evidence

- Baseline inspection: `git status --short`, target/base `git diff --stat`, and focused source/diff reads.
- Live driver: `python3 <evidence-dir>/drive-publication.py` (run from the current repository).
- Targeted existing regression: `bin/fm-test-run.sh tests/fm-public-text-check.test.sh --json <evidence-dir>/checker-regression-timing.json`; exit 0, 3336 ms total.
- Product command/input/exit/stdout/stderr evidence: `publication-cli-transcript.json`.
- Real gh GraphQL requests and the synthetic forge state for each: `local-forge-requests.json`.
- Product outputs: generated briefs, Relay payloads/receipts, readiness metadata/registrations.
- Final `git status --short` and `git diff --exit-code` confirmed no project changes.

An initial emulator attempt supplied JSON null for a body; gh normalized that to a valid empty string, so it did not exercise an unreadable CLI response.
The fixture was corrected to an invalid body type and the six-scenario driver rerun successfully.
The local proxy also denied an auxiliary gh telemetry connection to `cafe.github.com`; nothing was forwarded, and required gh reads and all child exit statuses completed successfully.
Path substitutions in retained evidence replace only incidental code-root and disposable-lab locations, not synthetic publication inputs or diagnostic behavior.

The TLS server was shut down and joined, all foreground commands completed, and all disposable homes, repositories, certificates, keys, and temporary test files were removed.
No background process remains from this validation.
This is a CLI-only change, so no screenshot is applicable.
Real PR delivery, CI, worker closure, and stow remain owned by other phases; they were not executed or claimed here.
