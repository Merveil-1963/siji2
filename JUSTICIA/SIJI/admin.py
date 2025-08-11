from django.contrib import admin
from .models import (
    Personne, CentrePolice, Tribunal, Juridiction,
    Peine, DossierJudiciaire, FardeJudiciaire,
    CasierJudiciaire, Preuve, ProcesVerbal, Mandat,
    Notification, PermissionSortie, CivileInfo, Commune, Ville, Province, RMP, RT, RAP,Parquet,Prison
)

# Enregistrement des modèles dans l'interface d'administration
admin.site.register(Personne)
admin.site.register(CivileInfo)
admin.site.register(Commune)
admin.site.register(Ville)
admin.site.register(Province)
admin.site.register(DossierJudiciaire)
admin.site.register(FardeJudiciaire)
admin.site.register(RMP)
admin.site.register(RT)
admin.site.register(RAP)
admin.site.register(CentrePolice)
admin.site.register(Tribunal)
admin.site.register(Juridiction)
admin.site.register(Peine)
admin.site.register(CasierJudiciaire)
admin.site.register(Parquet)
admin.site.register(Prison)
