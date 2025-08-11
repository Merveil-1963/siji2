#!/usr/bin/env python
import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'JUSTICIA.settings')
django.setup()

from SIJI.models import DossierJudiciaire, CivileInfo, Personne
from SIJI.forms import CivileInfoForm, DossierJudiciaireForm

def test_creation_dossier():
    """Test pour simuler la création d'un dossier avec fichiers"""
    
    # Créer un utilisateur OPJ pour le test
    opj_user, created = Personne.objects.get_or_create(
        username='test_opj',
        defaults={
            'email': 'test@example.com',
            'nom': 'Test',
            'postnom': 'OPJ',
            'prenom': 'User',
            'role': 'opj'
        }
    )
    
    print("=== TEST DE CRÉATION DE DOSSIER ===")
    print(f"Utilisateur OPJ: {opj_user}")
    
    # Créer des données de test
    civile_data = {
        'idnn': 'TEST001',
        'nom': 'Test',
        'postnom': 'User',
        'prenom': 'Dossier',
        'genre': 'M',
        'date_naissance': '1990-01-01',
        'lieu_naissance': 'Kinshasa',
        'profession': 'Testeur',
        'etatcivile': 'C',
        'telephone': '123456789',
        'email': 'test@example.com',
        'adresse': 'Test Address',
        'numeromaison': '123',
        'avenue_historique': 'Test Avenue',
    }
    
    dossier_data = {
        'numerodossier': 'TEST001',
        'previsions': 'Test de création de dossier',
        'description': 'Description de test pour vérifier l\'upload de fichiers',
        'plaignant': 'Test Plaignant',
        'temoins': 'Test Témoin 1, Test Témoin 2',
        'date_arrestation': '2024-01-01',
        'date_mandat_arret': '2024-01-02',
        'date_confirmation': '2024-01-03',
    }
    
    print("Données civiles:", civile_data)
    print("Données dossier:", dossier_data)
    
    # Créer les formulaires
    civile_form = CivileInfoForm(civile_data)
    dossier_form = DossierJudiciaireForm(dossier_data)
    
    print("CivileInfoForm is_valid:", civile_form.is_valid())
    print("DossierJudiciaireForm is_valid:", dossier_form.is_valid())
    
    if not civile_form.is_valid():
        print("Erreurs CivileInfoForm:", civile_form.errors)
    if not dossier_form.is_valid():
        print("Erreurs DossierJudiciaireForm:", dossier_form.errors)
    
    if civile_form.is_valid() and dossier_form.is_valid():
        try:
            # Sauvegarder d'abord les informations civiles
            civile = civile_form.save()
            print(f"Civile créé: {civile}")
            print(f"Photo du civile: {civile.photo}")
            
            # Ensuite sauvegarder le dossier
            dossier = dossier_form.save(commit=False)
            dossier.prevenu = civile
            dossier.opj_createur = opj_user
            dossier.save()
            print(f"Dossier créé: {dossier}")
            print(f"Preuve du dossier: {dossier.preuve_upload}")
            
            # Sauvegarder les relations many-to-many
            dossier_form.save_m2m()
            
            print("=== RÉSULTAT FINAL ===")
            print(f"Dossier: {dossier.numerodossier}")
            print(f"Prévenu: {dossier.prevenu}")
            print(f"Photo du prévenu: {dossier.prevenu.photo}")
            print(f"Preuve du dossier: {dossier.preuve_upload}")
            
            print("Test terminé avec succès!")
            
        except Exception as e:
            print(f"Erreur lors de la création: {str(e)}")
    else:
        print("Les formulaires ne sont pas valides")

if __name__ == "__main__":
    test_creation_dossier() 