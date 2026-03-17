# Django Developer Assessment

This repository contains the completed tasks for the Python/Django Developer Assessment.

## Task Attempted
**Task 1: API Development** and **Task 2: Middleware Development** (Both tasks completed).

## Completed Functionality
- **API Development:** (Yes). Functional DRF endpoint (`/api/upload/`), validation with `CSVUserSerializer`, graceful duplication handling, and JSON feedback reporting.

- **Middleware Development:** (Yes). Functional `RateLimitMiddleware` using Django's LocMemCache, blocking at 100 requests / 5 minutes and returning HTTP 429 with correct headers.

## Testing
(Yes). Unit tests are included for both functionalities in `assessment/tests.py`.

## Documentation Resources Used
- Django Documentation (https://docs.djangoproject.com/en/5.1/)
- Django REST Framework Documentation (https://www.django-rest-framework.org/)

---

## Task 1 Setup and Testing
1. Install dependencies: `pip install -r requirements.txt` (or pip install django djangorestframework)
2. Apply migrations: `python manage.py migrate`
3. Start the server: `python manage.py runserver`
4. Send a POST request to the API with a CSV file


- **Sample Input (sample.csv):** See `sample.csv` in the root directory.
- **Sample Output:** See `sample_output.json` in the root directory.

## Task 2 Details
### How the Rolling Window Rate Limiting is Implemented
The `RateLimitMiddleware` (located in `assessment/middleware.py`) uses a rolling 5-minute window implemented using Django's caching framework (`django.core.cache`).
1. When a request is received, the middleware intercepts it and determines the client's IP address.
2. It fetches the history of request timestamps for that IP from the cache (`locmem` cache).
3. It filters out any timestamps that are older than 5 minutes (300 seconds), thereby establishing the rolling window.
4. If there are 10 or more timestamps within the current window, it returns a `JsonResponse` with an HTTP 429 (Too Many Requests) status. It sets the `X-RateLimit-Remaining` header to 0 and provides a `Retry-After` JSON object field.
5. If the limit has not been reached, the current timestamp is appended to the list, the cache is updated (with a TTL of 300 seconds), and the request proceeds. The remaining rate limit count is attached to the response in `process_response`.

### How to Test Locally
You can test the rate limit locally using a bash script:
```bash
for i in {1..105}; do
  curl -i http://127.0.0.1:8000/api/upload/
done
```
The first 100 requests will process normally. From request 101 onwards, you will receive:
```http
HTTP/1.1 429 Too Many Requests
...
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 0
Retry-After: 300

{"error": "Too Many Requests", f"{retry_minutes} minutes"}
```
