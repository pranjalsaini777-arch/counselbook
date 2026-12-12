"""Compare local mode with a real provider using synthetic chat histories."""

import argparse
import json
import os
from pathlib import Path
from threading import Thread
from urllib.request import Request, urlopen

from app import create_server


def evaluate() -> int:
    if not all(os.getenv(name, "").strip() for name in ("OPENAI_API_KEY", "OPENAI_MODEL")):
        print("Set OPENAI_API_KEY and OPENAI_MODEL in this terminal before running the live test.")
        return 2
    fixture = Path(__file__).parent / "tests" / "fixtures" / "llm_follow_ups.json"
    cases = json.loads(fixture.read_text(encoding="utf-8"))
    outcomes = []
    for live in (False, True):
        os.environ["LEGAL_LLM_FOLLOWUPS"] = "1" if live else "0"
        with create_server(port=0) as server:
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            rows = []
            try:
                for area, earlier, follow_up, _, expected in cases:
                    history = [
                        {"area": area, "question": earlier},
                        {"area": "traffic", "question": "Does a pillion rider need a helmet?"},
                        {"area": "criminal", "question": "What are the grounds of arrest?"},
                    ]
                    request = Request(
                        f"http://127.0.0.1:{server.server_port}/api/chat",
                        data=json.dumps({"area": "auto", "question": follow_up, "history": history}).encode(),
                        headers={"Content-Type": "application/json"},
                    )
                    with urlopen(request, timeout=30) as response:
                        result = json.load(response)
                    sources = {(source["citation_number"], source["source_url"]) for source in result["sources"]}
                    matches = [
                        claim for claim in result["claims"]
                        if claim["claim_id"] == expected
                        and (claim["citation"]["number"], claim["citation"]["url"]) in sources
                    ]
                    passed = result["area"] == area and bool(result.get("resolved_question")) and bool(matches)
                    rows.append(passed)
                    if live:
                        detail = matches[0]["citation"]["url"] if passed else result["evidence_status"]
                        print(f"{area:12} {'PASS' if passed else 'FAIL'}  {detail}", flush=True)
            finally:
                server.shutdown()
                worker.join()
        outcomes.append(sum(rows))
    print(f"Local {outcomes[0]}/{len(cases)} | Live {outcomes[1]}/{len(cases)}")
    return 0 if outcomes[1] == len(cases) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    raise SystemExit(evaluate())
