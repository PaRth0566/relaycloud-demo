# RelayCloud demo

A small Python app for trying every RelayCloud deployment option with one repository.

|Option|What is used|
|---|---|
|Docker on a VM or EC2|`Dockerfile`|
|Kubernetes|the same image|
|AWS Lambda|`handler` in `app.py`|
|Hybrid|counts visits in the private PostgreSQL from `DATABASE_URL`|

Paths: `/` page, `/api` JSON, `/health` health check. Set `MESSAGE` to change the heading.

Run it locally:

```
pip install -r requirements.txt
python app.py
python -m unittest
```
