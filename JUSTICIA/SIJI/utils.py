from .models import Notification, Personne, FardeJudiciaire
from django.urls import reverse

def notifier_peine_enregistree(farde, message):
    roles_cibles = ['procureur', 'Chef prison', 'inspecteur']
    destinataires = Personne.objects.filter(role__in=roles_cibles, is_active=True)
    lien = reverse('detail_farde_et_dossier', args=[farde.id]) if hasattr(farde, 'id') else ''
    for user in destinataires:
        Notification.objects.create(
            destinataire=user,
            message=message,
            farde_concerne=farde,
            lien_associe=lien,
            type='PEINE_ENREGISTREE'
        ) 