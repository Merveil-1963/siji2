from django.db import models
from django import forms
from django.contrib.auth.models import Group, Permission, User
from django.utils.translation import gettext_lazy as _
from django.contrib.auth.hashers import make_password, check_password
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
import datetime
import hashlib
import uuid


GENRE_CHOICES = [
    ("M", "Masculin"),
    ("F", "Féminin")
]

GROUPE_SANGUIN_CHOICES = [
    ("A", "A"),
    ("B", "B"),
    ("AB", "AB"),
    ("O", "O")
]

ETAT_CIVIL_CHOICES = [
    ("C", "Célibataire"),
    ("M", "Marié(e)"),
    ("D", "Divorcé(e)"),
    ("V", "Veuf(ve)")
]

TYPE_FARDE = [
    ("RMP", "RMP"),
    ("RI", "RI"),
    ("RA", "RA"),
    ("RAP", "RAP"),
]

TYPE_DOSSIER_CHOICES = [
    ('penal', 'Pénal'),
    ('civil', 'Civil'),
    ('commercial', 'Commercial'),
    ('administratif', 'Administratif'),
    ('autre', 'Autre'),
]

STATUT_CHOICES = [
    ("nouveau", "Nouveau"),
    ("en_cours_opj", "En cours OPJ"),
    ("valide_opj", "Validé OPJ"),
    ("transmis_parquet", "Transmis au Parquet"),
    ("recu_parquet", "Reçu au Parquet"),
    ("retourne_opj", "Retourné à l'OPJ"),
    ("retourne_secretaire", "Retourné au Secrétaire"),
    ("en_cours_chef_division", "En cours Chef Division"),
    ("transmis_procureur", "Transmis au Procureur"),
    ("instruction_magistrat", "En instruction par le Magistrat"),
    ("retourne_magistrat", "Retourné par le Magistrat"),
    ("non_lieu_magistrat", "Non-lieu par le Magistrat"),
    ("renvoi_tribunal", "Renvoi au Tribunal"),
    ("jugement", "En jugement"),
    ("archive", "Archivé"),
    ("classement_sans_suite", "Classé sans suite")
]

PRIORITE_CHOICES = [
    ('basse', 'Basse'),
    ('normale', 'Normale'),
    ('haute', 'Haute'),
    ('urgente', 'Urgente'),
]


class Province(models.Model):
    codepostaleprovince = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Province"
        verbose_name_plural = "Provinces"

    def __str__(self):
        return self.nom


class Ville(models.Model):
    codepostaleville = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=100)
    province = models.ForeignKey(Province, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        verbose_name = "Ville"
        verbose_name_plural = "Villes"

    def __str__(self):
        return self.nom


class Commune(models.Model):
    numeroCommune = models.AutoField(primary_key=True)
    nom = models.CharField(max_length=100)
    ville = models.ForeignKey(Ville, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        verbose_name = "Commune"
        verbose_name_plural = "Communes"

    def __str__(self):
        return self.nom


class Parquet(models.Model):
    nom = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nom


class PersonneManager(models.Manager):
    def create_user(self, username, password=None, **extra_fields):
        if not username:
            raise ValueError('Le nom d\'utilisateur est requis')
        
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Le superutilisateur doit avoir is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Le superutilisateur doit avoir is_superuser=True.')
        
        return self.create_user(username, password, **extra_fields)

    def _create_user(self, username, password, **extra_fields):
        if not username:
            raise ValueError('Le nom d\'utilisateur est requis')
        
        user = self.model(username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def get_by_natural_key(self, username):
        return self.get(**{self.model.USERNAME_FIELD: username})


class Personne(models.Model):
    objects = PersonneManager()
    ROLE_CHOICES = [
        ('opj', 'opj'),
        ('secretaire', 'Secrétaire'),
        ('chef_division', 'Chef de Division'),
        ('procureur', 'Procureur'),
        ('magistrat', 'Magistrat'),
        ('greffier', 'greffier'),
        ('inspecteur', 'inspecteur'),
        ('DGM', 'DGM'),
        ('Chef prison', 'Chef prison'),
        ('Police', 'police'),
        ('bcs', 'BCS'),
        ('csc', 'CSC'),
    ]

    username = models.CharField(max_length=150, unique=True)
    password = models.CharField(max_length=128)
    nom = models.CharField(max_length=100)
    postnom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    genre = models.CharField(max_length=10, choices=GENRE_CHOICES, default="M")
    date_naissance = models.DateField(null=True, blank=True)
    lieu_naissance = models.CharField(max_length=100, null=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="OPJ")
    telephone = models.CharField(max_length=20, null=True, blank=True)
    email = models.EmailField(unique=True, null=True, blank=True)
    adresse = models.CharField(max_length=200, null=True, blank=True)
    date_inscription = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    groups = models.ManyToManyField(
        Group,
        through='PersonneGroup',
        related_name='user_set',
        related_query_name='user',
        blank=True
    )
    user_permissions = models.ManyToManyField(
        Permission,
        through='PersonnePermission',
        related_name='user_set',
        related_query_name='user',
        blank=True
    )
    parquet = models.ForeignKey('Parquet', on_delete=models.SET_NULL, null=True, blank=True, related_name='secretaires')
    tribunal = models.ForeignKey('Tribunal', on_delete=models.SET_NULL, null=True, blank=True, related_name='personnes')

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email", "nom", "postnom", "prenom"]

    class Meta:
        verbose_name = "Personne"
        verbose_name_plural = "Personnes"
        ordering = ["-date_inscription"]

    def __str__(self):
        return f"{self.nom} {self.postnom} {self.prenom}"

    def set_password(self, raw_password):
        self.password = make_password(raw_password)
        self._password = raw_password

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def has_perm(self, perm, obj=None):
        return self.is_superuser or perm in self.get_all_permissions()

    def has_module_perms(self, app_label):
        return self.is_superuser or bool(self.get_all_permissions().filter(codename__startswith=app_label + '.'))

    def email_user(self, subject, message, from_email=None, **kwargs):
        send_mail(subject, message, from_email, [self.email], **kwargs)

    # Propriétés nécessaires pour l'authentification
    @property
    def is_anonymous(self):
        return not self.is_authenticated

    @property
    def is_authenticated(self):
        return True

    def get_username(self):
        return self.username

    def get_full_name(self):
        return f"{self.nom} {self.postnom} {self.prenom}"

    def get_short_name(self):
        return self.prenom

    def get_group_permissions(self, obj=None):
        return set()

    def get_all_permissions(self, obj=None):
        return set()

    def has_perm(self, perm, obj=None):
        return self.is_superuser or perm in self.get_all_permissions()

    def has_perms(self, perm_list, obj=None):
        return all(self.has_perm(perm, obj) for perm in perm_list)

    def has_module_perms(self, app_label):
        return self.is_superuser or app_label in self.get_all_permissions()

    # Méthodes pour le mot de passe
    def set_password(self, raw_password):
        self.password = make_password(raw_password)
        self._password = raw_password
        self.save()

    def check_password(self, raw_password):
        return check_password(raw_password, self.password)

    def get_session_auth_hash(self):
        return hashlib.sha1(force_bytes(self.password)).hexdigest()


class PersonneGroup(models.Model):
    personne = models.ForeignKey(Personne, on_delete=models.CASCADE)
    group = models.ForeignKey(Group, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('personne', 'group')
        verbose_name = "Association Personne-Group"
        verbose_name_plural = "Associations Personne-Group"


class PersonnePermission(models.Model):
    personne = models.ForeignKey(Personne, on_delete=models.CASCADE)
    permission = models.ForeignKey(Permission, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('personne', 'permission')
        verbose_name = "Association Personne-Permission"
        verbose_name_plural = "Associations Personne-Permission"


class CentrePolice(models.Model):
    numeropolice = models.CharField(max_length=50, primary_key=True)
    nom = models.CharField(max_length=100, default="Centre de Police")

    class Meta:
        verbose_name = "Centre de Police"
        verbose_name_plural = "Centres de Police"

    def __str__(self):
        return self.nom


class Tribunal(models.Model):
    numerotribunal = models.CharField(max_length=50, primary_key=True)
    nom = models.CharField(max_length=100)

    class Meta:
        verbose_name = "Tribunal"
        verbose_name_plural = "Tribunaux"

    def __str__(self):
        return self.nom


class Juridiction(models.Model):
    numerojuridiction = models.IntegerField(primary_key=True)
    nom = models.CharField(max_length=100)
    tribunal = models.ForeignKey(Tribunal, on_delete=models.CASCADE, related_name="juridictions")

    class Meta:
        verbose_name = "Juridiction"
        verbose_name_plural = "Juridictions"

    def __str__(self):
        return self.nom


class Peine(models.Model):
    STATUT_CHOICES = [
        ('CONDAMNATION_ENREGISTREE', 'Condamnation enregistrée'),
        ('AFFAIRE_CLOSE', 'Affaire close'),
    ]
    TYPE_PEINE_CHOICES = [
        ('prison', 'Prison'),
        ('amende', 'Amende'),
        ('sursis', 'Sursis'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    farde = models.ForeignKey('FardeJudiciaire', on_delete=models.CASCADE, related_name='peines', null=True, blank=True)
    juge = models.CharField(max_length=255, null=True, blank=True)
    date_decision = models.DateField(null=True, blank=True)
    type_peine = models.CharField(max_length=20, choices=TYPE_PEINE_CHOICES)
    duree = models.IntegerField(null=True, blank=True, help_text="Durée de la peine en jours (ou null)")
    statut = models.CharField(max_length=30, choices=STATUT_CHOICES, default='CONDAMNATION_ENREGISTREE')
    notes = models.TextField(blank=True)
    fin_notifiee = models.BooleanField(default=False, help_text="Notification de fin de peine envoyée ?")
    class Meta:
        verbose_name = "Peine"
        verbose_name_plural = "Peines"

    def __str__(self):
        return f"{self.type_peine} ({self.get_statut_display()}) pour farde {self.farde.numero_farde}"


class CivileInfo(models.Model):
    idnn = models.CharField(max_length=20, unique=True, verbose_name="Numéro IDNN")
    nom = models.CharField(max_length=100)
    postnom = models.CharField(max_length=100)
    prenom = models.CharField(max_length=100)
    genre = models.CharField(max_length=1, choices=GENRE_CHOICES)
    profession = models.CharField(max_length=100, null=True, blank=True)
    etatcivile = models.CharField(max_length=1, choices=ETAT_CIVIL_CHOICES, null=True, blank=True)
    lieu_naissance = models.CharField(max_length=100, null=True, blank=True)
    date_naissance = models.DateField(null=True, blank=True)
    territoire = models.CharField(max_length=100, null=True, blank=True)
    village = models.CharField(max_length=100, null=True, blank=True)
    province = models.ForeignKey(Province, on_delete=models.CASCADE, null=True, blank=True)
    ville = models.ForeignKey(Ville, on_delete=models.CASCADE, null=True, blank=True)
    commune = models.ForeignKey(Commune, on_delete=models.CASCADE, null=True, blank=True)
    adresse = models.CharField(max_length=200, null=True, blank=True)
    numeromaison = models.CharField(max_length=50, null=True, blank=True)
    avenue_historique = models.CharField(max_length=100, null=True, blank=True)
    telephone = models.CharField(max_length=20, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    nompere = models.CharField(max_length=100, null=True, blank=True)
    nommere = models.CharField(max_length=100, null=True, blank=True)
    groupesanguin = models.CharField(max_length=3, choices=GROUPE_SANGUIN_CHOICES, null=True, blank=True)
    taille = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    poids = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    couleurcheveux = models.CharField(max_length=50, null=True, blank=True)
    couleuryeux = models.CharField(max_length=50, null=True, blank=True)
    photo = models.ImageField(upload_to='photos_prevenus/', null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.idnn} - {self.nom} {self.postnom} {self.prenom}"

    class Meta:
        verbose_name = "Information Civile"
        verbose_name_plural = "Informations Civiles"


class FardeJudiciaire(models.Model):
    numero_farde = models.CharField(max_length=50, unique=True, null=True, blank=True)
    type_infraction = models.CharField(max_length=255, null=True, blank=True)
    date_ouverture = models.DateField(default=timezone.now)
    date_fermeture = models.DateField(null=True, blank=True)
    STATUT_FARDE = [
        ("nouveau_farde", "Nouveau"),
        ("transmis_farde_procureur", "Transmis au Procureur"),
        ("instruction_farde_magistrat", "En instruction par le Magistrat"),
        ("transmis_farde_magistrat", "Retourné par le Magistrat"),
        ("retourne_procureur_magistrat", "Retourné par le Procureur au Magistrat"),
        ("renvoi_farde_tribunal", "Renvoi au Tribunal"),
        ("jugement", "En jugement"),
        ("archive", "Archivé"),
        ("en_attente_farde_documents", "En attente de documents"),
        ("clos_farde", "Clos"),
        ("transmis_prison", "Transmis à la prison"),
    ]
    statut_farde = models.CharField(max_length=30, choices=STATUT_FARDE, default="nouveau")
    type_farde = models.CharField(max_length=10, choices=TYPE_FARDE, default="RMP")
    preuve_suffisante = models.BooleanField(null=True, blank=True, verbose_name="Preuves suffisantes ?")
    tribunal = models.ForeignKey('Tribunal', on_delete=models.SET_NULL, null=True, blank=True, related_name='fardes')
    
    # Champs pour le retour du procureur au magistrat
    note_procureur = models.TextField(blank=True, null=True, verbose_name="Note du procureur au magistrat")
    date_retour_procureur = models.DateTimeField(null=True, blank=True, verbose_name="Date de retour par le procureur")
    procureur_qui_retourne = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="fardes_retournees", limit_choices_to={"role": "procureur"})

    # Champs pour la prison
    prison = models.ForeignKey('Prison', on_delete=models.SET_NULL, null=True, blank=True, related_name='fardes')

    def __str__(self):
        return f"Farde {self.numero_farde}"

    class Meta:
        verbose_name = "Farde Judiciaire"
        verbose_name_plural = "Fardes Judiciaires"


class PreuveFarde(models.Model):
    farde = models.ForeignKey(FardeJudiciaire, on_delete=models.CASCADE, related_name='preuves')
    fichier = models.FileField(upload_to='preuves_fardes/')
    description = models.CharField(max_length=255, blank=True)
    date_ajout = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Preuve pour Farde {self.farde.numero_farde} - {self.fichier.name}"


class DossierJudiciaire(models.Model):
    numerodossier = models.CharField(max_length=50, primary_key=True)
    previsions = models.CharField(max_length=200)
    description = models.TextField()
    datecreation = models.DateField(auto_now_add=True)
    statut = models.CharField(max_length=50, choices=STATUT_CHOICES, default="nouveau")
    prevenu = models.ForeignKey(CivileInfo, on_delete=models.CASCADE, related_name="dossiers_concernes")
    plaignant = models.CharField(max_length=200)
    temoins = models.CharField(max_length=200, verbose_name="Témoin")
    centre_police = models.ForeignKey(CentrePolice, on_delete=models.CASCADE, related_name="dossiers", null=True, blank=True)
    date_arrestation = models.DateField(null=True, blank=True)
    date_mandat_arret = models.DateField(null=True, blank=True)
    date_confirmation = models.DateField(null=True, blank=True)
    opj_createur = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="dossiers_crees", limit_choices_to={"role": "opj"})
    secretaire_assigne = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="dossiers_assignes_secretaire", limit_choices_to={"role": "secretaire"})
    chef_division_assigne = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="dossiers_assignes_chef_division", limit_choices_to={"role": "chef_division"})
    procureur_assigne = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="dossiers_assignes_procureur", limit_choices_to={"role": "procureur"})
    magistrat_assigne = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="dossiers_assignes_magistrat", limit_choices_to={"role": "magistrat"})
    fardes = models.ManyToManyField(FardeJudiciaire, related_name='dossiers')
    preuve_upload = models.FileField(upload_to='preuves_dossiers/', null=True, blank=True)
    parquet = models.ForeignKey('Parquet', on_delete=models.SET_NULL, null=True, blank=True, related_name='dossiers')
    motif_retour = models.TextField(blank=True, null=True, verbose_name="Motif de retour du secrétaire")
    message_retour = models.TextField(blank=True, null=True, verbose_name="Message de retour du chef de division")
    date_retour = models.DateTimeField(null=True, blank=True, verbose_name="Date de retour")
    date_transmission_chef = models.DateTimeField(null=True, blank=True, verbose_name="Date de transmission au chef de division")
    date_decision_procureur = models.DateTimeField(null=True, blank=True, verbose_name="Date de décision du procureur")
    motif_decision_procureur = models.TextField(blank=True, null=True, verbose_name="Motif de la décision du procureur")
    date_transmission_magistrat = models.DateTimeField(null=True, blank=True, verbose_name="Date de transmission au magistrat")

    class Meta:
        verbose_name = "Dossier Judiciaire"
        verbose_name_plural = "Dossiers Judiciaires"
        ordering = ["-datecreation"]

    def __str__(self):
        return f"Dossier {self.numerodossier} - {self.prevenu}"


class CasierJudiciaire(models.Model):
    idCasier = models.CharField(max_length=50, primary_key=True)
    historique = models.TextField(blank=True)
    personne = models.ForeignKey(CivileInfo, on_delete=models.CASCADE, related_name="casiers_judiciaires")
    farde = models.ForeignKey(FardeJudiciaire, on_delete=models.CASCADE, related_name="casiers_judiciaires", null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    derniere_mise_a_jour = models.DateTimeField(auto_now=True)
    inspecteur_responsable = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="casiers_geres", limit_choices_to={"role": "inspecteur"})
    numero_casier = models.IntegerField(default=1, help_text="Numéro du casier pour cette personne (1, 2, 3, etc.)")
    
    class Meta:
        verbose_name = "Casier Judiciaire"
        verbose_name_plural = "Casiers Judiciaires"
        unique_together = [
            ('farde',),
            ('personne', 'numero_casier'),
        ]  # Une farde ne peut avoir qu'un seul casier, et une personne ne peut avoir qu'un seul casier avec un numéro donné

    def __str__(self):
        return f"Casier {self.idCasier} - {self.personne} (#{self.numero_casier})"
    
    def save(self, *args, **kwargs):
        # Générer automatiquement l'ID du casier si pas fourni
        if not self.idCasier:
            self.idCasier = f"CAS-{self.personne.idnn}-{self.numero_casier}"
        super().save(*args, **kwargs)


class Preuve(models.Model):
    idpreuve = models.AutoField(primary_key=True)
    dossier = models.ForeignKey(DossierJudiciaire, on_delete=models.CASCADE, related_name="preuves")
    description = models.CharField(max_length=255)
    fichier = models.FileField(upload_to="preuves/")
    date_ajout = models.DateTimeField(auto_now_add=True)
    ajoute_par = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True)

    class Meta:
        verbose_name = "Preuve"
        verbose_name_plural = "Preuves"
        ordering = ["-date_ajout"]

    def __str__(self):
        return f"Preuve {self.idpreuve} - {self.description[:50]}"


class ProcesVerbal(models.Model):
    dossier = models.ForeignKey(DossierJudiciaire, on_delete=models.CASCADE, related_name="proces_verbaux")
    type_pv = models.CharField(max_length=100)
    contenu = models.TextField()
    date_redaction = models.DateTimeField(auto_now_add=True)
    redige_par = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, limit_choices_to={"role": "opj"})

    class Meta:
        verbose_name = "Procès Verbal"
        verbose_name_plural = "Procès Verbaux"
        ordering = ["-date_redaction"]

    def __str__(self):
        return f"Procès Verbal {self.type_pv} - {self.dossier}"


class Mandat(models.Model):
    idmandat = models.AutoField(primary_key=True)
    dossier = models.ForeignKey(DossierJudiciaire, on_delete=models.CASCADE, related_name="mandats")
    type_mandat = models.CharField(max_length=100)
    details = models.TextField()
    date_emission = models.DateTimeField(auto_now_add=True)
    delivre_par = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True)
    statut = models.CharField(max_length=50, default="emis")

    class Meta:
        verbose_name = "Mandat"
        verbose_name_plural = "Mandats"
        ordering = ["-date_emission"]

    def __str__(self):
        return f"Mandat {self.idmandat} - {self.type_mandat}"


class PermissionSortie(models.Model):
    id_permission = models.AutoField(primary_key=True)
    personne = models.ForeignKey(Personne, on_delete=models.CASCADE, related_name="permissions_sortie")
    motif = models.TextField()
    date_demande = models.DateTimeField(auto_now_add=True)
    date_sortie = models.DateTimeField()
    date_retour = models.DateTimeField()
    statut = models.CharField(max_length=20, choices=[
        ('en_attente', 'En attente'),
        ('acceptee', 'Acceptée'),
        ('refusee', 'Refusée')
    ], default='en_attente')
    decision = models.TextField(blank=True)
    chef_prison = models.ForeignKey(Personne, on_delete=models.SET_NULL, null=True, blank=True, related_name="permissions_decidees", limit_choices_to={"role": "chef_prison"})

    class Meta:
        verbose_name = "Permission de Sortie"
        verbose_name_plural = "Permissions de Sortie"
        ordering = ["-date_demande"]

    def __str__(self):
        return f"Permission {self.id_permission} - {self.personne}"


class Notification(models.Model):
    idnotification = models.AutoField(primary_key=True)
    destinataire = models.ForeignKey(Personne, on_delete=models.CASCADE, related_name="notifications_recues")
    message = models.TextField()
    date_creation = models.DateTimeField(default=datetime.datetime.now)
    lue = models.BooleanField(default=False)
    lien_associe = models.URLField(blank=True, null=True)
    dossier_concerne = models.ForeignKey(DossierJudiciaire, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications")
    farde_concerne = models.ForeignKey(FardeJudiciaire, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications")
    permission_sortie = models.ForeignKey(PermissionSortie, on_delete=models.CASCADE, null=True, blank=True, related_name="notifications")
    NOTIF_TYPE_CHOICES = [
        ("PEINE_ENREGISTREE", "Peine enregistrée"),
        ("PEINE_TERMINEE", "Peine terminée"),
        ("AUTRE", "Autre"),
    ]
    type = models.CharField(max_length=30, choices=NOTIF_TYPE_CHOICES, default="AUTRE")

    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ["-date_creation"]

    def __str__(self):
        return f"Notification {self.idnotification} - {self.destinataire}"


class RMP(models.Model):
    idrmp = models.IntegerField()
    farde = models.OneToOneField(FardeJudiciaire, on_delete=models.CASCADE, related_name="rmp", null=True, blank=True)

    class Meta:
        verbose_name = "RMP"
        verbose_name_plural = "RMPs"

    def __str__(self):
        return f"RMP {self.idrmp}"


class RT(models.Model):
    idrt = models.IntegerField()
    farde = models.OneToOneField(FardeJudiciaire, on_delete=models.CASCADE, related_name="rt", null=True, blank=True)

    class Meta:
        verbose_name = "RT"
        verbose_name_plural = "RTs"

    def __str__(self):
        return f"RT {self.idrt}"


class RAP(models.Model):
    idrap = models.IntegerField()
    farde = models.OneToOneField(FardeJudiciaire, on_delete=models.CASCADE, related_name="rap", null=True, blank=True)

    class Meta:
        verbose_name = "RAP"
        verbose_name_plural = "RAPs"

    def __str__(self):
        return f"RAP {self.idrap}"


class Prison(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    chef_prison = models.OneToOneField(
        Personne,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        limit_choices_to={'role': 'Chef prison'},
        related_name='prison_dirigee'
    )

    class Meta:
        verbose_name = 'Prison'
        verbose_name_plural = 'Prisons'

    def __str__(self):
        return self.nom