"""Vue API REST (DRF) pour EcoRéno."""

from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from ecoreno.api.serializers import LoginRequestSerializer, LoginResponseSerializer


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
