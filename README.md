# todo-api

A REST API for todos built entirely on the Python standard library (`http.server` + `json`) with in-memory storage and JSON file persistence.

## Features

- `GET /todos` — list all todos
- `GET /todos/<id>` — fetch one todo
- `POST /todos` — create a todo (`{"title": "...", "completed": false}`)
- `PUT /todos/<id>` — update title and/or completed
- `DELETE /todos/<id>` — delete a todo
- Persists to `todos.json` on every mutation
- Thread-safe storage, no external framework or dependencies

## Usage

```bash
# Start the server (default port 8000)
python3 todo_api.py

# Custom host / port / database file
python3 todo_api.py --host 0.0.0.0 --port 9000 --db my-todos.json
```

Exercise it with curl:

```bash
# Create
curl -s -X POST http://127.0.0.1:8000/todos \
  -H "Content-Type: application/json" \
  -d '{"title": "Write a todo app", "completed": false}'

# List
curl -s http://127.0.0.1:8000/todos

# Update (use the returned id)
curl -s -X PUT http://127.0.0.1:8000/todos/<id> \
  -H "Content-Type: application/json" \
  -d '{"completed": true}'

# Delete
curl -s -X DELETE http://127.0.0.1:8000/todos/<id>
```

## License

MIT, 2026, Edward Clark.
