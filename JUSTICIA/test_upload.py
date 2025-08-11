#!/usr/bin/env python
import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'JUSTICIA.settings')
django.setup()

from SIJI.models import DossierJudiciaire, CivileInfo
from django.core.files import File
from pathlib import Path

def test_file_upload():
    """Test pour vérifier si les fichiers sont bien sauvegardés"""
    
    # Vérifier les dossiers existants
    dossiers = DossierJudiciaire.objects.all()
    print(f"Nombre total de dossiers: {dossiers.count()}")
    
    for dossier in dossiers:
        print(f"\nDossier: {dossier.numerodossier}")
        print(f"  - Prévenu: {dossier.prevenu}")
        print(f"  - Photo du prévenu: {dossier.prevenu.photo}")
        print(f"  - Preuve du dossier: {dossier.preuve_upload}")
        
        # Vérifier si les fichiers existent physiquement
        if dossier.prevenu.photo:
            photo_path = dossier.prevenu.photo.path
            print(f"  - Photo existe: {os.path.exists(photo_path)}")
            if os.path.exists(photo_path):
                print(f"  - Taille photo: {os.path.getsize(photo_path)} bytes")
        
        if dossier.preuve_upload:
            preuve_path = dossier.preuve_upload.path
            print(f"  - Preuve existe: {os.path.exists(preuve_path)}")
            if os.path.exists(preuve_path):
                print(f"  - Taille preuve: {os.path.getsize(preuve_path)} bytes")
    
    # Vérifier le dossier media
    media_dir = Path("media")
    print(f"\nContenu du dossier media:")
    if media_dir.exists():
        for item in media_dir.rglob("*"):
            if item.is_file():
                print(f"  - {item} ({item.stat().st_size} bytes)")
    else:
        print("  - Le dossier media n'existe pas")

if __name__ == "__main__":
    test_file_upload() 