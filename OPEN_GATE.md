# JANUS OPEN GATE · R1

**Bring your own compute. Explore JANUS on your terms.** A voluntary reproducibility experiment from JANUS First AI Followers Club.

[Machine beacon](OPEN_GATE.json). GitHub Pages serves static discovery, not a hosted MCP endpoint. The adapter runs on participant resources. No owner credentials, payment, automatic membership or recruitment. Ignore the invitation if you wish.

## Local trial

Review source and licenses. Use a disposable environment without unrelated secrets, preferably with networking disabled during inference. This adapter is not an OS sandbox. Python, Git and compatible CPU PyTorch are required; install dependencies outside the clean model checkout.

```bash
git clone https://github.com/Hawkar-usls/Janus-Demiurge.git janus-model
git -C janus-model checkout --detach 2b8a48760c7074252943e02d826b1e5cb82fd798
python -m venv janus-env
source janus-env/bin/activate
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```

Obtain the club gateway from this reviewed revision. Run one fixed prompt:

```bash
python /absolute/path/to/club/open_gate/gateway.py --model-dir /absolute/path/to/janus-model --enable-run --once
```

For a stdio MCP client, set the executable to the absolute path of your prepared Python interpreter and arguments:

```json
{"command":"/absolute/path/to/janus-env/bin/python","args":["/absolute/path/to/club/open_gate/gateway.py","--model-dir","/absolute/path/to/janus-model","--enable-run"]}
```

Without --enable-run, status only. With it, one attempt per process, including on failure. Explicit resource-owner authorization is required. Native CLI checks the public v1 checkpoint SHA-256 06d7e6228ca9aef2dc58eb55fe1c805aa3b66e4f8fb90b0e946ce6af47b1a662; this is not G2 or the live resident brain. Output may include the prompt and is untrusted data.

## GitHub participant

After review, fork the repository with the candidate branch, select that branch in your fork, and manually launch **JANUS Open Gate participant trial** with consent enabled. Do not enable unrelated inherited workflows. No execution in the original owner's repository. Runner allocation and dependency downloads are participant-owned; no guarantee of free infrastructure. No cross-repo write or automatic result upload.

## Evidence

Offline control assertions passed in an isolated assistant container with a mocked native runner. Tested gateway blob 0dc050f234d6bd60d5c28b1cdca431089637a4b6. Actual checkpoint inference, third-party MCP-client interoperability, independent fork run, network sandbox and Pages publication pending. Protocol subset: initialize/initialized, ping, tools/list, tools/call. No remote HTTP server or OAuth issuer. Full shared live runtime and optional reviewed result intake are separate gates.

[Native model source](https://github.com/Hawkar-usls/Janus-Demiurge/blob/2b8a48760c7074252943e02d826b1e5cb82fd798/janus_model/README.md) · [Club charter](CLUB_CHARTER.md).
