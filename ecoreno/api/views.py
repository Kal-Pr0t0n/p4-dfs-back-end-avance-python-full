"""Vue API REST (DRF) pour EcoRéno."""

import uuid

from django.contrib.auth import authenticate
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from ecoreno.api.serializers import (
    ClientSerializer,
    DemandeCreateSerializer,
    DemandeSerializer,
    DemandeUpdateSerializer,
    LoginRequestSerializer,
    LoginResponseSerializer,
)
from ecoreno.exceptions import ResourceNotFoundError
from ecoreno.models import Client, User
from ecoreno.services import create_demande, get_demande_by_id, list_demandes, update_demande


class LoginAPIView(APIView):
    """Authentifie un employé et retourne un Jeton JWT."""

    permission_classes = [AllowAny]

    @extend_schema(
        request=LoginRequestSerializer,
        responses={200: LoginResponseSerializer},
        summary="Connexion employé (JWT)",
    )
    def post(self, request: Request) -> Response:
        serializers = LoginRequestSerializer(data=request.data)
        serializers.is_valid(raise_exception=True)

        email: str = serializers.validated_data["email"]
        mot_de_passe: str = serializers.validated_data["motDePasse"]

        user = authenticate(request, username=email, password=mot_de_passe)
        if user is None:
            raise AuthenticationFailed("Identifiants invalides.")
        refresh = RefreshToken.for_user(user)
        return Response(
            {"token": str(refresh.access_token)},
            status=status.HTTP_200_OK,
        )


class ClientListCreateAPIView(APIView):
    """Liste et Cré les clients EcoRéno."""

    @extend_schema(responses={200: ClientSerializer(many=True)}, summary="Lister les clients")
    def get(self, request: Request) -> Response:
        clients = Client.objects.all()
        serializer = ClientSerializer(clients, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=ClientSerializer,
        responses={201: ClientSerializer},
        summary="Créer un client",
    )
    def post(self, request: Request) -> Response:
        serializer = ClientSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class DemandeListCreateAPIView(APIView):
    """Création et Listing des demandes de rénovation."""

    @extend_schema(
        request=DemandeCreateSerializer,
        responses={201: DemandeSerializer},
        summary="Créer une demande de rénovation",
    )
    def post(self, request: Request) -> Response:
        serializer = DemandeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        client = Client.objects.filter(id=serializer.validated_data["clientId"]).first()
        if client is None:
            raise ResourceNotFoundError("Client introuvable.")

        assert isinstance(request.user, User)
        demande = create_demande(
            client=client,
            employe=request.user,
            description=serializer.validated_data["description"],
            type_renovation=serializer.validated_data["type"],
            montant_estime=serializer.validated_data.get("montantEstime"),
        )
        return Response(DemandeSerializer(demande).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        parameters=[
            OpenApiParameter(name="statut", type=str, required=False),
            OpenApiParameter(name="type", type=str, required=False),
        ],
        responses={200: DemandeSerializer(many=True)},
        summary="Lister et filtrer les demandes de rénovation",
    )
    def get(self, request: Request) -> Response:
        statut = request.query_params.get("statut") or None
        type_renovation = request.query_params.get("type") or None
        demandes = list_demandes(statut=statut, type_renovation=type_renovation)
        return Response(DemandeSerializer(demandes, many=True).data, status=status.HTTP_200_OK)


class DemandeDetailAPIView(APIView):
    """Consultation et Mise à jour d'une demande."""

    @extend_schema(
        responses={200: DemandeSerializer},
        summary="Consulter le détail d'une demande",
    )
    def get(self, request: Request, demande_id: uuid.UUID) -> Response:
        demande = get_demande_by_id(demande_id=demande_id)
        return Response(DemandeSerializer(demande).data, status=status.HTTP_200_OK)

    @extend_schema(
        request=DemandeUpdateSerializer,
        responses={200: DemandeSerializer},
        summary="Mettre à jour une demande (workflow RG2-RG4, réassignation US6)",
    )
    def put(self, request: Request, demande_id: uuid.UUID) -> Response:
        demande = get_demande_by_id(demande_id)
        serializer = DemandeUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        nouvel_employe: User | None = None
        if "employeId" in serializer.validated_data:
            nouvel_employe = User.objects.filter(id=serializer.validated_data["employeId"]).first()
            if nouvel_employe is None:
                raise ResourceNotFoundError("Employé introuvable.")

        assert isinstance(request.user, User)
        updated = update_demande(
            user=request.user,
            demande=demande,
            description=serializer.validated_data.get("description"),
            type_renovation=serializer.validated_data.get("type"),
            nouveau_statut=serializer.validated_data.get("statut"),
            montant_estime=serializer.validated_data.get("montantEstime"),
            nouvel_employe=nouvel_employe,
        )
        return Response(DemandeSerializer(updated).data, status=status.HTTP_200_OK)
