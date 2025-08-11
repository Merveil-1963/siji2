from django.core.management.base import BaseCommand
from SIJI.models import Province, Ville, Commune
from django.utils import timezone

def create_test_data():
    # Créer des provinces
    kinshasa = Province.objects.create(nom="Kinshasa")
    katanga = Province.objects.create(nom="Katanga")
    kasai = Province.objects.create(nom="Kasaï")

    # Créer des villes pour Kinshasa
    ville_kinshasa = Ville.objects.create(nom="Kinshasa", province=kinshasa)
    ville_bandalungwa = Ville.objects.create(nom="Bandalungwa", province=kinshasa)
    ville_limete = Ville.objects.create(nom="Limete", province=kinshasa)

    # Créer des villes pour Katanga
    ville_lubumbashi = Ville.objects.create(nom="Lubumbashi", province=katanga)
    ville_kolwezi = Ville.objects.create(nom="Kolwezi", province=katanga)

    # Créer des villes pour Kasaï
    ville_kananga = Ville.objects.create(nom="Kananga", province=kasai)
    ville_mbujimayi = Ville.objects.create(nom="Mbuji-Mayi", province=kasai)

    # Créer des communes pour Kinshasa
    Commune.objects.create(nom="Gombe", ville=ville_kinshasa)
    Commune.objects.create(nom="Ngaliema", ville=ville_kinshasa)
    Commune.objects.create(nom="Lingwala", ville=ville_kinshasa)

    # Créer des communes pour Bandalungwa
    Commune.objects.create(nom="Bandalungwa", ville=ville_bandalungwa)
    Commune.objects.create(nom="Kalamu", ville=ville_bandalungwa)

    # Créer des communes pour Limete
    Commune.objects.create(nom="Limete", ville=ville_limete)
    Commune.objects.create(nom="Kisenso", ville=ville_limete)

    # Créer des communes pour Lubumbashi
    Commune.objects.create(nom="Lubumbashi", ville=ville_lubumbashi)
    Commune.objects.create(nom="Kamalondo", ville=ville_lubumbashi)

    # Créer des communes pour Kolwezi
    Commune.objects.create(nom="Kolwezi", ville=ville_kolwezi)
    Commune.objects.create(nom="Manika", ville=ville_kolwezi)

    # Créer des communes pour Kananga
    Commune.objects.create(nom="Kananga", ville=ville_kananga)
    Commune.objects.create(nom="Ndesha", ville=ville_kananga)

    # Créer des communes pour Mbuji-Mayi
    Commune.objects.create(nom="Mbuji-Mayi", ville=ville_mbujimayi)
    Commune.objects.create(nom="Bipemba", ville=ville_mbujimayi) 