"""Exercise the local edge only. No credentials are printed."""
import http.client
import json
import time
import unittest
from prepare import target
import verify


def probe(path, expected, key=None):
    conn = http.client.HTTPConnection("127.0.0.1", 19088, timeout=12)
    try:
        conn.request("GET", path, headers={"apikey": key} if key else {})
        response = conn.getresponse()
        body = response.read()
        print(path, response.status, "expected", expected,
              "edge-id", response.getheader("X-Lab-Request-ID", "-"))
        if response.status != expected:
            raise SystemExit("Unexpected status. Check logs and the quota window.")
        if expected == 200 and json.loads(body).get("status") != "ok":
            raise SystemExit("Unexpected health response")
        if expected == 502 and not (response.getheader("X-Kong-Request-Id")
                                    or "kong" in response.getheader("Server", "").lower()
                                    or b"upstream" in body.lower()):
            raise SystemExit("502 origin unclear. Check Kong and edge logs.")
    finally:
        conn.close()


def main():
    config = json.loads(target.read_text(encoding="utf-8"))
    keys = {c["username"]: c["keyauth_credentials"][0]["key"]
            for c in config["consumers"]}
    a, b = keys["alpha"], keys["beta"]
    probe("/lab/health", 401)
    probe("/lab/health", 200, a)
    probe("/unmapped/health", 404, a)
    probe("/fault/health", 502, a)
    verify.port = 19088
    verify.prefix = "/lab"
    verify.api_key = a
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(verify.Contract)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
    if time.time() % 60 > 53:
        time.sleep(61 - time.time() % 60)
    for code in (200, 200, 429):
        probe("/quota/health", code, a)
    probe("/quota/health", 200, b)
    print("PASS: 8 contract tests and 8 gateway probes")


if __name__ == "__main__":
    main()
