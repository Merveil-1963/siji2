from django.contrib.auth.backends import BaseBackend
from django.contrib.auth import get_user_model
from SIJI.models import Personne

class PersonneBackend(BaseBackend):
    """
    Backend d'authentification personnalisé pour le modèle Personne
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        
        try:
            # Essayer de récupérer l'utilisateur par username
            user = Personne.objects.get(username=username)
            
            # Vérifier le mot de passe
            if user.check_password(password) and user.is_active:
                return user
        except Personne.DoesNotExist:
            return None
        
        return None
    
    def get_user(self, user_id):
        try:
            return Personne.objects.get(pk=user_id)
        except Personne.DoesNotExist:
            return None 