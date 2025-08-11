#!/usr/bin/env python
import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'JUSTICIA.settings')
django.setup()

from SIJI.models import Personne

def check_procureurs():
    print("Vérification des utilisateurs procureur...")
    
    # Trouver tous les procureurs
    procureurs = Personne.objects.filter(role='procureur')
    
    if not procureurs:
        print("❌ Aucun utilisateur avec le rôle 'procureur' trouvé.")
        print("\nPour créer un procureur, vous pouvez:")
        print("1. Utiliser l'admin Django: http://127.0.0.1:8000/admin/")
        print("2. Ou créer un superutilisateur: python manage.py createsuperuser")
        return
    
    print(f"✅ Trouvé {len(procureurs)} utilisateur(s) procureur:")
    
    for procureur in procureurs:
        print(f"  - Username: {procureur.username}")
        print(f"    Nom: {procureur.get_full_name()}")
        print(f"    Email: {procureur.email}")
        print(f"    Actif: {procureur.is_active}")
        print(f"    Parquet: {procureur.parquet}")
        print()

if __name__ == "__main__":
    check_procureurs() 