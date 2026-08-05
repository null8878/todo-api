#!/usr/bin/env python3
"""REST API for todos using only the Python standard library."""

import argparse
import json
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

TODO_FIELDS = {"id", "title", "completed"}


class TodoStore:
    def __init__(self, path):
        self.path = path
        self.lock = threading.Lock()
        self.todos = {}
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as fh:
                for item in json.load(fh):
                    self.todos[item["id"]] = item

    def persist(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(list(self.todos.values()), fh, indent=2)
        os.replace(tmp, self.path)

    def list(self):
        return list(self.todos.values())

    def get(self, todo_id):
        return self.todos.get(todo_id)

    def create(self, data):
        title = (data.get("title") or "").strip()
        if not title:
            raise ValueError("title is required")
        todo = {
            "id": uuid.uuid4().hex,
            "title": title,
            "completed": bool(data.get("completed", False)),
        }
        with self.lock:
            self.todos[todo["id"]] = todo
            self.persist()
        return todo

    def update(self, todo_id, data):
        with self.lock:
            todo = self.todos.get(todo_id)
            if todo is None:
                return None
            if "title" in data:
                title = (data.get("title") or "").strip()
                if not title:
                    raise ValueError("title cannot be empty")
                todo["title"] = title
            if "completed" in data:
                todo["completed"] = bool(data.get("completed"))
            self.persist()
            return todo

    def delete(self, todo_id):
        with self.lock:
            todo = self.todos.pop(todo_id, None)
            if todo is not None:
                self.persist()
            return todo


class TodoHandler(BaseHTTPRequestHandler):
    store = None

    def _send(self, code, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        return json.loads(self.rfile.read(length) or b"{}")

    def _route(self):
        parsed = urlparse(self.path)
        parts = [p for p in parsed.path.split("/") if p]
        if not parts or parts[0] != "todos":
            return None, None
        todo_id = parts[1] if len(parts) > 1 else None
        if len(parts) > 2:
            return None, None
        return "todos", todo_id

    def do_GET(self):
        resource, todo_id = self._route()
        if resource != "todos":
            self._send(404, {"error": "not found"})
            return
        if todo_id is None:
            self._send(200, self.store.list())
            return
        todo = self.store.get(todo_id)
        if todo is None:
            self._send(404, {"error": "not found"})
        else:
            self._send(200, todo)

    def do_POST(self):
        if self._route() != ("todos", None):
            self._send(404, {"error": "not found"})
            return
        try:
            data = self._read_json()
            todo = self.store.create(data)
        except ValueError as exc:
            self._send(400, {"error": str(exc)})
        except json.JSONDecodeError:
            self._send(400, {"error": "invalid JSON"})
        else:
            self._send(201, todo)

    def do_PUT(self):
        resource, todo_id = self._route()
        if resource != "todos" or todo_id is None or todo_id == "todos":
            self._send(404, {"error": "not found"})
            return
        try:
            data = self._read_json()
            todo = self.store.update(todo_id, data)
        except ValueError as exc:
            self._send(400, {"error": str(exc)})
        except json.JSONDecodeError:
            self._send(400, {"error": "invalid JSON"})
        else:
            if todo is None:
                self._send(404, {"error": "not found"})
            else:
                self._send(200, todo)

    def do_DELETE(self):
        resource, todo_id = self._route()
        if resource != "todos" or todo_id is None or todo_id == "todos":
            self._send(404, {"error": "not found"})
            return
        todo = self.store.delete(todo_id)
        if todo is None:
            self._send(404, {"error": "not found"})
        else:
            self._send(200, todo)

    def log_message(self, fmt, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description="Todo REST API (stdlib only)")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", default="todos.json", help="JSON persistence file (default: todos.json)")
    args = parser.parse_args()

    TodoHandler.store = TodoStore(args.db)
    server = ThreadingHTTPServer((args.host, args.port), TodoHandler)
    print(f"Serving todo API on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
