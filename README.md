# TodoEmpanadas API

A simple FastAPI backend for managing todo items.

## Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the server:
```bash
python main.py
```

Or with uvicorn directly:
```bash
uvicorn main:app --reload
```

3. Access the API:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs

## Deployment to Fly.io

1. Install flyctl
2. Login: `fly auth login`
3. Deploy: `fly deploy`

The app will be available at: https://todoempanadas-wansoft.fly.dev

## API Endpoints

- `GET /` - Health check
- `GET /health` - Health status
- `GET /todos` - Get all todos
- `GET /todos/{id}` - Get specific todo
- `POST /todos` - Create new todo
- `PUT /todos/{id}` - Update todo
- `DELETE /todos/{id}` - Delete todo 