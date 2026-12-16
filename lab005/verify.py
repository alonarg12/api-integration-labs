"""Run without arguments for an isolated offline test or supply a local port."""
import json
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from http.client import HTTPConnection
from uuid import uuid4
from offline import server

port = None
prefix = ""
api_key = None


def call(path, data=None, key=None):
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["apikey"] = api_key
    if key:
        headers["Idempotency-Key"] = key
    body = None if data is None else json.dumps(data).encode()
    conn = HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request("GET" if body is None else "POST", prefix + path, body, headers)
        with conn.getresponse() as response:
            return response.status, json.load(response)
    finally:
        conn.close()


class Contract(unittest.TestCase):
    def setUp(self):
        self.key = uuid4().hex
        self.item = {"sku": "CR-42", "quantity": 2}

    def post(self):
        return call("/v1/orders", self.item, self.key)

    def test_health(self):
        self.assertEqual(call("/health"), (200, {"status": "ok"}))

    def test_read_back(self):
        status, order = self.post()
        self.assertEqual(status, 201)
        self.assertEqual(call("/v1/orders/" + order["id"]), (200, order))

    def test_replay(self):
        code, order = self.post()
        self.assertEqual(code, 201)
        self.assertEqual(self.post(), (200, order))

    def test_conflict(self):
        _, order = self.post()
        self.item["quantity"] = 3
        self.assertEqual(self.post()[0], 409)
        self.assertEqual(call("/v1/orders/" + order["id"]), (200, order))

    def test_missing_key(self):
        self.assertEqual(call("/v1/orders", self.item)[0], 400)

    def test_invalid_quantity(self):
        for value in (0, 101, True, "2"):
            self.item["quantity"] = value
            self.assertEqual(self.post()[0], 422)

    def test_missing_order(self):
        self.assertEqual(call("/v1/orders/" + uuid4().hex)[0], 404)

    def test_parallel_retries(self):
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda _: self.post(), range(4)))
        self.assertEqual(sorted(s for s, _ in results), [200, 200, 200, 201])
        self.assertEqual(len({r["id"] for _, r in results}), 1)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        port = int(sys.argv.pop(1))
        unittest.main(verbosity=2)
    else:
        with server(0) as http:
            port = http.server_port
            Thread(target=http.serve_forever, daemon=True).start()
            try:
                unittest.main(verbosity=2)
            finally:
                http.shutdown()
