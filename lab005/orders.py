"""Process-local order service shared by the two HTTP adapters."""
from threading import Lock
from uuid import uuid4
import re


class Orders:
    def __init__(self):
        self.lock = Lock()
        self.entries = {}
        self.keys = {}

    def create(self, payload, key):
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", key or ""):
            return 400, {"error": "invalid_idempotency_key"}
        if not isinstance(payload, dict) or set(payload) != {"sku", "quantity"}:
            return 422, {"error": "invalid_fields"}
        sku, qty = payload["sku"], payload["quantity"]
        if not isinstance(sku, str) or not re.fullmatch(r"[A-Z0-9-]{1,32}", sku):
            return 422, {"error": "invalid_sku"}
        if type(qty) is not int or not 1 <= qty <= 100:
            return 422, {"error": "invalid_quantity"}
        with self.lock:
            if key in self.keys:
                order = self.entries[self.keys[key]]
                if (sku, qty) != (order["sku"], order["quantity"]):
                    return 409, {"error": "key_conflict"}
                return 200, order
            uid = uuid4().hex
            order = {"id": uid, "sku": sku, "quantity": qty, "status": "accepted"}
            self.entries[uid] = order
            self.keys[key] = uid
            return 201, order

    def get(self, uid):
        with self.lock:
            if uid in self.entries:
                return 200, self.entries[uid]
            return 404, {"error": "order_not_found"}
