# F-002 security review

Date: 2026-12-25. Commits reviewed: `6958189` (local worker), `4c72240` (simulator).

| Part | Critical | High | Medium | Low | Info | Verdict |
|---|---|---|---|---|---|---|
| 1. Simulator | 0 | 0 | 0 | 2 | 3 | **PASS** |
| 2. Local worker | 0 | 0 | 2 | 5 | 0 | **PASS**, for trusted input only |
| Overall | 0 | 0 | 2 | 7 | 3 | **PASS** |

The worker is **not a sandbox**. Its limits stop mistakes, not a hostile model. If it is ever given untrusted content
(web pages, vendor documents, outside pull requests), M-1 becomes High and this verdict no longer holds.

## Resolution (added by the orchestrator, 2026-12-25)

| Finding | Status |
|---|---|
| M-2, L-1, L-2, L-4 | Fixed in `scripts/local_worker.py`, with tests. A live worker run had two forbidden commands refused. |
| L-6, L-7, I-1 | Fixed in `simulator/`, with tests. Nine bad configs retried: each gives one error line and exit code 2. |
| M-1 | Open, documented by owner decision: not a sandbox, so trusted project content only. |
| L-3, L-5, I-2, I-3 | Open, documented by owner decision. |

Rest of I-1: a number thousands of digits long inside a list in a config file still ends in a traceback.
The findings below describe the code before these fixes.

## Threat model

| Entry point | Who controls it | What it reaches |
|---|---|---|
| Simulator `--config` and register map | user, or whoever supplied the file | file reads, outbound TCP, terminal |
| Simulator standard input | user or calling script | extra sends only; the text is discarded |
| Simulator TCP client | the listener | received bytes are discarded, never parsed; no listening socket exists |
| Worker brief, agent file, `CLAUDE.md`, files it reads | repo and orchestrator | the model's instructions |
| Worker model output | local model | file edits, pytest, and so any code |

Assets: the owner's files and credentials, the integrity of the repo, and the Claude login. No client or tenant data is
involved, and there is no login or tenant isolation to review in this feature.

## What the worker's limits do and do not protect against

A worker with Bash plus a writable `.py` file can write a test and run it. That code runs as the owner.

| Limit | Does | Does not |
|---|---|---|
| Cleaned environment, `--bare` | keeps `ANTHROPIC_*`, `CLAUDE*`, `OMNIROUTE_*` variables and the login out of the session | stop test code reading `~/.claude/.credentials.json` or other files |
| Loopback check | keeps model traffic on this computer (except L-2) | limit network access from test code |
| `--write` rules | limit the Edit tool | limit files written by test code or pytest options |
| pytest-only Bash rule | block casual shell use | block code execution |
| Timeout, `taskkill /T` | stop a normal process tree on Windows | stop detached processes (L-3) |

Agents without Bash (for example `docs-release`) cannot run code this way, so their limits are much stronger.

## Findings: local worker

### M-1 Medium: worker code runs with the owner's full access
- **Location:** `scripts/local_worker.py:90-91`, `:177`. **Evidence:** follows from the design; not demonstrated with a live worker. `.claude/.credentials.json`,
  `.aws/credentials`, `.ssh`, `.docker/config.json` and `.kube/config` exist in this user's home folder (existence
  checked only, not opened).
- **Impact:** a wrong or manipulated model could read, change or send anything the owner can. Likelihood is low today:
  inputs are the project's own files. The orchestrator reads the diff afterwards, but test code has already run by then,
  and a diff does not show files outside the repo, ignored files or `.git/hooks`.
- **Fix:** run the worker, or at least its tests, in a container or a separate Windows account with only the repo
  available and no outside network. Cheaper first step: remove Bash from the worker and let the orchestrator run tests
  after reading the diff. Until then, correct the docstring and never give the worker untrusted content.

### M-2 Medium: pytest options write and delete outside `--write`
- **Location:** `scripts/local_worker.py:91` (`Bash(python -m pytest:*)`). **Evidence:** demonstrated with pytest directly, in a temporary folder. `--junitxml=<file>` overwrote an existing
  file. `--basetemp=<folder>` deleted that folder's contents when a test used `tmp_path`. The rule accepts any
  arguments; Claude Code's own handling of these options was not tested.
- **Impact:** one bad option can destroy work, with no Python written. An honest mistake is enough.
- **Fix:** allow only exact commands, such as `python -m pytest -q` and named test files, without a wildcard.

### L-1 Low: the environment is filtered by a list of names to remove
- **Location:** `scripts/local_worker.py:69-70`. **Evidence:** demonstrated. Given sample variables, `worker_env` kept `AWS_SECRET_ACCESS_KEY`, `GITHUB_TOKEN`,
  `OPENAI_API_KEY`, `HTTP_PROXY` and `NODE_OPTIONS`. None of these was set in the review shell.
- **Impact:** other credentials would reach the worker. A proxy variable might also carry "local" model traffic
  elsewhere (not demonstrated).
- **Fix:** pass only a short list of needed variables (`PATH`, `SYSTEMROOT`, `TEMP`, `USERPROFILE` and similar).

### L-2 Low: the loopback check can be bypassed with a backslash
- **Location:** `scripts/local_worker.py:62-63`. **Evidence:** demonstrated. `http://evil.test\@127.0.0.1:11434` is accepted; Python reads the host as `127.0.0.1`, but
  Node's URL parser reads it as `evil.test`. Which parser Claude Code uses was not tested.
- **Impact:** prompts and code could leave the computer, but only if someone edits `model-policy.yaml`.
- **Fix:** accept only `http://(localhost|127.0.0.1|[::1]):<port>` with a full-match pattern.

### L-3 Low: detached processes survive, and can defeat the timeout
- **Location:** `scripts/local_worker.py:146-151`, `:180`, `:188`. **Evidence:** demonstrated with a stand-in process. If the parent has exited, `kill_tree` does nothing. With a child
  holding the output pipe and a 2-second timeout, `read_stream` returned after 8.1 seconds, when the child ended. A
  child that never ends would hang the run. On Linux and macOS only the parent is killed (from the code).
- **Impact:** leftover processes, or a stuck run. It needs a child that inherits the worker's output.
- **Fix:** use a Windows Job Object that kills on close, and a process group elsewhere.

### L-4 Low: `--write` accepts control files
- **Location:** `scripts/local_worker.py:78-83`. **Evidence:** demonstrated. `.git/hooks/`, `.claude/`, `CLAUDE.md` and `scripts/` all produce an allow rule. Parent
  paths, absolute paths, drive letters, spaces, wildcards and `.` are correctly refused. Links inside the repo are not
  resolved (from the code).
- **Impact:** an orchestrator mistake could let the worker change its own rules or plant a Git hook. Claude Code may
  add its own protection; not tested.
- **Fix:** refuse `.git`, `.claude`, `CLAUDE.md` and `scripts/local_worker.py`; resolve the path and check it is in the repo.

### L-5 Low: the worker may inherit extra permissions from settings files
- **Location:** `scripts/local_worker.py:92-95`. **Evidence:** not demonstrated. The command does not restrict settings sources. In Claude Code 2.1.354, the help text
  says `--restricted` ignores user, project and local settings; it does not say so for `--bare`. No allow rules exist
  in those files today.
- **Impact:** a later "always allow" choice in the main session could silently widen the worker's access.
- **Fix:** test adding `--restricted`, which also confines file tools to the working folders.

## Findings: simulator

### L-6 Low: terminal control characters reach the screen
- **Location:** `simulator/cli.py:17-18`, used at `:41` and `:53`. **Evidence:** demonstrated. A `host` or `format` containing `\u001b[31m` or `\u0007` is printed raw. `_ascii` escapes
  non-ASCII characters and line breaks only.
- **Impact:** a config file from someone else could recolour, retitle or disguise terminal output.
- **Fix:** also escape every character below 0x20, and 0x7f.

### L-7 Low: `register_map` accepts Windows network paths
- **Location:** `simulator/config.py:172`. **Evidence:** demonstrated up to path building: `//evil.test/share/m.toml` becomes `\\evil.test\share\m.toml`. It was
  not opened. Opening such a path can make Windows send the user's hashed login to that server.
- **Impact:** needs the user to run a hostile config. Reading other local files this way reveals only parse errors.
- **Fix:** refuse paths starting with two slashes or backslashes, for `register_map` at least.

### Info
| ID | Location | Evidence | Fix |
|---|---|---|---|
| I-1: some bad configs crash with a traceback, exit code 1 instead of 2 | `simulator/config.py:138`, `:186-191`; `simulator/register_map.py:33-37` | Demonstrated: 5,000-digit seed, very long hexadecimal seed, 20,000 nested brackets, null character in `register_map`. File size is not limited (from the code). | Catch `ValueError` and `RecursionError` when loading; set a maximum seed. |
| I-2: standard input has no rate limit | `simulator/clock.py:9`, `:37-38` | Demonstrated: 20,000 piped lines produced 20,001 frames within 4 seconds. The queue has no size limit. | Merge waiting triggers, for example with a queue of size 1. |
| I-3: any target host is allowed without a notice | `simulator/config.py:117-121` | From the code. The data is synthetic (accepted, A3), but a typo could send it to a stranger's server. | Print a one-line notice when the host is not loopback. |

## Checked, no problem found
- **Secrets:** a pattern search of tracked files found none. Git history was not scanned.
- **Serial numbers:** all are plainly fake (`SIM...`), and other prefixes are refused.
- **Network:** outbound only, 5-second timeout, received data discarded.
- **Injection:** frames are built with `json.dumps`; no shell, `eval` or unsafe deserialisation. Worker commands are
  passed as a list, not through a shell.
- **Accepted items** (plain TCP, frame size, placeholder registers): consequences are no worse than stated.

## Limits of this review
- `bandit`, `gitleaks` and `pip-audit` are not installed, so none was run. The simulator has no third-party runtime
  dependencies; `pyyaml` and `pytest` were not checked for known vulnerabilities.
- The AI worker was not started, so Claude Code's enforcement of its permission rules is `⚠ needs verification`.
- Three simulator tests used invalid host names and may have caused DNS lookups. No other traffic left localhost.
- Temporary test files were deleted.
