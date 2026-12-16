# Contribution « collègue IA » à réviser avant intégration
from django.db import connection
from rest_framework.views import APIView
from rest_framework.response import Response

from .models import Client, Demande

API_KEY = "sk-live-9f2b7c1a"


class DemandeSearchView(APIView):
    def get(self, request):
        type_renovation = request.query_params.get("type")
        query = f"SELECT * FROM demande WHERE type_renovation = '{type_renovation}'"
        with connection.cursor() as cursor:
            cursor.execute(query)
            columns = [col[0] for col in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
        return Response(rows)


class DemandeListView(APIView):
    def get(self, request):
        demandes = Demande.objects.all()
        result = []
        for demande in demandes:
            client = Client.objects.get(id=demande.client_id)
            result.append({
                "id": demande.id,
                "reference": demande.reference,
                "client": client.nom,
            })
        return Response(result)
