"""Modèle Utilisateur (Employés / Administrateur) pour EcoRéno."""

from __future__ import annotations

import uuid
from typing import Any

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


class RoleUtilisateur(models.TextChoices):
    EMPLOYE = "EMPLOYE", "Employé"
    ADMIN = "ADMIN", "Administrateur"


class UserManager(BaseUserManager["User"]):
    """Gestionnaire personnalisé utilisant l'email comme identifiant unique."""

    def create_user(
        self,
        email: str,
        nom: str,
        password: str | None = None,
        role: str = RoleUtilisateur.EMPLOYE,
        **extra_fields: Any,
    ) -> User:
        if not email:
            raise ValueError("L'adresse email est obligatoire")
        email_normalized = self.normalize_email(email)
        user = self.model(email=email_normalized, nom=nom, role=role, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(
        self,
        email: str,
        nom: str,
        password: str | None = None,
        role: str = RoleUtilisateur.EMPLOYE,
        **extra_fields: Any,
    ) -> User:
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(
            email=email,
            nom=nom,
            password=password,
            role=RoleUtilisateur.ADMIN,
            **extra_fields,
        )


class User(AbstractBaseUser, PermissionsMixin):
    """Employé ou administrateur d'EcoRéno."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nom = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=RoleUtilisateur.choices,
        default=RoleUtilisateur.EMPLOYE,
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nom"]

    @property
    def is_admin(self) -> bool:
        """Retourne True si l'utilisateur a le rôle ADMIN."""
        return self.role == RoleUtilisateur.ADMIN or self.is_superuser

    def __str__(self) -> str:
        return f"{self.nom} ({self.get_role_display()})"
