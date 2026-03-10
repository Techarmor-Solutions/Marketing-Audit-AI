"""
client.py — Manage ~/clients/ folder structure and active client tracking.

Usage:
  python3 client.py get               — print active client name
  python3 client.py set "Acme Corp"  — set active client
  python3 client.py dir              — print today's output directory (creates it)
  python3 client.py list             — list all clients
"""
import sys
import json
from datetime import date
from pathlib import Path
from config import CLIENTS_DIR, CLIENT_CONFIG_PATH


def get_active_client() -> str:
    """Return active client name, or '_default' if none set."""
    if CLIENT_CONFIG_PATH.exists():
        try:
            data = json.loads(CLIENT_CONFIG_PATH.read_text())
            return data.get("client", "_default")
        except Exception:
            pass
    return "_default"


def set_active_client(name: str) -> None:
    """Set active client name."""
    CLIENT_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CLIENT_CONFIG_PATH.write_text(json.dumps({"client": name}, indent=2))


def get_output_dir(client: str = None) -> Path:
    """Get (and create) today's output directory for the active client."""
    if client is None:
        client = get_active_client()
    today = date.today().isoformat()
    out_dir = CLIENTS_DIR / client / today
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir


def save_report(filename: str, content: str, client: str = None) -> Path:
    """Save a report file to the client's output directory."""
    out_dir = get_output_dir(client)
    out_path = out_dir / filename
    out_path.write_text(content, encoding="utf-8")
    return out_path


def list_clients() -> list:
    """List all client folders."""
    if not CLIENTS_DIR.exists():
        return []
    return [d.name for d in sorted(CLIENTS_DIR.iterdir()) if d.is_dir()]


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "get"

    if cmd == "get":
        print(get_active_client())

    elif cmd == "set":
        if len(sys.argv) < 3:
            print("Usage: client.py set \"Client Name\"", file=sys.stderr)
            sys.exit(1)
        name = sys.argv[2]
        set_active_client(name)
        print(f"Active client set to: {name}")

    elif cmd == "dir":
        print(get_output_dir())

    elif cmd == "list":
        clients = list_clients()
        if clients:
            for c in clients:
                print(c)
        else:
            print("No clients yet.")

    else:
        print(f"Unknown command: {cmd}", file=sys.stderr)
        sys.exit(1)
