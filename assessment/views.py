import csv
from io import TextIOWrapper
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework import status
from django.db import IntegrityError
from .models import CSVUser
from .serializers import CSVUserSerializer

class CSVUploadView(APIView):
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request, *args, **kwargs):
        file_obj = request.FILES.get('file')

        if not file_obj:
            return Response({"error": "No file provided."}, status=status.HTTP_400_BAD_REQUEST)

        if not file_obj.name.endswith('.csv'):
            return Response({"error": "Only .csv files are allowed."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            csv_file = TextIOWrapper(file_obj.file, encoding='utf-8')
            reader = csv.DictReader(csv_file)
        except Exception as e:
            return Response({"error": f"Failed to parse CSV file: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

        success_count = 0
        rejected_count = 0
        errors = []
        
        # Keep track of processed emails in the current CSV file
        processed_emails_in_file = set()

        for row_idx, row in enumerate(reader, start=1):
            email = row.get('email', '').strip()
            
            if email in processed_emails_in_file:
                continue
                
            if CSVUser.objects.filter(email=email).exists():
                continue

            serializer = CSVUserSerializer(data=row)
            if serializer.is_valid():
                try:
                    serializer.save()
                    success_count += 1
                    processed_emails_in_file.add(email)
                except IntegrityError:
                    continue
            else:
                rejected_count += 1
                errors.append({
                    "row": row_idx,
                    "data": row,
                    "errors": serializer.errors
                })

        return Response({
            "success_count": success_count,
            "rejected_count": rejected_count,
            "errors": errors
        }, status=status.HTTP_200_OK)
