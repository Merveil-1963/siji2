from django.core.management.base import BaseCommand
from SIJI.fixtures import create_test_data

class Command(BaseCommand):
    help = 'Charge les données de test pour les provinces, villes et communes'
 
    def handle(self, *args, **kwargs):
        self.stdout.write('Chargement des données de test...')
        create_test_data()
        self.stdout.write(self.style.SUCCESS('Données de test chargées avec succès!')) 