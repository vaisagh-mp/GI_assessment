import time
from django.http import JsonResponse
from django.core.cache import cache
from django.utils.deprecation import MiddlewareMixin


class RateLimitMiddleware(MiddlewareMixin):
    RATE_LIMIT = 100
    TIME_WINDOW = 300  # seconds

    def process_request(self, request):
        if request.path.startswith('/admin/'):
            return None

        ip_address = self.get_client_ip(request)
        if not ip_address:
            return None

        cache_key = f"rl_{ip_address}"
        current_time = time.time()

        request_history = cache.get(cache_key, [])

        valid_requests = [ts for ts in request_history if current_time - ts < self.TIME_WINDOW]

        if len(valid_requests) >= self.RATE_LIMIT:
            retry_minutes = self.TIME_WINDOW // 60

            response = JsonResponse(
                {
                    "error": "Too Many Requests",
                    "retry_after": f"{retry_minutes} minutes"
                },
                status=429
            )

            response['X-RateLimit-Remaining'] = 0
            response['Retry-After'] = self.TIME_WINDOW
            return response

        valid_requests.append(current_time)
        cache.set(cache_key, valid_requests, timeout=self.TIME_WINDOW)

        request.rate_limit_remaining = self.RATE_LIMIT - len(valid_requests)

    def process_response(self, request, response):
        if hasattr(request, 'rate_limit_remaining'):
            response['X-RateLimit-Limit'] = self.RATE_LIMIT
            response['X-RateLimit-Remaining'] = request.rate_limit_remaining
        return response

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip