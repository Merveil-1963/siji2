from django.core.management.base import BaseCommand
from SIJI.models import Personne
from django.db.models import Count

class Command(BaseCommand):
    help = 'Vérifier et nettoyer les utilisateurs en double dans la base de données'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix',
            action='store_true',
            help='Supprimer automatiquement les utilisateurs en double',
        )

    def handle(self, *args, **options):
        # Trouver les usernames en double
        duplicates = Personne.objects.values('username').annotate(
            count=Count('username')
        ).filter(count__gt=1)
        
        if not duplicates:
            self.stdout.write(
                self.style.SUCCESS('Aucun utilisateur en double trouvé.')
            )
            return
        
        self.stdout.write(
            self.style.WARNING(f'Trouvé {len(duplicates)} username(s) en double:')
        )
        
        for duplicate in duplicates:
            username = duplicate['username']
            count = duplicate['count']
            self.stdout.write(f'  - {username}: {count} occurrences')
            
            if options['fix']:
                # Garder le premier utilisateur, supprimer les autres
                users = Personne.objects.filter(username=username).order_by('id')
                first_user = users.first()
                users_to_delete = users.exclude(id=first_user.id)
                
                for user in users_to_delete:
                    self.stdout.write(f'    Suppression de l\'utilisateur ID: {user.id}')
                    user.delete()
                
                self.stdout.write(
                    self.style.SUCCESS(f'    Gardé l\'utilisateur ID: {first_user.id}')
                )
            else:
                # Afficher les détails des utilisateurs en double
                users = Personne.objects.filter(username=username)
                for user in users:
                    self.stdout.write(f'    ID: {user.id}, Nom: {user.get_full_name()}, Email: {user.email}')
        
        if not options['fix']:
            self.stdout.write(
                self.style.WARNING('\nPour supprimer automatiquement les doublons, utilisez:')
            )
            self.stdout.write('python manage.py check_duplicate_users --fix')
        else:
            self.stdout.write(
                self.style.SUCCESS('\nNettoyage terminé.')
            ) 