"""Simple calculator — contient un bug volontaire pour les tests."""


def divide(a, b):
    return a / b  # ponytail: bug ici, pas de gestion division par zero


def power(base, exp):
    result = 1
    for _ in range(exp):
        result = result * base
    return result


# Mot de passe en dur — a supprimer (test de recherche)
DB_PASSWORD = "admin123"
