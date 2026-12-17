"""Generate the private, local Kong DB-less configuration before starting Compose."""
from pathlib import Path
import json
import secrets

target = Path(__file__).resolve().parent / "runtime" / "kong.json"


def service(name, path, port, limited=False):
    route = {"name": name + "-route", "paths": [path], "strip_path": True}
    if limited:
        route["plugins"] = [{"name": "rate-limiting", "config": {
            "minute": 2, "policy": "local", "limit_by": "consumer"}}]
    return {"name": name, "host": "api", "port": port, "protocol": "http",
            "retries": 0, "connect_timeout": 2000, "routes": [route]}


def build():
    return {
        "_format_version": "3.0",
        "services": [service("orders", "/lab", 8000),
                     service("quota", "/quota", 8000, True),
                     service("fault", "/fault", 7999)],
        "plugins": [{"name": "key-auth", "config": {
            "key_names": ["apikey"], "key_in_header": True,
            "key_in_query": False, "key_in_body": False, "hide_credentials": True}}],
        "consumers": [{"username": name, "keyauth_credentials": [
            {"key": secrets.token_hex(24)}]} for name in ("alpha", "beta")]
    }


if __name__ == "__main__":
    target.parent.mkdir(exist_ok=True)
    if target.exists():
        print("Keeping existing local configuration.")
    else:
        with target.open("x", encoding="utf-8") as output:
            json.dump(build(), output, indent=2)
        print("Created runtime/kong.json. Keep it private.")
