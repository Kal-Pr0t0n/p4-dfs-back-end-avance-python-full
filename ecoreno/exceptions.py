"""Exception métiers de l'application EcoReno."""


class BusinessRuleError(Exception):
    """Violation générique d'une règle de gestion EcoRéno."""


class InvalidTransitionError(BusinessRuleError):
    """Transition de status non autorisé dans le workflow (RG3)."""


class PermissionDeniedError(Exception):
    """L'utilisateur n'a pas le droit d'effectuer cette action (RG4)."""


class ResourceNotFoundError(Exception):
    """Ressource Introuvable."""
