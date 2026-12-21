# SPDX-License-Identifier: Apache-2.0
"""Rebuild a local Knolo image and verify the supplied and live query evidence."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading

import check


ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / "node_modules" / "@knolo"
EVIDENCE = ROOT / "evidence"
CARDS = ("returns", "spacing", "identity")
QUESTION = "repeated footnote returns"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def rpc(child, number, method, params):
    request = {"jsonrpc": "2.0", "method": method, "params": params}
    if number is not None:
        request["id"] = number
    child.stdin.write(json.dumps(request) + "\n")
    child.stdin.flush()
    if number is None:
        return
    for line in child.stdout:
        response = json.loads(line)
        if response.get("id") != number:
            continue
        require("error" not in response, str(response.get("error")))
        result = response["result"]
        require(not result.get("isError"), str(result.get("content", "")))
        return result
    raise RuntimeError("MCP stopped before responding")


def query(node, run, pin, question, passage):
    server = TOOLS / "mcp/bin/knolo-mcp.mjs"
    with subprocess.Popen([node, server, "--config", run["cwd"] / "reader.json"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, **run) as child:
        watchdog = threading.Timer(35, child.kill)
        watchdog.start()
        try:
            rpc(child, 1, "initialize", {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "note-return", "version": "1.0.0"},
            })
            rpc(child, None, "notifications/initialized", {})
            result = rpc(child, 2, "tools/call", {
                "name": "knolo_search",
                "arguments": {"query": question, "imageIds": ["proof"]},
            })["structuredContent"]
            require(len(result["hits"]) == 1, "Expected exactly one relevant rule")
            hit = result["hits"][0]
            require(hit["stateRoot"] == pin["stateRoot"], "Unexpected image root")
            loaded = rpc(child, 3, "tools/call", {
                "name": "knolo_get",
                "arguments": {key: hit[key] for key in ("imageId", "objectId", "stateRoot")},
            })["structuredContent"]
            require(passage in loaded["content"], "Unexpected evidence")
            return result["receipts"][0]["receiptId"], hit["objectId"]
        finally:
            child.stdin.close()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            finally:
                watchdog.cancel()


def covers_returns(bundle, object_id):
    """Bind the requested rule to the verified query plan and retrieved object."""
    receipt = json.loads(bundle.read_text(encoding="utf-8"))["receipt"]
    result = receipt["queryResult"]
    terms = result["plan"]["textQuery"]["terms"]
    return (receipt["query"] == QUESTION
            and [term["text"] for term in terms] == QUESTION.split()
            and [hit["objectId"] for hit in result["hits"]] == [object_id]
            and [hit["objectId"] for hit in receipt["returned"]] == [object_id])


def replay(work, prepare):
    node = shutil.which("node")
    require(node and (TOOLS / "cli").is_dir(), "Run npm ci --ignore-scripts first")
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR") if k in os.environ}
    env.update({k: str(work) for k in ("HOME", "USERPROFILE", "TEMP", "TMP", "TMPDIR")})
    run = dict(cwd=work, env=env, encoding="utf-8")

    def tool(package, *args):
        name = "knolo" if package == "cli" else "knolo-" + package
        program = TOOLS / package / "bin" / (name + ".mjs")
        return subprocess.check_output([node, program, *args], timeout=35, **run).strip()

    # Only these three authored rules enter the build, even in a busy checkout.
    cards = work / "rules"
    cards.mkdir()
    for card in CARDS:
        name = card + ".md"
        source = ROOT / "rules" / name
        require(source.is_file() and not source.is_symlink(), "Invalid rule file")
        (cards / name).write_text(source.read_text(encoding="utf-8"),
                                  encoding="utf-8", newline="\n")
    write_json(work / "box.json", {
        "output": "built", "grokHome": str(work), "agentId": "proof",
        "scopes": {
            "files": {"roots": [str(cards)]}, "skills": {"roots": []},
            "memory": {"roots": []}, "transcripts": {"roots": []},
        },
    })
    tool("box", "build", "--config", "box.json")
    built = work / "built"
    scopes = json.loads((built / "pins.json").read_text(encoding="utf-8"))["scopes"]
    require(set(scopes) == {"files"}, "Unexpected image scope")
    pin = {k: scopes["files"][k] for k in ("sha256", "stateRoot")}
    image = built / "files.v5"
    require(hashlib.sha256(image.read_bytes()).hexdigest() == pin["sha256"], "Wrong image")
    tool("cli", "verify", image)
    (work / "audit").mkdir()
    tool("cli", "mount", "add", "sha256:" + pin["sha256"], "--path", image,
         "--policy", built / "policy.json", "--config", "reader.json", "--id", "proof",
         "--agent", "editor", "--audit-dir", work / "audit")
    def export(question, passage, filename):
        receipt, object_id = query(node, run, pin, question, passage)
        bundle = work / filename
        tool("cli", "receipt", "export", receipt, "--config", "reader.json",
             "--redact", "--out", bundle)
        return bundle, object_id

    def report(bundle):
        output = {action: tool("cli", "receipt", action, bundle, "--pack", image)
                  for action in ("verify", "cite")}
        verdict = json.loads(output["verify"])
        require(verdict["ok"] and verdict["decision"] == "allow", "Receipt is not allowed")
        return output

    live, object_id = export(QUESTION, "Expect #c3, find #c2.", "query.json")
    current = report(live)
    require(covers_returns(live, object_id), "Live citation misses the return rule")
    other, other_id = export("intervening whitespace", "Its zero-based position is 28", "other.json")
    report(other)
    require(other_id != object_id and not covers_returns(other, object_id),
            "A receipt for spacing cannot establish a return check")
    print("CONTROL valid whitespace receipt rejected for footnote returns")
    print(json.dumps(pin))
    print("Retrieved", object_id)
    print(current["verify"])
    print(current["cite"])
    if prepare:
        EVIDENCE.mkdir()
        shutil.copyfile(image, EVIDENCE / "proof.v5")
        shutil.copyfile(live, EVIDENCE / "query.json")
        write_json(EVIDENCE / "pin.json", pin)
        for action, output in current.items():
            (EVIDENCE / (action + ".txt")).write_text(output + "\n", encoding="utf-8", newline="\n")
        return
    require((EVIDENCE / "proof.v5").read_bytes() == image.read_bytes(), "Image differs")
    require(json.loads((EVIDENCE / "pin.json").read_text()) == pin, "Pin differs")
    saved = report(EVIDENCE / "query.json")
    require(covers_returns(EVIDENCE / "query.json", object_id), "Stored citation is unrelated")
    for action, output in saved.items():
        expected = (EVIDENCE / (action + ".txt")).read_text(encoding="utf-8").strip()
        require(output == expected, "Stored output changed for " + action)
    print("PASS rebuilt image, stored receipt and new local MCP receipt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true", help="create a new evidence directory")
    options = parser.parse_args()
    check.run_cases()
    with tempfile.TemporaryDirectory(prefix="note-return-") as temp:
        replay(Path(temp), options.prepare)
