#!/usr/bin/env python3
"""Run the OFAC screening demo flow against a running stack."""

import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path


def get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read())


def post(url: str, body: dict) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read())


def wait_endpoint(url: str, max_attempts: int = 30) -> None:
    for attempt in range(1, max_attempts + 1):
        try:
            get(url)
            print(f"\033[92m[OK] {url}\033[0m")
            return
        except Exception:
            time.sleep(2)
    print(f"\033[91m[ERROR] Endpoint did not become available in time: {url}\033[0m")
    sys.exit(1)


def pretty(data: dict | list) -> str:
    return json.dumps(data, indent=2)


def main() -> None:
    parser = argparse.ArgumentParser(description="OFAC screening demo flow")
    parser.add_argument("--transaction-id", default="TXN-DEMO-1001", help="Transaction ID to use")
    parser.add_argument("--decision", default="ESCALATE", help="Analyst decision (APPROVE/ESCALATE/REJECT)")
    parser.add_argument("--analyst-user", default="analyst.demo", help="Analyst username")
    args = parser.parse_args()

    transaction_id = args.transaction_id
    backend = "http://localhost:8080/api"
    ml = "http://localhost:8001"

    print("\033[96mVerifying required services are up...\033[0m")
    wait_endpoint(f"{ml}/health")
    wait_endpoint(f"{backend}/health")

    print("\033[96mSubmitting screening request...\033[0m")
    screen_result = post(f"{backend}/screening", {
        "transactionId": transaction_id,
        "senderName": "Acme Trading LLC",
        "receiverName": "Ali Reza Holdings",
        "senderCountry": "US",
        "receiverCountry": "IR",
        "amount": 12500,
        "currency": "USD",
    })
    print(pretty(screen_result))

    print("\033[96mReading filtered queue (PENDING_REVIEW)...\033[0m")
    pending_cases = get(f"{backend}/screening/cases?workflowStatus=PENDING_REVIEW")
    print(pretty(pending_cases))

    print("\033[96mSubmitting analyst decision...\033[0m")
    decision_result = post(f"{backend}/screening/cases/{transaction_id}/decision", {
        "decision": args.decision,
        "analystUser": args.analyst_user,
        "comment": "Decision submitted by demo automation",
    })
    print(pretty(decision_result))

    print("\033[96mFetching audit trail...\033[0m")
    audit_result = get(f"{backend}/screening/cases/{transaction_id}/audit")
    print(pretty(audit_result))

    print("\033[92mDemo flow completed successfully.\033[0m")


if __name__ == "__main__":
    main()
