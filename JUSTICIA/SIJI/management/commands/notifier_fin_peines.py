from django.core.management.base import BaseCommand
from django.utils import timezone
from SIJI.models import Peine, Personne, Notification
from SIJI.utils import notifier_peine_enregistree
from django.core.mail import send_mail

class Command(BaseCommand):
    help = 'Notifier la fin des peines arrivées à échéance.'

    def handle(self, *args, **options):
        today = timezone.now().date()
        peines = Peine.objects.filter(
            duree__isnull=False,
            date_decision__isnull=False,
            fin_notifiee=False
        )
        count = 0
        for peine in peines:
            date_fin = peine.date_decision + timezone.timedelta(days=peine.duree)
            if date_fin <= today:
                # Notifier les rôles concernés
                roles_cibles = ['procureur', 'Chef prison', 'inspecteur']
                destinataires = Personne.objects.filter(role__in=roles_cibles, is_active=True)
                message = f"La peine prononcée par le juge {peine.juge} pour la farde N° {peine.farde.numero_farde} est arrivée à son terme le {date_fin.strftime('%d/%m/%Y')}."
                html_message = f"""
                <h2>Fin de peine atteinte</h2>
                <p>La peine prononcée par le juge <strong>{peine.juge}</strong> pour la farde <strong>{peine.farde.numero_farde}</strong> est arrivée à son terme le <strong>{date_fin.strftime('%d/%m/%Y')}</strong>.</p>
                <p>Le détenu concerné doit être libéré.</p>
                <ul>
                    <li><strong>Numéro de farde :</strong> {peine.farde.numero_farde}</li>
                    <li><strong>Date de condamnation :</strong> {peine.date_decision.strftime('%d/%m/%Y') if peine.date_decision else '-'}</li>
                    <li><strong>Durée de la peine :</strong> {peine.duree} jours</li>
                </ul>
                <p>Merci de prendre les dispositions nécessaires.</p>
                """
                for user in destinataires:
                    Notification.objects.create(
                        destinataire=user,
                        message=message,
                        farde_concerne=peine.farde,
                        type='PEINE_TERMINEE'
                    )
                    if user.email:
                        send_mail(
                            subject="Fin de peine atteinte - Libération à effectuer",
                            message=message,
                            from_email=None,
                            recipient_list=[user.email],
                            html_message=html_message,
                            fail_silently=True
                        )
                peine.fin_notifiee = True
                peine.save()
                count += 1
        self.stdout.write(self.style.SUCCESS(f"{count} notification(s) de fin de peine envoyée(s).")) 