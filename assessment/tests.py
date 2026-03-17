import io
import time
from django.test import TestCase, Client
from django.urls import reverse
from rest_framework import status
from django.core.cache import cache
from assessment.models import CSVUser
from assessment.middleware import RateLimitMiddleware

class CSVUploadAPITests(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('csv-upload')

    def test_upload_valid_csv(self):
        csv_content = "name,email,age\nJohn Doe,john@example.com,30\nJane Doe,jane@example.com,25"
        csv_file = io.StringIO(csv_content)
        csv_file.name = "test.csv"

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()['success_count'], 2)
        self.assertEqual(response.json()['rejected_count'], 0)
        self.assertEqual(CSVUser.objects.count(), 2)

    def test_upload_invalid_csv_extension(self):
        txt_content = "name,email,age\nJohn,john@example.com,30"
        txt_file = io.StringIO(txt_content)
        txt_file.name = "test.txt"

        response = self.client.post(self.url, {'file': txt_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_upload_csv_with_errors(self):
        # Empty name, invalid email, invalid age
        csv_content = "name,email,age\n,john@example,150\nValid Name,valid@example.com,20"
        csv_file = io.StringIO(csv_content)
        csv_file.name = "test.csv"

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response_data = response.json()
        self.assertEqual(response_data['success_count'], 1)
        self.assertEqual(response_data['rejected_count'], 1)
        self.assertEqual(CSVUser.objects.count(), 1)
        self.assertTrue('errors' in response_data)

    def test_duplicate_emails_skipped(self):
        # Insert a user
        CSVUser.objects.create(name="Existing", email="exist@example.com", age=40)
        
        # CSV with existing email and duplicate email within it
        csv_content = "name,email,age\nNew,exist@example.com,30\nDup,dup@example.com,20\nDup2,dup@example.com,21"
        csv_file = io.StringIO(csv_content)
        csv_file.name = "test.csv"

        response = self.client.post(self.url, {'file': csv_file}, format='multipart')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response_data = response.json()
        self.assertEqual(response_data['success_count'], 1)
        self.assertEqual(CSVUser.objects.count(), 2)

class RateLimitMiddlewareTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.url = reverse('csv-upload')
        cache.clear()

    def test_rate_limit_not_exceeded(self):
        for i in range(10):
            response = self.client.get(self.url, REMOTE_ADDR='127.0.0.1')
            self.assertNotEqual(response.status_code, 429)
            self.assertTrue('X-RateLimit-Remaining' in response)
            self.assertEqual(response['X-RateLimit-Remaining'], str(RateLimitMiddleware.RATE_LIMIT - (i + 1)))

    def test_rate_limit_exceeded(self):
        for _ in range(RateLimitMiddleware.RATE_LIMIT):
            response = self.client.get(self.url, REMOTE_ADDR='192.168.1.1')
            self.assertNotEqual(response.status_code, 429)

        # The 101st request should be blocked
        response = self.client.get(self.url, REMOTE_ADDR='192.168.1.1')
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.json()['error'], "Too Many Requests")
        self.assertEqual(response['X-RateLimit-Remaining'], str(0))
        self.assertTrue('Retry-After' in response)

    def test_separate_ips(self):
        for _ in range(RateLimitMiddleware.RATE_LIMIT):
            self.client.get(self.url, REMOTE_ADDR='10.0.0.1')

        response = self.client.get(self.url, REMOTE_ADDR='10.0.0.1')
        self.assertEqual(response.status_code, 429)

        # Another IP should not be blocked
        response2 = self.client.get(self.url, REMOTE_ADDR='10.0.0.2')
        self.assertNotEqual(response2.status_code, 429)
