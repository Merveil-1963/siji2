from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.urls import reverse
from .models import (
    PermissionSortie, Personne, DossierJudiciaire, Notification,
    FardeJudiciaire, CasierJudiciaire, CivileInfo, Province, Ville, Commune, CentrePolice, Parquet,
    Tribunal, Prison  # à adapter selon ton modèle de tribunal et de prison
)
from .forms import *
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from .decorators import (
    is_opj, is_secretaire, is_chef_division, is_chef_prison,
    is_police, is_dgm, is_magistrat, is_greffier, is_procureur,
    is_agent_police, is_agent_dgm, is_inspecteur_judiciaire,
    is_bcs, is_csc
)
from django.core.exceptions import PermissionDenied
from django.contrib.auth.models import User
from django.middleware.csrf import get_token
from datetime import datetime, date
from django.db.models.functions import Coalesce
from .forms import PeineForm
from .utils import notifier_peine_enregistree
from django.core.paginator import Paginator
from .forms import CasierJudiciaireCreationForm
from django.utils.functional import wraps
from django.core.mail import send_mail
from django.db.models import Count, Q


def is_opj(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'opj'

def is_secretaire_parquet(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'secretaire'

def is_chef_division(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'chef_division'

def is_procureur(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'procureur'

def is_magistrat(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'magistrat'

def is_greffier(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'greffier'

def is_inspecteur_judiciaire(user):
    return user.is_authenticated and getattr(user, 'role', '').lower() == 'inspecteur'

# Utiliser les fonctions du fichier decorators.py pour DGM et Police
def is_dgm_agent(user):
    role = getattr(user, 'role', '').lower()
    return user.is_authenticated and role in ['agent_dgm', 'dgm', 'agent dgm']

def is_police_agent(user):
    role = getattr(user, 'role', '').lower()
    return user.is_authenticated and role in ['agent_police', 'police', 'agent police']



def is_secretaire_parquet_ou_inspecteur(user):
    return is_secretaire_parquet(user) or is_inspecteur_judiciaire(user)



def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            
            try:
                user = authenticate(username=username, password=password)
                if user is not None:
                    login(request, user)
                    
                    # Vérifier les groupes pour déterminer le rôle
                    if user.groups.filter(name='Procureur').exists():
                        return redirect('dashboard_procureur')
                    elif user.groups.filter(name='Magistrat').exists():
                        return redirect('dashboard_magistrat')
                    elif user.groups.filter(name='Secretaire').exists():
                        return redirect('dashboard_secretaire')
                    elif user.groups.filter(name='ChefDivision').exists():
                        return redirect('dashboard_chef_division')
                    elif user.groups.filter(name='Greffier').exists():
                        return redirect('dashboard_greffier')
                    elif user.groups.filter(name='Inspecteur').exists():
                        return redirect('dashboard_inspecteur')
                    elif user.groups.filter(name='AgentDGM').exists():
                        return redirect('dashboard_dgm')
                    elif user.groups.filter(name='AgentPolice').exists():
                        return redirect('dashboard_police')
                    elif user.groups.filter(name='ChefPrison').exists():
                        return redirect('dashboard_chef_prison')
                    elif user.groups.filter(name='OPJ').exists():
                        return redirect('dashboard_militaire')
                    
                    # Si aucun groupe n'est reconnu, essayer avec l'attribut role
                    role = getattr(user, 'role', None)
                    if role:
                        # Convertir en minuscules pour la comparaison
                        role_lower = role.lower()
                        if role_lower == 'procureur':
                            return redirect('dashboard_procureur')
                        elif role_lower == 'magistrat':
                            return redirect('dashboard_magistrat')
                        elif role_lower == 'secretaire':
                            return redirect('dashboard_secretaire')
                        elif role_lower == 'chef_division':
                            return redirect('dashboard_chef_division')
                        elif role_lower == 'greffier':
                            return redirect('dashboard_greffier')
                        elif role_lower == 'inspecteur':
                            return redirect('dashboard_inspecteur')
                        elif role_lower in ['agent_dgm', 'dgm', 'agent dgm']:
                            return redirect('dashboard_dgm')
                        elif role_lower in ['agent_police', 'police', 'agent police']:
                            return redirect('dashboard_police')
                        elif role_lower == 'chef_prison':
                            return redirect('dashboard_chef_prison')
                        elif role_lower == 'presume':
                            return redirect('dashboard_civil_presume')
                        elif role_lower == 'agent':
                            return redirect('dashboard_civil')
                        elif role_lower == 'opj':
                            return redirect('dashboard_militaire')
                        elif role_lower == 'chef prison':
                            return redirect('dashboard_chef_prison')
                    
                    # Si le rôle n'est pas reconnu, retourner à la page d'accueil
                    return redirect('home')
                else:
                    messages.error(request, 'Identifiants invalides.')
                    return redirect('login')
            except Exception as e:
                messages.error(request, f'Erreur lors de la connexion: {str(e)}')
                return redirect('login')
        else:
            messages.error(request, 'Formulaire invalide.')
            return redirect('login')
    else:
        form = LoginForm()
        return render(request, 'SIJI/login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.success(request, "Vous avez été déconnecté.")
    return redirect('login')

@login_required
def home(request):
    # Afficher les notifications non lues pour l'utilisateur connecté
    notifications = Notification.objects.filter(destinataire=request.user, lue=False)
    context = {
        'notifications': notifications
    }
    return render(request, 'SIJI/home.html', context)

# --- Dashboards --- 
# Utilisation des décorateurs pour restreindre l'accès

@login_required
# @user_passes_test(lambda u: u.categorie == 'civile') # Trop générique, affiner si besoin
def dashboard_civil(request):
    # Logique spécifique pour civil
    return render(request, 'SIJI/dashboard_civil.html')

@login_required
@user_passes_test(is_opj)
def dashboard_militaire(request):
    form = RechercheDossierForm()
    dossiers = DossierJudiciaire.objects.filter(opj_createur=request.user)
    # Exclure les dossiers retournés par le magistrat
    dossiers = dossiers.exclude(statut='retourne_secretaire')
    if request.method == 'POST':
        numero_dossier = request.POST.get('numero_dossier', '').strip()
        date_creation = request.POST.get('date_creation', '').strip()
        nom_civil = request.POST.get('nom_civil', '').strip()
        if numero_dossier:
            dossiers = dossiers.filter(numerodossier__icontains=numero_dossier)
        if date_creation:
            try:
                date_obj = datetime.strptime(date_creation, '%Y-%m-%d').date()
                dossiers = dossiers.filter(datecreation=date_obj)
            except ValueError:
                pass
        if nom_civil:
            dossiers = dossiers.filter(
                Q(prevenu__nom__icontains=nom_civil) |
                Q(prevenu__prenom__icontains=nom_civil) |
                Q(prevenu__get_full_name__icontains=nom_civil)
            )
    dossiers_retournes = dossiers.filter(statut='retourne_opj').order_by('-date_retour')
    dossiers_autres = dossiers.exclude(statut='retourne_opj').order_by('-datecreation')
    notifications = Notification.objects.filter(destinataire=request.user, lue=False).order_by('-date_creation')
    context = {
        'user': request.user,
        'dossiers_retournes': dossiers_retournes,
        'dossiers_autres': dossiers_autres,
        'notifications': notifications,
        'form': form,
        'numero_dossier': request.POST.get('numero_dossier', ''),
        'date_creation': request.POST.get('date_creation', ''),
        'nom_civil': request.POST.get('nom_civil', ''),
    }
    return render(request, 'SIJI/dashboard_militaire.html', context)

# @login_required # EtatCitoyen semble redondant
# def dashboard_etatcitoyen(request):
#     return render(request, 'SIJI/dashboard_etatcitoyen.html')

# @login_required # Parquet générique, utiliser les rôles spécifiques
# def dashboard_parquet(request):
#     return render(request, 'SIJI/dashboard_parquet.html')

@login_required
@user_passes_test(lambda u: u.categorie == 'civile' and u.role_civile == 'presume')
def dashboard_civil_presume(request):
    # Logique spécifique pour présumé
    return render(request, 'SIJI/dashboard_civil_presume.html')

# @login_required # Agent civil? Pas défini dans les rôles
# def dashboard_civil_agent(request):
#     return render(request, 'SIJI/dashboard_civil_agent.html')

@login_required
@user_passes_test(is_magistrat)
def dashboard_magistrat(request):
    # Fardes transmises à ce magistrat
    fardes_transmises = []
    fardes = FardeJudiciaire.objects.filter(statut_farde='transmis_farde_magistrat')
    for farde in fardes:
        for dossier in farde.dossiers.all():
            if dossier.magistrat_assigne == request.user:
                fardes_transmises.append({'dossier': dossier, 'farde': farde})
    # Fardes retournées par le procureur
    fardes_retournees_procureur = []
    fardes_retournees = FardeJudiciaire.objects.filter(statut_farde='retourne_procureur_magistrat')
    for farde in fardes_retournees:
        for dossier in farde.dossiers.all():
            if dossier.magistrat_assigne == request.user:
                fardes_retournees_procureur.append({'dossier': dossier, 'farde': farde})
    # Fardes classées/fermées/condamnées (toutes les fardes terminées)
    fardes_clos = []
    fardes_fermees = FardeJudiciaire.objects.filter(
        statut_farde__in=['clos_farde', 'CONDAMNATION_ENREGISTREE', 'AFFAIRE_CLOSE']
    )
    for farde in fardes_fermees:
        for dossier in farde.dossiers.all():
            if dossier.magistrat_assigne == request.user:
                fardes_clos.append({'dossier': dossier, 'farde': farde})
    # Dossiers pour les autres sections
    dossiers = DossierJudiciaire.objects.filter(
        magistrat_assigne=request.user
    ).exclude(statut__in=['retourne_secretaire', 'retourne_magistrat']).order_by('-datecreation')
    context = {
        'dossiers': dossiers,
        'fardes_transmises': fardes_transmises,
        'fardes_retournees_procureur': fardes_retournees_procureur,
        'fardes_clos': fardes_clos,
    }
    return render(request, 'SIJI/dashboard_magistrat.html', context)

@login_required
@user_passes_test(is_procureur)
def dashboard_procureur(request):
    # Afficher les dossiers assignés à ce procureur (en attente de décision)
    dossiers_en_attente = DossierJudiciaire.objects.filter(
        procureur_assigne=request.user, 
        statut='transmis_procureur'
    ).order_by('-datecreation')
    
    # Afficher les dossiers classés par ce procureur
    dossiers_classes = DossierJudiciaire.objects.filter(
        procureur_assigne=request.user, 
        statut='classement_sans_suite'
    ).order_by(Coalesce('date_decision_procureur', 'datecreation').desc())

    # Fardes transmises par le magistrat avec leurs preuves
    fardes_transmises = FardeJudiciaire.objects.filter(
        statut_farde='transmis_farde_procureur'
    ).prefetch_related('dossiers', 'preuves')
    
    context = {
        'dossiers': dossiers_en_attente,
        'dossiers_classes': dossiers_classes,
        'fardes_transmises': fardes_transmises,
    }
    return render(request, 'SIJI/dashboard_procureur.html', context)

@login_required
@user_passes_test(is_secretaire_parquet)
def dashboard_secretaire(request):
    dossiers_recus = DossierJudiciaire.objects.filter(
        parquet=request.user.parquet,
        statut__in=['valide_opj', 'transmis_parquet', 'en_cours_chef_division']
    ).order_by('-datecreation')
    dossiers_crees = DossierJudiciaire.objects.filter(
        secretaire_assigne=request.user
    ).exclude(
        statut__in=['retourne_opj', 'retourne_secretaire', 'retourne_magistrat']
    ).order_by('-datecreation')
    dossiers_retournables_opj = DossierJudiciaire.objects.filter(
        secretaire_assigne=request.user,
        statut__in=['valide_opj', 'retourne_secretaire']
    ).order_by('-datecreation')
    dossiers_retournes = DossierJudiciaire.objects.filter(
        statut='retourne_secretaire',
        parquet=request.user.parquet,
        magistrat_assigne__isnull=True
    ).order_by('-date_retour')
    dossiers_classes = DossierJudiciaire.objects.filter(
        statut='classement_sans_suite',
        parquet=request.user.parquet
    ).order_by(Coalesce('date_decision_procureur', 'datecreation').desc())
    dossiers_retournes_magistrat = DossierJudiciaire.objects.filter(
        statut='retourne_magistrat',
        parquet=request.user.parquet,
        chef_division_assigne__isnull=False
    ).order_by('-date_retour')
    dossiers_retournes_par_chef_division_apres_magistrat = DossierJudiciaire.objects.filter(
        statut='retourne_secretaire',
        parquet=request.user.parquet,
        magistrat_assigne__isnull=False
    ).order_by('-date_retour')
    # Fardes classées/fermées (toutes)
    fardes_clos = FardeJudiciaire.objects.filter(
        statut_farde__in=['clos_farde', 'CONDAMNATION_ENREGISTREE', 'AFFAIRE_CLOSE']
    ).filter(
        dossiers__secretaire_assigne=request.user
    ).distinct().order_by('-date_ouverture')
    context = {
        'dossiers_recus': dossiers_recus,
        'dossiers_crees': dossiers_crees,
        'dossiers_retournables_opj': dossiers_retournables_opj,
        'dossiers_retournes': dossiers_retournes,
        'dossiers_classes': dossiers_classes,
        'dossiers_retournes_magistrat': dossiers_retournes_magistrat,
        'dossiers_retournes_par_chef_division_apres_magistrat': dossiers_retournes_par_chef_division_apres_magistrat,
        'fardes_clos': fardes_clos,
    }
    return render(request, 'SIJI/dashboard_secretaire.html', context)

@login_required
@user_passes_test(is_chef_division)
def dashboard_chef_division(request):
    dossiers = DossierJudiciaire.objects.filter(
        chef_division_assigne=request.user
    ).filter(
        statut__in=['en_cours_chef_division', 'retourne_secretaire']
    ).order_by('-datecreation')
    dossiers_retournes_magistrat = DossierJudiciaire.objects.filter(
        chef_division_assigne=request.user,
        statut='retourne_magistrat'
    ).order_by('-date_retour')
    dossiers_classes = DossierJudiciaire.objects.filter(
        chef_division_assigne=request.user,
        statut='classement_sans_suite'
    ).order_by(Coalesce('date_decision_procureur', 'datecreation').desc())
    context = {
        'dossiers': dossiers,
        'dossiers_retournes_magistrat': dossiers_retournes_magistrat,
        'dossiers_classes': dossiers_classes,
    }
    return render(request, 'SIJI/dashboard_chef_division.html', context)

@login_required
@user_passes_test(is_greffier)
def dashboard_greffier(request):
    # Afficher les dossiers renvoyés au tribunal pour jugement
    dossiers = DossierJudiciaire.objects.filter(statut='renvoi_tribunal').order_by('-datecreation')
    # Fardes transmises au greffier (statut renvoi_farde_tribunal et tribunal correspondant)
    fardes = FardeJudiciaire.objects.filter(
        statut_farde__in=['renvoi_farde_tribunal', 'CONDAMNATION_ENREGISTREE'],
        tribunal=request.user.tribunal
    ).order_by('-date_ouverture')
    context = {
        'dossiers': dossiers,
        'fardes': fardes,
    }
    return render(request, 'SIJI/dashboard_greffier.html', context)

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def dashboard_inspecteur(request):
    # Afficher les casiers judiciaires à traiter
    casiers = CasierJudiciaire.objects.filter(inspecteur_responsable=request.user).order_by('-date_creation')
    context = {
        'casiers': casiers
    }
    return render(request, 'SIJI/dashboard_inspecteur.html', context)

@login_required
@user_passes_test(is_dgm_agent)
def dashboard_dgm(request):
    # Afficher les casiers judiciaires consultables
    casiers = CasierJudiciaire.objects.all().order_by('-date_creation')
    context = {
        'casiers': casiers
    }
    return render(request, 'SIJI/dashboard_dgm.html', context)

@login_required
@user_passes_test(is_police_agent)
def dashboard_police(request):
    # Afficher les casiers judiciaires consultables
    casiers = CasierJudiciaire.objects.all().order_by('-date_creation')
    context = {
        'casiers': casiers
    }
    return render(request, 'SIJI/dashboard_police.html', context)

@login_required
@user_passes_test(is_chef_prison)
def dashboard_chef_prison(request):
    from .models import Prison, FardeJudiciaire
    try:
        prison = Prison.objects.get(chef_prison=request.user)
        fardes_a_traiter = FardeJudiciaire.objects.filter(
            prison=prison
        ).order_by('-date_ouverture')
    except Prison.DoesNotExist:
        fardes_a_traiter = []

    permissions = PermissionSortie.objects.filter(chef_prison=request.user, statut='en_attente').order_by('-date_demande')
    context = {
        'permissions': permissions,
        'fardes_a_traiter': fardes_a_traiter,
    }
    return render(request, 'SIJI/dashboard_chef_prison.html', context)

def register_view(request):
    if request.method == 'POST':
        form = PersonneForm(request.POST)
        if form.is_valid():
            personne = form.save(commit=False)
            # Assigner le mot de passe
            password = form.cleaned_data.get('password2') # Utilise password2 car c'est UserCreationForm
            personne.set_password(password)
            personne.save()
            messages.success(request, "Compte créé avec succès. Vous pouvez maintenant vous connecter.")
            return redirect('login')
        else:
            messages.error(request, "Erreur lors de l'inscription. Veuillez vérifier les informations.")
    else:
        form = PersonneForm()
    return render(request, 'SIJI/register.html', {'form': form})



@login_required
def get_villes(request, province_id):
    try:
        villes = Ville.objects.filter(province_id=province_id).values('codepostaleville', 'nom')
        return JsonResponse(list(villes), safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def get_communes(request, ville_id):
    try:
        communes = Commune.objects.filter(ville_id=ville_id).values('numeroCommune', 'nom')
        return JsonResponse(list(communes), safe=False)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
@user_passes_test(is_opj)
def liste_dossiers_opj(request):
    dossiers = DossierJudiciaire.objects.filter(opj_createur=request.user).exclude(statut='retourne_opj').order_by('-datecreation')
    return render(request, 'SIJI/liste_dossiers_opj.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_opj)
def dossiers_retournes_opj(request):
    dossiers = DossierJudiciaire.objects.filter(opj_createur=request.user, statut='retourne_opj').order_by('-date_retour')
    return render(request, 'SIJI/dossiers_retournes_opj.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_procureur)
def liste_dossiers_procureur(request):
    dossiers = DossierJudiciaire.objects.filter(procureur_assigne=request.user).order_by('-datecreation')
    return render(request, 'SIJI/liste_dossiers_procureur.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_secretaire)
def liste_dossiers_secretaire(request):
    dossiers = DossierJudiciaire.objects.filter(
        statut='transmis_parquet',
        parquet=request.user.parquet
    ).order_by('-datecreation')
    return render(request, 'SIJI/liste_dossiers_secretaire.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_magistrat)
def liste_fardes_magistrat(request):
    fardes = FardeJudiciaire.objects.filter(magistrat_assigne=request.user).order_by('-date_creation')
    return render(request, 'SIJI/liste_fardes_magistrat.html', {'fardes': fardes})

@user_passes_test(is_opj)
def creer_dossier_judiciaire_view(request):
    centres_police = CentrePolice.objects.all()
    provinces = Province.objects.all()
    villes = Ville.objects.all()
    communes = Commune.objects.all()

    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        try:
            civile_info = CivileInfo.objects.get(idnn=idnn)
            civile_form = CivileInfoForm(instance=civile_info)  # Pour affichage éventuel
        except CivileInfo.DoesNotExist:
            civile_form = CivileInfoForm(request.POST, request.FILES)
            if civile_form.is_valid():
                civile_info = civile_form.save()
            else:
                dossier_form = DossierJudiciaireOPJForm(request.POST, request.FILES)
                return render(request, 'SIJI/creer_dossier.html', {
                    'civile_form': civile_form,
                    'dossier_form': dossier_form,
                    'provinces': provinces,
                    'villes': villes,
                    'communes': communes,
                    'centres_police': centres_police,
                })
        dossier_form = DossierJudiciaireOPJForm(request.POST, request.FILES)
        if dossier_form.is_valid():
            try:
                with transaction.atomic():
                    photo = request.FILES.get('photo')
                    preuve = request.FILES.get('preuve_upload')
                    # Si nouvelle CivileInfo, la photo a déjà été gérée
                    if photo and hasattr(civile_info, 'photo'):
                        civile_info.photo = photo
                    civile_info.save()
                    dossier = dossier_form.save(commit=False)
                    dossier.prevenu = civile_info
                    dossier.opj_createur = request.user
                    dossier.territoire = request.POST.get('territoire')
                    if preuve:
                        dossier.preuve_upload = preuve
                    dossier.save()
                    if dossier.parquet:
                        secretaires_du_parquet = Personne.objects.filter(parquet=dossier.parquet, role='secretaire')
                        for secretaire in secretaires_du_parquet:
                            Notification.objects.create(
                                destinataire=secretaire,
                                message=f"Le dossier '{dossier.numerodossier}' a été transmis à votre parquet.",
                                dossier_concerne=dossier
                            )
                    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'message': 'Dossier créé avec succès.',
                            'redirect': reverse('liste_dossiers_opj')
                        })
                    else:
                        messages.success(request, 'Dossier créé avec succès.')
                        return redirect('liste_dossiers_opj')
            except Exception as e:
                error_message = str(e)
                civile_form.add_error(None, f'Une erreur est survenue: {error_message}')
        # Si on arrive ici, il y a des erreurs de validation
        return render(request, 'SIJI/creer_dossier.html', {
            'civile_form': civile_form,
            'dossier_form': dossier_form,
            'provinces': provinces,
            'villes': villes,
            'communes': communes,
            'centres_police': centres_police,
        })
    else:
        civile_form = CivileInfoForm()
        dossier_form = DossierJudiciaireOPJForm()
        return render(request, 'SIJI/creer_dossier.html', {
        'civile_form': civile_form,
        'dossier_form': dossier_form,
        'provinces': provinces,
        'villes': villes,
        'communes': communes,
            'centres_police': centres_police,
        })

@user_passes_test(is_secretaire)
def creer_dossier_parquet_view(request):
    parquets = Parquet.objects.all()
    provinces = Province.objects.all()
    
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        try:
            civile_info = CivileInfo.objects.get(idnn=idnn)
            civile_form = CivileInfoForm(instance=civile_info)
        except CivileInfo.DoesNotExist:
            civile_form = CivileInfoForm(request.POST, request.FILES)
            if not civile_form.is_valid():
                dossier_form = DossierJudiciaireSecretaireForm(request.POST, request.FILES)
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    errors = {
                        'civile': civile_form.errors.get_json_data(),
                        'dossier': dossier_form.errors.get_json_data() if dossier_form else {}
                    }
                    return JsonResponse({'success': False, 'errors': errors}, status=400)
                return render(request, 'SIJI/creer_dossier_secretaire.html', {
                    'civile_form': civile_form,
                    'form': dossier_form,
                    'parquets': parquets,
                    'provinces': provinces,
                    'villes': [],
                    'communes': []
                })

        dossier_form = DossierJudiciaireSecretaireForm(request.POST, request.FILES)
        if dossier_form.is_valid() and civile_form.is_valid():
            try:
                with transaction.atomic():
                    # Si c'est un nouveau civil, sauvegarder le formulaire
                    if not civile_form.instance.pk:
                        civile_info = civile_form.save()
                    
                    dossier = dossier_form.save(commit=False)
                    dossier.prevenu = civile_info
                    dossier.secretaire_assigne = request.user
                    dossier.save()
                    
                    if dossier.parquet:
                        secretaires_du_parquet = Personne.objects.filter(parquet=dossier.parquet, role='secretaire')
                        for secretaire in secretaires_du_parquet:
                            Notification.objects.create(
                                destinataire=secretaire,
                                message=f"Le dossier '{dossier.numerodossier}' a été transmis à votre parquet.",
                                dossier_concerne=dossier
                            )
                    
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'redirect': reverse('liste_dossiers_crees'),
                            'message': 'Dossier créé avec succès.'
                        })
                    
                    messages.success(request, 'Dossier créé avec succès.')
                    return redirect('liste_dossiers_crees')
                    
            except Exception as e:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({
                        'success': False,
                        'error': f'Une erreur est survenue: {str(e)}'
                    }, status=400)
                civile_form.add_error(None, f'Une erreur est survenue: {str(e)}')
        
        # Gestion des erreurs AJAX
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            errors = {
                'civile': civile_form.errors.get_json_data(),
                'dossier': dossier_form.errors.get_json_data()
            }
            return JsonResponse({'success': False, 'errors': errors}, status=400)
        
        return render(request, 'SIJI/creer_dossier_secretaire.html', {
            'civile_form': civile_form,
            'form': dossier_form,
            'parquets': parquets,
            'provinces': provinces,
            'villes': [],
            'communes': []
        })
    
    # GET request
    civile_form = CivileInfoForm()
    dossier_form = DossierJudiciaireSecretaireForm()
    return render(request, 'SIJI/creer_dossier_secretaire.html', {
        'form': dossier_form,
        'civile_form': civile_form,
        'parquets': parquets,
        'provinces': provinces,
        'villes': [],
        'communes': []
    })

@login_required
@user_passes_test(is_opj)
def transmettre_dossier_parquet_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    allowed_statuses = ['nouveau', 'en_cours_opj', 'valide_opj', 'retourne_opj']
    
    if request.method == 'POST':
        form = TransmettreDossierParquetForm(request.POST)

        if not dossier.opj_createur == request.user:
            messages.error(request, "Action non autorisée : Seul l'OPJ créateur peut transmettre ce dossier.")
        elif dossier.statut not in allowed_statuses:
            messages.error(request, f"Action non autorisée : Ce dossier ne peut plus être transmis. Son statut actuel est '{dossier.get_statut_display()}'.")
        elif not form.is_valid():
            messages.error(request, "Formulaire invalide : Veuillez sélectionner un parquet de destination.")
        else:
            # Sauvegarde de l'ancien statut avant modification
            ancien_statut = dossier.statut
            
            parquet = form.cleaned_data['parquet']
            dossier.statut = 'transmis_parquet'
            dossier.date_transmission_parquet = timezone.now()
            dossier.parquet = parquet
            
            # Effacer le motif de retour si le dossier était retourné
            if ancien_statut == 'retourne_opj':
                dossier.motif_retour = ''
            
            dossier.save()
            
            # Notifier tous les secrétaires du parquet
            secretaires_du_parquet = Personne.objects.filter(parquet=parquet, role='secretaire')
            for secretaire in secretaires_du_parquet:
                Notification.objects.create(
                    destinataire=secretaire,
                    message=f"Le dossier '{dossier.numerodossier}' a été transmis à votre parquet.",
                    dossier_concerne=dossier
                )

            messages.success(request, f"Le dossier {dossier.numerodossier} a été transmis avec succès au {parquet.nom}.")
            
            # Redirection en fonction de l'ancien statut
            if ancien_statut == 'retourne_opj':
                return redirect('dossiers_retournes_opj')
            else:
                return redirect('liste_dossiers_opj')
    else:
        form = TransmettreDossierParquetForm()
    
    return render(request, 'SIJI/transmettre_dossier_parquet.html', {'dossier': dossier, 'form': form})

@login_required
@user_passes_test(is_secretaire)
def recevoir_dossier_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    
    if request.method == 'POST':
        if dossier.statut == 'transmis_parquet':
            dossier.statut = 'recu_parquet'
            dossier.date_reception_parquet = timezone.now()
            dossier.save()
            
            messages.success(request, "Dossier reçu avec succès.")
            return redirect('liste_dossiers_secretaire')
        else:
            messages.error(request, "Ce dossier n'est pas en attente de réception.")
    
    return render(request, 'SIJI/recevoir_dossier.html', {'dossier': dossier})

@user_passes_test(is_secretaire)
def creer_farde_judiciaire_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    if request.method == 'POST':
        form = FardeJudiciaireForm(request.POST)
        if form.is_valid():
            farde = form.save(commit=False)
            # Définir le statut automatiquement selon l'état du dossier
            if dossier.statut == 'retourne_secretaire':
                farde.statut_farde = 'nouveau'
            elif dossier.statut == 'transmis_procureur':
                farde.statut_farde = 'transmis_procureur'
            elif dossier.statut == 'instruction_magistrat':
                farde.statut_farde = 'instruction_magistrat'
            elif dossier.statut == 'retourne_magistrat':
                farde.statut_farde = 'transmis_magistrat'
            elif dossier.statut == 'renvoi_tribunal':
                farde.statut_farde = 'renvoi_tribunal'
            elif dossier.statut == 'jugement':
                farde.statut_farde = 'jugement'
            elif dossier.statut == 'archive':
                farde.statut_farde = 'archive'
            elif dossier.statut == 'en_attente_documents':
                farde.statut_farde = 'en_attente_documents'
            elif dossier.statut == 'clos':
                farde.statut_farde = 'clos'
            else:
                farde.statut_farde = 'nouveau'
            farde.save()
            # S'assurer que le dossier a bien le secrétaire assigné
            if dossier.secretaire_assigne is None:
                dossier.secretaire_assigne = request.user
                dossier.save()
            dossier.fardes.add(farde)
            dossier.save()
            messages.success(request, "Farde judiciaire créée et liée au dossier avec succès.")
            return redirect('liste_fardes_secretaire')
    else:
        form = FardeJudiciaireForm()
    return render(request, 'SIJI/creer_farde_judiciaire.html', {'form': form, 'dossier': dossier})

@login_required
@user_passes_test(is_chef_division)
def transmettre_dossier_procureur_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    
    if request.method == 'POST':
        if dossier.chef_division_assigne == request.user and dossier.statut == 'en_cours_chef_division':
            # Vérifier s'il y a un procureur dans le même parquet
            procureurs = Personne.objects.filter(
                role='procureur',
                parquet=dossier.parquet
            )
            
            if procureurs.exists():
                if procureurs.count() == 1:
                    # Un seul procureur, transmission directe
                    procureur = procureurs.first()
                    dossier.statut = 'transmis_procureur'
                    dossier.procureur_assigne = procureur
                    dossier.save()
                    
                    # Créer une notification pour le procureur
                    Notification.objects.create(
                        destinataire=procureur,
                        message=f"Nouveau dossier {dossier.numerodossier} transmis par le chef de division {request.user.get_full_name()}",
                        dossier_concerne=dossier
                    )
                    
                    messages.success(request, "Dossier transmis au procureur avec succès.")
                    return redirect('liste_dossiers_recus_chef_division')
                else:
                    # Plusieurs procureurs, rediriger vers la page de sélection
                    return render(request, 'SIJI/selectionner_procureur.html', {
                        'dossier': dossier,
                        'procureurs': procureurs
                    })
            else:
                messages.error(request, "Aucun procureur trouvé dans votre parquet.")
                return redirect('dashboard_chef_division')
        else:
            messages.error(request, "Vous n'êtes pas autorisé à transmettre ce dossier.")
            return redirect('dashboard_chef_division')
    
    # Si c'est une requête GET, afficher la page de confirmation
    return render(request, 'SIJI/transmettre_dossier_procureur.html', {'dossier': dossier})

@login_required
@user_passes_test(is_procureur)
def decider_suite_dossier_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    
    if request.method == 'POST':
        if dossier.procureur_assigne == request.user and dossier.statut == 'transmis_procureur':
            decision = request.POST.get('decision')
            
            if decision == 'classer':
                # Classement sans suite - retour automatique au secrétaire
                dossier.statut = 'classement_sans_suite'
                dossier.date_decision_procureur = timezone.now()
                dossier.save()
                
                # Créer une notification pour le secrétaire
                if dossier.secretaire_assigne:
                    Notification.objects.create(
                        destinataire=dossier.secretaire_assigne,
                        message=f"Le dossier {dossier.numerodossier} a été classé sans suite par le procureur {request.user.get_full_name()}",
                        dossier_concerne=dossier
                    )
                
                messages.success(request, "Dossier classé sans suite et retourné au secrétaire.")
                
            elif decision == 'poursuivre':
                # Poursuite - transmission au magistrat
                magistrat_id = request.POST.get('magistrat_assigne')
                if magistrat_id:
                    try:
                        magistrat = Personne.objects.get(id=magistrat_id, role='magistrat', parquet=dossier.parquet)
                        dossier.statut = 'instruction_magistrat'
                        dossier.magistrat_assigne = magistrat
                        dossier.date_decision_procureur = timezone.now()
                        dossier.save()
                        
                        # Créer une notification pour le magistrat
                        Notification.objects.create(
                            destinataire=magistrat,
                            message=f"Nouveau dossier {dossier.numerodossier} à instruire, transmis par le procureur {request.user.get_full_name()}",
                            dossier_concerne=dossier
                        )
                        
                        messages.success(request, f"Dossier transmis au magistrat {magistrat.get_full_name()} pour instruction.")
                    except Personne.DoesNotExist:
                        messages.error(request, "Magistrat sélectionné non trouvé.")
                        return redirect('decider_suite_dossier', numerodossier)
                else:
                    messages.error(request, "Veuillez sélectionner un magistrat.")
                    return redirect('decider_suite_dossier', numerodossier)
            else:
                messages.error(request, "Décision invalide.")
                return redirect('decider_suite_dossier', numerodossier)
            
            return redirect('dashboard_procureur')
        else:
            messages.error(request, "Vous n'êtes pas autorisé à prendre une décision sur ce dossier.")
            return redirect('dashboard_procureur')
    
    # Récupérer les magistrats du même parquet pour la poursuite
    magistrats = Personne.objects.filter(
        role='magistrat',
        parquet=dossier.parquet
    ).order_by('nom', 'postnom', 'prenom')
    
    return render(request, 'SIJI/decider_suite_dossier_procureur.html', {
        'dossier': dossier,
        'magistrats': magistrats
    })

@login_required
@user_passes_test(is_magistrat)
def instruire_farde_view(request, farde_id):
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    preuves = farde.preuves.all()
    preuve_form = PreuveFardeForm()
    tribunaux = Tribunal.objects.all()
    dossier = farde.dossiers.first() if farde.dossiers.exists() else None
    
    if request.method == 'POST':
        action = request.POST.get('action')
        # Upload de preuve
        if action == 'ajouter_preuve':
            preuve_form = PreuveFardeForm(request.POST, request.FILES)
            if preuve_form.is_valid():
                preuve = preuve_form.save(commit=False)
                preuve.farde = farde
                preuve.save()
                messages.success(request, "Preuve ajoutée avec succès.")
                return redirect('instruire_farde', farde_id=farde_id)
        # Transmettre au procureur
        elif action == 'transmettre_procureur':
            farde.statut_farde = 'transmis_farde_procureur'
            farde.save()
            messages.success(request, "Farde transmise au procureur avec succès.")
            return redirect('dashboard_magistrat')
        # Transmettre au tribunal
        elif action == 'transmettre_tribunal':
            tribunal_id = request.POST.get('tribunal')
            if tribunal_id:
                tribunal = Tribunal.objects.get(numerotribunal=tribunal_id)
                farde.statut_farde = 'renvoi_farde_tribunal'
                farde.tribunal = tribunal
                farde.save()
                messages.success(request, "Farde transmise au tribunal avec succès.")
                return redirect('dashboard_magistrat')
            else:
                messages.error(request, "Veuillez sélectionner un tribunal avant de transmettre la farde.")
                return redirect('instruire_farde', farde_id=farde_id)
        # Classer/fermer la farde
        elif action == 'clore_farde':
            farde.statut_farde = 'clos_farde'
            farde.save()
            messages.success(request, "Farde classée/fermée avec succès.")
            return redirect('dashboard_magistrat')
        else:
            messages.error(request, "Action non reconnue ou incomplète.")

    context = {
        'farde': farde,
        'preuves': preuves,
        'preuve_form': preuve_form,
        'tribunaux': tribunaux,
        'dossier': dossier,
    }
    return render(request, 'SIJI/instruire_farde_magistrat.html', context)

@login_required
@user_passes_test(is_magistrat)
def decider_non_lieu_ou_renvoi_view(request, numerofarde):
    farde = get_object_or_404(FardeJudiciaire, numero_farde=numerofarde)
    
    if request.method == 'POST':
        if farde.magistrat_assigne == request.user and farde.statut == 'instruction_terminee':
            decision = request.POST.get('decision')
            
            if decision == 'non_lieu':
                farde.statut = 'non_lieu'
                farde.date_decision = timezone.now()
                farde.save()
                
                # Mettre à jour le dossier associé
                dossier = farde.dossier
                dossier.statut = 'non_lieu'
                dossier.save()
                
                messages.success(request, "Non-lieu prononcé avec succès.")
            elif decision == 'renvoi':
                farde.statut = 'renvoi_tribunal'
                farde.date_decision = timezone.now()
                farde.save()
                
                # Mettre à jour le dossier associé
                dossier = farde.dossier
                dossier.statut = 'renvoi_tribunal'
                dossier.save()
                
                # Créer une notification pour le greffier
                Notification.objects.create(
                    destinataire=dossier.greffier_assigne,
                    message=f"Nouveau dossier {dossier.numerodossier} renvoyé au tribunal"
                )
                
                messages.success(request, "Dossier renvoyé au tribunal avec succès.")
            else:
                messages.error(request, "Décision invalide.")
            
            return redirect('dashboard_magistrat')
        else:
            messages.error(request, "Vous n'êtes pas autorisé à prendre une décision sur cette farde.")
    
    return render(request, 'SIJI/decider_non_lieu_ou_renvoi.html', {'farde': farde})

@login_required
@user_passes_test(is_magistrat)
def retourner_dossier_secretaire_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    if not request.user.is_authenticated or request.user.role != 'magistrat':
        messages.error(request, "Vous devez être connecté en tant que magistrat pour effectuer cette action.")
        return redirect('login')
    if dossier.magistrat_assigne != request.user:
        messages.error(request, "Vous n'êtes pas autorisé à retourner ce dossier.")
        return redirect('dashboard_magistrat')
    if request.method == 'POST':
        dossier.statut = 'retourne_magistrat'
        dossier.save()
        # Notifier le chef de division
        if dossier.chef_division_assigne:
            Notification.objects.create(
                destinataire=dossier.chef_division_assigne,
                message=f"Le dossier {dossier.numerodossier} a été retourné par le magistrat.",
                dossier_concerne=dossier
            )
        messages.success(request, "Dossier retourné au chef de division avec succès.")
        return redirect('dashboard_magistrat')
    return render(request, 'SIJI/retourner_dossier_secretaire.html', {'dossier': dossier})

@login_required
@user_passes_test(is_secretaire_parquet)
def retransmettre_dossier_chef_division_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    
    if request.method == 'POST':
        # Vérifier s'il y a des chefs de division dans le même parquet
        chefs_division = Personne.objects.filter(
            role='chef_division',
            parquet=dossier.parquet
        )
        
        if chefs_division.exists():
            if chefs_division.count() == 1:
                # Un seul chef de division, transmission directe
                chef = chefs_division.first()
                dossier.statut = 'en_cours_chef_division'
                dossier.chef_division_assigne = chef
                dossier.date_transmission_chef = timezone.now()
                dossier.message_retour = ''  # Effacer le message de retour
                dossier.save()
                
                messages.success(request, f'Le dossier {numerodossier} a été retransmis au chef de division avec succès.')
                return redirect('liste_dossiers_retournes_chef_division')
            else:
                # Plusieurs chefs, rediriger vers la page de sélection
                return render(request, 'SIJI/selectionner_chef_division.html', {
                    'dossier': dossier,
                    'chefs_division': chefs_division
                })
        else:
            messages.error(request, 'Aucun chef de division trouvé dans votre parquet.')
    
    return render(request, 'SIJI/retransmettre_dossier_chef_division.html', {'dossier': dossier})

@login_required
@user_passes_test(is_secretaire_parquet)
def retourner_dossier_opj_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    
    # Empêcher de retourner à l'OPJ un dossier créé par le secrétaire
    if dossier.opj_createur is None:
        messages.error(request, "Ce dossier n'a pas été créé par un OPJ, il ne peut pas être retourné à l'OPJ.")
        return redirect('detail_dossier_secretaire', numerodossier=dossier.numerodossier)
    
    if request.method == 'POST':
        message_retour = request.POST.get('message_retour', '')
        if message_retour:
            # Mettre à jour le statut du dossier
            dossier.statut = 'retourne_opj'
            dossier.motif_retour = message_retour  # Utiliser le champ motif_retour pour le message du secrétaire
            dossier.date_retour = timezone.now()
            dossier.save()
            # Créer une notification pour l'OPJ
            if dossier.opj_createur:
                Notification.objects.create(
                    destinataire=dossier.opj_createur,
                    message=f"Le dossier {numerodossier} a été retourné par le secrétaire avec le message : {message_retour}",
                    dossier_concerne=dossier,
                    lien_associe=f"/dashboard/militaire/dossier/{numerodossier}/"
                )
            messages.success(request, f'Le dossier {numerodossier} a été retourné à l\'OPJ avec succès.')
            return redirect('liste_dossiers_recus_opj')
        else:
            messages.error(request, 'Le message de retour est obligatoire.')
    return render(request, 'SIJI/retourner_dossier_opj.html', {'dossier': dossier})

@login_required
@user_passes_test(is_greffier)
def consigner_decision_judiciaire_view(request, numerofarde):
    farde = get_object_or_404(FardeJudiciaire, numero_farde=numerofarde)
    
    if request.method == 'POST':
        if farde.statut == 'renvoi_tribunal':
            decision = request.POST.get('decision')
            date_audience = request.POST.get('date_audience')
            
            if decision and date_audience:
                farde.statut = 'jugement'
                farde.date_audience = date_audience
                farde.decision_judiciaire = decision
                farde.greffier_responsable = request.user
                farde.save()
                
                # Mettre à jour le dossier associé
                dossier = farde.dossier
                dossier.statut = 'jugement'
                dossier.save()
                
                messages.success(request, "Décision judiciaire consignée avec succès.")
                return redirect('dashboard_greffier')
            else:
                messages.error(request, "Veuillez remplir tous les champs requis.")
        else:
            messages.error(request, "Cette farde n'est pas en attente de jugement.")
    
    return render(request, 'SIJI/consigner_decision_judiciaire.html', {'farde': farde})

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def ajouter_casier_judiciaire_view(request):
    if request.method == 'POST':
        form = CasierJudiciaireForm(request.POST)
        if form.is_valid():
            casier = form.save(commit=False)
            casier.inspecteur_responsable = request.user
            casier.save()
            messages.success(request, "Casier judiciaire ajouté avec succès.")
            return redirect('dashboard_inspecteur')
    else:
        form = CasierJudiciaireForm()
    
    return render(request, 'SIJI/ajouter_casier_judiciaire.html', {'form': form})

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def mettre_a_jour_casier_judiciaire_view(request, idCasier):
    casier = get_object_or_404(CasierJudiciaire, idCasier=idCasier)
    
    if request.method == 'POST':
        form = CasierJudiciaireForm(request.POST, instance=casier)
        if form.is_valid():
            form.save()
            messages.success(request, "Casier judiciaire mis à jour avec succès.")
            return redirect('dashboard_inspecteur')
    else:
        form = CasierJudiciaireForm(instance=casier)
    
    return render(request, 'SIJI/mettre_a_jour_casier_judiciaire.html', {'form': form, 'casier': casier})

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def delivrer_extrait_casier_view(request, idCasier):
    casier = get_object_or_404(CasierJudiciaire, idCasier=idCasier)
    
    if request.method == 'POST':
        # Logique de délivrance d'extrait
        messages.success(request, "Extrait de casier judiciaire délivré avec succès.")
        return redirect('dashboard_inspecteur')
    
    return render(request, 'SIJI/delivrer_extrait_casier.html', {'casier': casier})

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def consulter_casier_judiciaire_view(request, idCasier=None):
    if idCasier:
        # Vue pour consulter un casier spécifique
        casier = get_object_or_404(CasierJudiciaire, idCasier=idCasier)
        return render(request, 'SIJI/consulter_casier_judiciaire_detail.html', {'casier': casier})
    else:
        # Vue pour lister tous les casiers de l'inspecteur
        casiers = CasierJudiciaire.objects.filter(inspecteur_responsable=request.user).order_by('-date_creation')
        return render(request, 'SIJI/consulter_casier_judiciaire.html', {'casiers': casiers})

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def rechercher_personne_view(request):
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        try:
            personne = CivileInfo.objects.get(idnn=idnn)
            # Chercher le premier casier de cette personne
            casier = CasierJudiciaire.objects.filter(personne=personne).first()
            if casier:
                return redirect('consulter_casier_detail', idCasier=casier.idCasier)
            else:
                messages.error(request, "Aucun casier judiciaire trouvé pour cette personne.")
        except CivileInfo.DoesNotExist:
            messages.error(request, "Personne non trouvée.")
    
    return render(request, 'SIJI/rechercher_personne.html')

@login_required
@user_passes_test(is_chef_prison)
def valider_permission_sortie_view(request, personne_id):
    permission = get_object_or_404(PermissionSortie, id=personne_id)
    
    if request.method == 'POST':
        if permission.chef_prison == request.user and permission.statut == 'en_attente':
            permission.statut = 'validee'
            permission.date_validation = timezone.now()
            permission.save()
            
            messages.success(request, "Permission de sortie validée avec succès.")
            return redirect('dashboard_chef_prison')
        else:
            messages.error(request, "Vous n'êtes pas autorisé à valider cette permission.")
    
    return render(request, 'SIJI/valider_permission_sortie.html', {'permission': permission})

@login_required
@user_passes_test(is_police)
def statistiques_view(request):
    # Calculer les statistiques
    total_casiers = CasierJudiciaire.objects.count()
    total_dossiers = DossierJudiciaire.objects.count()
    total_fardes = FardeJudiciaire.objects.count()
    
    context = {
        'total_casiers': total_casiers,
        'total_dossiers': total_dossiers,
        'total_fardes': total_fardes,
    }
    
    return render(request, 'SIJI/statistiques.html', context)

@login_required
@user_passes_test(is_police)
def rechercher_dossier_view(request):
    if request.method == 'POST':
        numero = request.POST.get('numero')
        try:
            dossier = DossierJudiciaire.objects.get(numerodossier=numero)
            return redirect('detail_dossier', numerodossier=dossier.numerodossier)
        except DossierJudiciaire.DoesNotExist:
            messages.error(request, "Dossier non trouvé.")
    
    return render(request, 'SIJI/rechercher_dossier.html')

@login_required
@user_passes_test(is_chef_prison)
def refuser_permission_sortie_view(request, personne_id):
    permission = get_object_or_404(PermissionSortie, id=personne_id)
    
    if request.method == 'POST':
        if permission.chef_prison == request.user and permission.statut == 'en_attente':
            permission.statut = 'refusee'
            permission.date_decision = timezone.now()
            permission.save()
            
            messages.success(request, "Permission de sortie refusée avec succès.")
            return redirect('dashboard_chef_prison')
        else:
            messages.error(request, "Vous n'êtes pas autorisé à refuser cette permission.")
    
    return render(request, 'SIJI/refuser_permission_sortie.html', {'permission': permission})

@login_required
@user_passes_test(is_chef_prison)
def valider_sorties_view(request):
    # Récupérer toutes les permissions en attente
    permissions = PermissionSortie.objects.filter(statut='en_attente').order_by('-date_demande')
    
    if request.method == 'POST':
        permission_id = request.POST.get('permission_id')
        action = request.POST.get('action')
        
        if permission_id and action:
            permission = get_object_or_404(PermissionSortie, id=permission_id)
            
            if action == 'valider':
                permission.statut = 'validee'
                permission.date_validation = timezone.now()
            elif action == 'refuser':
                permission.statut = 'refusee'
                permission.date_decision = timezone.now()
            
            permission.save()
            messages.success(request, f"Permission {action}ée avec succès.")
            return redirect('valider_sorties')
    
    return render(request, 'SIJI/valider_sorties.html', {'permissions': permissions})

@login_required
@user_passes_test(is_chef_prison)
def consulter_detenus_view(request):
    # Récupérer tous les détenus (personnes avec un casier judiciaire)
    detenus = CasierJudiciaire.objects.filter(statut='detenu').order_by('-date_creation')
    return render(request, 'SIJI/consulter_detenus.html', {'detenus': detenus})

@login_required
@user_passes_test(is_chef_prison)
def statistiques_prison_view(request):
    # Calculer les statistiques
    total_detenus = CasierJudiciaire.objects.filter(statut='detenu').count()
    total_permissions = PermissionSortie.objects.count()
    permissions_validees = PermissionSortie.objects.filter(statut='validee').count()
    permissions_refusees = PermissionSortie.objects.filter(statut='refusee').count()
    
    context = {
        'total_detenus': total_detenus,
        'total_permissions': total_permissions,
        'permissions_validees': permissions_validees,
        'permissions_refusees': permissions_refusees,
    }
    
    return render(request, 'SIJI/statistiques_prison.html', context)

@login_required
def marquer_notification_lue(request, idnotification):
    notification = get_object_or_404(Notification, id=idnotification, destinataire=request.user)
    notification.lue = True
    notification.save()
    return JsonResponse({'status': 'success'})

@login_required
def rechercher_dossiers_civil(request):
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        try:
            personne = CivileInfo.objects.get(idnn=idnn)
            dossiers = DossierJudiciaire.objects.filter(prevenu=personne)
            return render(request, 'SIJI/resultats_recherche.html', {'dossiers': dossiers})
        except CivileInfo.DoesNotExist:
            messages.error(request, "Personne non trouvée.")
    
    return render(request, 'SIJI/rechercher_dossiers_civil.html')

@login_required
def rechercher_dossiers_idnn(request):
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        try:
            personne = CivileInfo.objects.get(idnn=idnn)
            dossiers = DossierJudiciaire.objects.filter(prevenu=personne)
            return render(request, 'SIJI/resultats_recherche.html', {'dossiers': dossiers})
        except CivileInfo.DoesNotExist:
            messages.error(request, "Personne non trouvée.")
    
    return render(request, 'SIJI/rechercher_dossiers_idnn.html')

@login_required
def modifier_dossier(request, pk):
    dossier = get_object_or_404(DossierJudiciaire, pk=pk)
    civile_info = dossier.prevenu

    # --- CONTRÔLE POUR L'OPJ ---
    if request.user.role == 'opj':
        if dossier.opj_createur != request.user or dossier.statut not in ['nouveau', 'en_cours_opj', 'retourne_opj']:
            messages.error(request, "Vous n'avez pas le droit de modifier ce dossier à ce stade.")
            return redirect('detail_dossier', numerodossier=dossier.numerodossier)

    # --- CONTRÔLE POUR LE SECRÉTAIRE ---
    if request.user.role == 'secretaire':
        if dossier.secretaire_assigne == request.user:
            # Le secrétaire ne peut modifier que si le dossier n'a pas encore été transmis ou a été retourné par le chef de division
            if dossier.statut not in ['nouveau', 'en_cours_secretaire', 'retourne_secretaire']:
                messages.error(request, "Vous ne pouvez plus modifier ce dossier à ce stade.")
                return redirect('detail_dossier_secretaire', numerodossier=dossier.numerodossier)

    # Choix du formulaire selon le rôle
    if request.user.role == 'secretaire':
        DossierFormClass = DossierJudiciaireSecretaireForm
        template_name = 'SIJI/modifier_dossier_secretaire.html'
    else:
        DossierFormClass = DossierJudiciaireOPJForm
        template_name = 'SIJI/modifier_dossier.html'
    if request.method == 'POST':
        dossier_form = DossierFormClass(request.POST, request.FILES, instance=dossier)
        civile_form = CivileInfoForm(request.POST, request.FILES, instance=civile_info)
        print("DEBUG CIVILE_INFO:", civile_info.province, civile_info.ville)
        # Forcer le queryset avec province_id et ville_id
        if civile_info.province_id:
            villes = Ville.objects.filter(province_id=civile_info.province_id)
            print("DEBUG VILLES:", list(villes))
            civile_form.fields['ville'].queryset = villes
        else:
            civile_form.fields['ville'].queryset = Ville.objects.none()
        if civile_info.ville_id:
            communes = Commune.objects.filter(ville_id=civile_info.ville_id)
            print("DEBUG COMMUNES:", list(communes))
            civile_form.fields['commune'].queryset = communes
        else:
            civile_form.fields['commune'].queryset = Commune.objects.none()
        if dossier_form.is_valid() and civile_form.is_valid():
            try:
                with transaction.atomic():
                    civile_info = civile_form.save()
                    dossier = dossier_form.save(commit=False)
                    dossier.prevenu = civile_info
                    dossier.save()
                messages.success(request, "Dossier modifié avec succès.")
                return redirect('detail_dossier', numerodossier=dossier.numerodossier)
            except Exception as e:
                messages.error(request, f"Une erreur est survenue : {str(e)}")
        else:
            for field, errors in dossier_form.errors.items():
                for error in errors:
                    messages.error(request, f"Erreur dans le dossier - {field}: {error}")
            for field, errors in civile_form.errors.items():
                for error in errors:
                    messages.error(request, f"Erreur dans les informations civiles - {field}: {error}")
    else:
        dossier_form = DossierFormClass(instance=dossier)
        civile_form = CivileInfoForm(instance=civile_info)
        print("DEBUG CIVILE_INFO:", civile_info.province, civile_info.ville)
        # Forcer le queryset avec province_id et ville_id
        if civile_info.province_id:
            villes = Ville.objects.filter(province_id=civile_info.province_id)
            print("DEBUG VILLES:", list(villes))
            civile_form.fields['ville'].queryset = villes
        else:
            civile_form.fields['ville'].queryset = Ville.objects.none()
        if civile_info.ville_id:
            communes = Commune.objects.filter(ville_id=civile_info.ville_id)
            print("DEBUG COMMUNES:", list(communes))
            civile_form.fields['commune'].queryset = communes
        else:
            civile_form.fields['commune'].queryset = Commune.objects.none()
    context = {
        'form': dossier_form,
        'civile_form': civile_form,
        'dossier': dossier,
        'civile_info': civile_info
    }
    return render(request, template_name, context)

@login_required
def supprimer_dossier(request, pk):
    dossier = get_object_or_404(DossierJudiciaire, pk=pk)
    
    if request.method == 'POST':
        try:
            dossier.delete()
            messages.success(request, "Dossier supprimé avec succès.")
            return redirect('liste_dossiers_opj')
        except Exception as e:
            messages.error(request, f"Erreur lors de la suppression du dossier : {str(e)}")
    
    return render(request, 'SIJI/supprimer_dossier.html', {'dossier': dossier})

@login_required
def detail_dossier(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    readonly = False
    if hasattr(request.user, 'role') and request.user.role and request.user.role.lower() in ['dgm', 'agent_dgm', 'police', 'agent_police']:
        readonly = True
    return render(request, 'SIJI/detail_dossier.html', {'dossier': dossier, 'readonly': readonly})

@login_required
def rechercher_dossier(request):
    if request.method == 'POST':
        numero = request.POST.get('numero')
        try:
            dossier = DossierJudiciaire.objects.get(numerodossier=numero)
            return redirect('detail_dossier', numerodossier=dossier.numerodossier)
        except DossierJudiciaire.DoesNotExist:
            messages.error(request, "Dossier non trouvé.")
    
    return render(request, 'SIJI/rechercher_dossier.html')

@login_required
def resultats_recherche(request):
    return render(request, 'SIJI/resultats_recherche.html')

@login_required
def civile_info_form(request):
    if request.method == 'POST':
        form = CivileInfoForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Informations civiles enregistrées avec succès.")
            return redirect('home')
    else:
        form = CivileInfoForm()
    
    return render(request, 'SIJI/civile_info_form.html', {'form': form})

@login_required
@user_passes_test(is_secretaire)
def transmettre_dossier_chef_division_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    # Trouver le chef de division unique du parquet
    chefs_division = Personne.objects.filter(parquet=request.user.parquet, role='chef_division')
    
    if chefs_division.count() == 1:
        chef = chefs_division.first()
        if request.method == 'POST':
            dossier.statut = 'en_cours_chef_division'
            dossier.chef_division_assigne = chef
            dossier.save()
            Notification.objects.create(
                destinataire=chef,
                message=f"Un dossier judiciaire ({dossier.numerodossier}) vous a été transmis par le secrétariat.",
                dossier_concerne=dossier
            )
            messages.success(request, "Dossier transmis au chef de division avec succès.")
            return redirect('liste_dossiers_recus_opj')
        return render(request, 'SIJI/transmettre_dossier_chef_division.html', {
            'dossier': dossier,
            'chef_division_unique': chef
        })
    elif chefs_division.count() == 0:
        messages.error(request, "Aucun chef de division n'est défini pour ce parquet. Veuillez contacter l'administrateur.")
        return redirect('dashboard_secretaire')
    else:
        # Cas rare : plusieurs chefs, fallback sur liste déroulante
        if request.method == 'POST':
            chef_id = request.POST.get('chef_division')
            chef = None
            if chef_id:
                try:
                    chef = Personne.objects.get(id=chef_id, role='chef_division', parquet=request.user.parquet)
                except Personne.DoesNotExist:
                    chef = None
            if chef:
                dossier.statut = 'en_cours_chef_division'
                dossier.chef_division_assigne = chef
                dossier.save()
                Notification.objects.create(
                    destinataire=chef,
                    message=f"Un dossier judiciaire ({dossier.numerodossier}) vous a été transmis par le secrétariat.",
                    dossier_concerne=dossier
                )
                messages.success(request, "Dossier transmis au chef de division avec succès.")
                return redirect('liste_dossiers_recus_opj')
            else:
                messages.error(request, "Veuillez sélectionner un chef de division valide.")
        # AJOUT : message d'erreur générique si aucune action n'a été effectuée
        if request.method == 'POST':
            messages.error(request, "Aucune action n'a été effectuée. Vérifiez le formulaire ou contactez l'administrateur.")
        return render(request, 'SIJI/transmettre_dossier_chef_division.html', {
            'dossier': dossier,
            'chefs_division': chefs_division
        })

@login_required
@user_passes_test(is_secretaire_parquet_ou_inspecteur)
def detail_dossier_secretaire(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    readonly = is_inspecteur_judiciaire(request.user)
    return render(request, 'SIJI/detail_dossier_secretaire.html', {'dossier': dossier, 'readonly': readonly})

def test_upload(request):
    if request.method == 'POST':
        print("request.FILES:", request.FILES)
        print("Clés request.FILES:", list(request.FILES.keys()))
    return render(request, 'test_upload.html')

@login_required
@user_passes_test(is_chef_division)
def detail_dossier_chef_division(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    return render(request, 'SIJI/detail_dossier_chef_division.html', {'dossier': dossier})

@login_required
@user_passes_test(is_opj)
def recherche_avancee_dossier(request):
    dossiers = DossierJudiciaire.objects.filter(opj_createur=request.user)
    
    if request.method == 'POST':
        numero_dossier = request.POST.get('numero_dossier', '').strip()
        date_creation = request.POST.get('date_creation', '').strip()
        nom_civil = request.POST.get('nom_civil', '').strip()
        
        # Filtrage par numéro de dossier
        if numero_dossier:
            dossiers = dossiers.filter(numerodossier__icontains=numero_dossier)
        
        # Filtrage par date de création
        if date_creation:
            try:
                date_obj = datetime.strptime(date_creation, '%Y-%m-%d').date()
                dossiers = dossiers.filter(datecreation__date=date_obj)
            except ValueError:
                # Si la date n'est pas valide, on ignore ce filtre
                pass
        
        # Filtrage par nom du civil
        if nom_civil:
            dossiers = dossiers.filter(
                Q(prevenu__nom__icontains=nom_civil) |
                Q(prevenu__prenom__icontains=nom_civil) |
                Q(prevenu__get_full_name__icontains=nom_civil)
            )
    
    context = {
        'dossiers': dossiers.order_by('-datecreation'),
        'numero_dossier': request.POST.get('numero_dossier', ''),
        'date_creation': request.POST.get('date_creation', ''),
        'nom_civil': request.POST.get('nom_civil', ''),
    }
    
    return render(request, 'SIJI/recherche_avancee_dossier.html', context)

@login_required
@user_passes_test(is_secretaire_parquet)
def recherche_avancee_dossier_secretaire(request):
    dossiers = DossierJudiciaire.objects.filter(parquet=request.user.parquet)
    if request.method == 'POST':
        numero_dossier = request.POST.get('numero_dossier', '').strip()
        date_creation = request.POST.get('date_creation', '').strip()
        nom_civil = request.POST.get('nom_civil', '').strip()

        if numero_dossier:
            dossiers = dossiers.filter(numerodossier__icontains=numero_dossier)
        if date_creation:
            try:
                date_obj = datetime.strptime(date_creation, '%Y-%m-%d').date()
                dossiers = dossiers.filter(datecreation=date_obj)
            except ValueError:
                pass
        if nom_civil:
            dossiers = dossiers.filter(
                Q(prevenu__nom__icontains=nom_civil) |
                Q(prevenu__prenom__icontains=nom_civil) |
                Q(prevenu__get_full_name__icontains=nom_civil)
            )
    context = {
        'dossiers': dossiers.order_by('-datecreation'),
        'numero_dossier': request.POST.get('numero_dossier', ''),
        'date_creation': request.POST.get('date_creation', ''),
        'nom_civil': request.POST.get('nom_civil', ''),
    }
    return render(request, 'SIJI/recherche_avancee_dossier.html', context)

@login_required
@user_passes_test(is_chef_division)
def selectionner_procureur_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    
    if request.method == 'POST':
        if dossier.chef_division_assigne == request.user and dossier.statut == 'en_cours_chef_division':
            procureur_id = request.POST.get('procureur')
            if procureur_id:
                try:
                    procureur = Personne.objects.get(id=procureur_id, role='procureur', parquet=dossier.parquet)
                    dossier.statut = 'transmis_procureur'
                    dossier.procureur_assigne = procureur
                    dossier.save()
                    
                    # Créer une notification pour le procureur
                    Notification.objects.create(
                        destinataire=procureur,
                        message=f"Nouveau dossier {dossier.numerodossier} transmis par le chef de division {request.user.get_full_name()}",
                        dossier_concerne=dossier
                    )
                    
                    messages.success(request, f"Dossier transmis au procureur {procureur.get_full_name()} avec succès.")
                    return redirect('dashboard_chef_division')
                except Personne.DoesNotExist:
                    messages.error(request, "Procureur sélectionné non trouvé.")
            else:
                messages.error(request, "Veuillez sélectionner un procureur.")
        else:
            messages.error(request, "Vous n'êtes pas autorisé à transmettre ce dossier.")
            return redirect('dashboard_chef_division')
    
    # Récupérer les procureurs du même parquet
    procureurs = Personne.objects.filter(
        role='procureur',
        parquet=dossier.parquet
    ).order_by('nom', 'postnom', 'prenom')
    
    return render(request, 'SIJI/selectionner_procureur.html', {
        'dossier': dossier,
        'procureurs': procureurs
    })

@login_required
@user_passes_test(is_procureur)
def detail_dossier_procureur(request, numerodossier):
    """Vue de détail d'un dossier pour le procureur (lecture seule)"""
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    
    # Vérifier que le procureur a accès à ce dossier
    if dossier.procureur_assigne != request.user:
        messages.error(request, "Vous n'êtes pas autorisé à consulter ce dossier.")
        return redirect('dashboard_procureur')
    
    # Récupérer les notifications liées à ce dossier
    notifications = Notification.objects.filter(
        dossier_concerne=dossier,
        destinataire=request.user
    ).order_by('-date_creation')
    
    context = {
        'dossier': dossier,
        'notifications': notifications,
        'readonly': True  # Indique que c'est en lecture seule
    }
    
    return render(request, 'SIJI/detail_dossier_procureur.html', context)

@login_required
@user_passes_test(is_magistrat)
def detail_dossier_magistrat(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    if dossier.magistrat_assigne != request.user:
        messages.error(request, "Vous n'êtes pas autorisé à consulter ce dossier.")
        return redirect('dashboard_magistrat')
    # On cherche la farde liée au dossier, au statut transmis_farde_magistrat
    farde = dossier.fardes.filter(statut_farde='transmis_farde_magistrat').first()
    return render(request, 'SIJI/detail_dossier_magistrat.html', {'dossier': dossier, 'farde': farde})

@login_required
@user_passes_test(is_chef_division)
def retourner_dossier_secretaire_chef_division_view(request, numerodossier):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    if dossier.chef_division_assigne != request.user:
        messages.error(request, "Vous n'êtes pas autorisé à retourner ce dossier.")
        return redirect('dashboard_chef_division')
    if request.method == 'POST':
        message_retour = request.POST.get('message_retour', '').strip()
        if not message_retour:
            messages.error(request, "Le message de retour est obligatoire.")
            return render(request, 'SIJI/retourner_dossier_secretaire.html', {'dossier': dossier})
        dossier.statut = 'retourne_secretaire'
        dossier.message_retour = message_retour
        dossier.date_retour = timezone.now()
        dossier.save()
        # Notifier le secrétaire assigné
        if dossier.secretaire_assigne:
            Notification.objects.create(
                destinataire=dossier.secretaire_assigne,
                message=f"Le dossier {dossier.numerodossier} a été retourné par le chef de division avec le message : {message_retour}",
                dossier_concerne=dossier
            )
        messages.success(request, "Dossier retourné au secrétaire avec succès.")
        return redirect('liste_dossiers_recus_chef_division')
    return render(request, 'SIJI/retourner_dossier_secretaire.html', {'dossier': dossier})

@login_required
@user_passes_test(is_secretaire_parquet)
def liste_dossiers_crees(request):
    dossiers = DossierJudiciaire.objects.filter(
        secretaire_assigne=request.user
    ).exclude(
        statut__in=['retourne_opj', 'retourne_secretaire', 'retourne_magistrat']
    ).order_by('-datecreation')
    return render(request, 'SIJI/liste_dossiers_crees.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_secretaire_parquet)
def liste_dossiers_recus_opj(request):
    dossiers = DossierJudiciaire.objects.filter(
        parquet=request.user.parquet,
        statut__in=['valide_opj', 'transmis_parquet', 'en_cours_chef_division']
    ).order_by('-datecreation')
    return render(request, 'SIJI/liste_dossiers_recus_opj.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_secretaire_parquet)
def liste_dossiers_retournes_chef_division(request):
    dossiers = DossierJudiciaire.objects.filter(
        statut='retourne_secretaire',
        parquet=request.user.parquet,
        magistrat_assigne__isnull=True
    ).order_by('-date_retour')
    return render(request, 'SIJI/liste_dossiers_retournes_chef_division.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_secretaire_parquet)
def liste_dossiers_classes(request):
    dossiers = DossierJudiciaire.objects.filter(
        statut='classement_sans_suite',
        parquet=request.user.parquet
    ).order_by(Coalesce('date_decision_procureur', 'datecreation').desc())
    return render(request, 'SIJI/liste_dossiers_classes.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_secretaire_parquet)
def liste_dossiers_retournes_apres_magistrat(request):
    dossiers = DossierJudiciaire.objects.filter(
        statut='retourne_secretaire',
        parquet=request.user.parquet,
        magistrat_assigne__isnull=False
    ).order_by('-date_retour')
    return render(request, 'SIJI/liste_dossiers_retournes_apres_magistrat.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_chef_division)
def liste_dossiers_recus_chef_division(request):
    dossiers = DossierJudiciaire.objects.filter(
        chef_division_assigne=request.user,
        statut='en_cours_chef_division'
    ).order_by('-datecreation')
    return render(request, 'SIJI/liste_dossiers_recus_chef_division.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_chef_division)
def liste_dossiers_classes_chef_division(request):
    dossiers_classes = DossierJudiciaire.objects.filter(
        chef_division_assigne=request.user,
        statut='classement_sans_suite'
    ).order_by('-date_decision_procureur')
    return render(request, 'SIJI/liste_dossiers_classes_chef_division.html', {'dossiers_classes': dossiers_classes})

@login_required
@user_passes_test(is_chef_division)
def liste_dossiers_retournes_magistrat(request):
    dossiers_retournes_magistrat = DossierJudiciaire.objects.filter(
        chef_division_assigne=request.user,
        statut='retourne_magistrat'
    ).order_by('-date_retour')
    return render(request, 'SIJI/liste_dossiers_retournes_magistrat.html', {'dossiers_retournes_magistrat': dossiers_retournes_magistrat})

@login_required
@user_passes_test(is_chef_division)
def liste_dossiers_classes_chef_division(request):
    dossiers_classes = DossierJudiciaire.objects.filter(
        chef_division_assigne=request.user,
        statut='classement_sans_suite'
    ).order_by('-date_decision_procureur')
    return render(request, 'SIJI/liste_dossiers_classes_chef_division.html', {'dossiers_classes': dossiers_classes})

@login_required
@user_passes_test(is_procureur)
def liste_dossiers_recus_procureur(request):
    dossiers = DossierJudiciaire.objects.filter(
        procureur_assigne=request.user,
        statut='transmis_procureur'
    ).order_by('-datecreation')
    return render(request, 'SIJI/liste_dossiers_recus_procureur.html', {'dossiers': dossiers})

@login_required
@user_passes_test(is_procureur)
def liste_dossiers_classes_procureur(request):
    dossiers_classes = DossierJudiciaire.objects.filter(
        procureur_assigne=request.user,
        statut='classement_sans_suite'
    ).order_by('-date_decision_procureur')
    return render(request, 'SIJI/liste_dossiers_classes_procureur.html', {'dossiers_classes': dossiers_classes})

@login_required
@user_passes_test(is_secretaire)
def liste_fardes_secretaire(request):
    # Exclure les fardes avec condamnation enregistrée ou affaire close
    fardes = FardeJudiciaire.objects.filter(
        dossiers__secretaire_assigne=request.user
    ).exclude(
        statut_farde__in=['CONDAMNATION_ENREGISTREE', 'AFFAIRE_CLOSE', 'clos_farde']
    ).distinct().order_by('-date_ouverture')
    return render(request, 'SIJI/liste_fardes_secretaire.html', {'fardes': fardes})

@login_required
def detail_farde_et_dossier(request, id):
    farde = get_object_or_404(FardeJudiciaire, id=id)
    if farde.statut_farde == 'CONDAMNATION_ENREGISTREE':
        return redirect('detail_farde_condamnation', id=farde.id)
    dossier = farde.dossiers.first() if farde.dossiers.exists() else None
    peines = farde.peines.all().order_by('-date_decision')
    readonly = False
    if hasattr(request.user, 'role'):
        if (
            request.user.role == 'Chef prison'
            or is_inspecteur_judiciaire(request.user)
            or request.user.role.lower() in ['dgm', 'agent_dgm', 'police', 'agent_police']
        ):
            readonly = True
    return render(request, 'SIJI/detail_farde_et_dossier.html', {
        'farde': farde, 
        'dossier': dossier,
        'peines': peines,
        'readonly': readonly
    })

@login_required
@user_passes_test(is_secretaire)
def modifier_farde_judiciaire(request, id):
    farde = get_object_or_404(FardeJudiciaire, id=id)
    if request.method == 'POST':
        form = FardeJudiciaireForm(request.POST, instance=farde)
        if form.is_valid():
            form.save()
            messages.success(request, "Farde judiciaire modifiée avec succès.")
            return redirect('detail_farde_et_dossier', id=farde.id)
    else:
        form = FardeJudiciaireForm(instance=farde)
    return render(request, 'SIJI/modifier_farde_judiciaire.html', {'form': form, 'farde': farde})

@login_required
@user_passes_test(is_secretaire)
def transmettre_farde_magistrat_view(request, numerodossier, farde_id):
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=numerodossier)
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    magistrats = Personne.objects.filter(role='magistrat', parquet=dossier.parquet)
    if request.method == 'POST':
        magistrat_id = request.POST.get('magistrat_assigne')
        if magistrat_id:
            try:
                magistrat = Personne.objects.get(id=magistrat_id, role='magistrat', parquet=dossier.parquet)
                dossier.magistrat_assigne = magistrat
                dossier.date_transmission_magistrat = timezone.now()
                dossier.save()
                farde.statut_farde = 'transmis_farde_magistrat'
                farde.save()
                Notification.objects.create(
                    destinataire=magistrat,
                    message=f"Une nouvelle farde (N° {farde.numero_farde}) vous a été transmise pour le dossier {dossier.numerodossier}.",
                    dossier_concerne=dossier,
                    farde_concerne=farde
                )
                messages.success(request, "Farde transmise au magistrat avec succès.")
                return redirect('liste_dossiers_retournes_apres_magistrat')
            except Personne.DoesNotExist:
                messages.error(request, "Magistrat sélectionné non trouvé.")
        else:
            messages.error(request, "Veuillez sélectionner un magistrat.")
    return render(request, 'SIJI/transmettre_farde_magistrat.html', {
        'dossier': dossier,
        'farde': farde,
        'magistrats': magistrats
    })



@login_required
def diagnostic_fardes_global(request):
    # Dictionnaire complet des couleurs pour chaque statut (en minuscules)
    STATUS_COLORS = {
        'nouveau_farde': 'bg-primary',
        'transmis_farde_procureur': 'bg-info',
        'instruction_farde_magistrat': 'bg-warning',
        'transmis_farde_magistrat': 'bg-secondary',
        'retourne_procureur_magistrat': 'bg-danger',
        'renvoi_farde_tribunal': 'bg-dark',
        'jugement': 'bg-success',
        'archive': 'bg-light text-dark',
        'en_attente_farde_documents': 'bg-info',
        'clos_farde': 'bg-primary',
        'transmis_prison': 'bg-dark',
        'affaire_close': 'bg-success',  # Version minuscule
        'AFFAIRE_CLOSE': 'bg-success',  # Version majuscule
        'condamnation_enregistree': 'bg-success',
        'CONDAMNATION_ENREGISTREE': 'bg-success'
    }

    # Récupération des fardes avec optimisation
    fardes = (
        FardeJudiciaire.objects
        .prefetch_related('dossiers')
        .annotate(
            total_dossiers=Count('dossiers'),
            dossiers_non_assignes=Count('dossiers', filter=Q(dossiers__magistrat_assigne=None))
        )
        .order_by('-date_ouverture')
    )

    # Préparation des données pour le template
    fardes_data = []
    for farde in fardes:
        # Normalisation du statut pour la couleur
        statut_key = farde.statut_farde.lower()  # Convertit en minuscules pour la correspondance
        
        fardes_data.append({
            'id': farde.id,
            'numero': farde.numero_farde,
            'statut': farde.get_statut_farde_display(),
            'statut_raw': farde.statut_farde,
            'status_color': STATUS_COLORS.get(
                farde.statut_farde,  # Essaie d'abord la clé exacte
                STATUS_COLORS.get(statut_key, 'bg-light')  # Fallback en minuscules
            ),
            'total_dossiers': farde.total_dossiers,
            'dossiers_non_assignes': farde.dossiers_non_assignes,
            'date_ouverture': farde.date_ouverture.strftime('%d/%m/%Y'),
            'type_farde': farde.get_type_farde_display()
        })

    return render(request, 'SIJI/diagnostic_fardes_global.html', {
        'fardes': fardes_data,
        'stats': {
            'total': fardes.count(),
            'actives': fardes.exclude(statut_farde__in=['archive', 'clos_farde', 'affaire_close', 'AFFAIRE_CLOSE']).count()
        }
    })

@login_required
@user_passes_test(is_magistrat)
def dossiers_assignes_instruction(request):
    dossiers = DossierJudiciaire.objects.filter(
        magistrat_assigne=request.user
    ).exclude(statut__in=['retourne_secretaire', 'retourne_magistrat']).order_by('-datecreation')
    context = {
        'dossiers': dossiers
    }
    return render(request, 'SIJI/dossiers_assignes_instruction.html', context)

@login_required
@user_passes_test(is_magistrat)
def fardes_transmises_instruire(request):
    fardes_transmises = []
    fardes = FardeJudiciaire.objects.filter(statut_farde='transmis_farde_magistrat')
    for farde in fardes:
        for dossier in farde.dossiers.all():
            if dossier.magistrat_assigne == request.user:
                fardes_transmises.append({'dossier': dossier, 'farde': farde})
    context = {
        'fardes_transmises': fardes_transmises
    }
    return render(request, 'SIJI/fardes_transmises_instruire.html', context)

@login_required
@user_passes_test(is_procureur)
def retourner_farde_magistrat_view(request, farde_id):
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    
    # Vérifier que la farde est bien transmise au procureur
    if farde.statut_farde != 'transmis_farde_procureur':
        messages.error(request, "Cette farde n'est pas en attente de décision du procureur.")
        return redirect('dashboard_procureur')
    
    if request.method == 'POST':
        note_procureur = request.POST.get('note_procureur', '').strip()
        
        if note_procureur:
            # Mettre à jour la farde
            farde.statut_farde = 'retourne_procureur_magistrat'
            farde.note_procureur = note_procureur
            farde.date_retour_procureur = timezone.now()
            farde.procureur_qui_retourne = request.user
            farde.save()
            
            # Créer une notification pour le magistrat assigné (via les dossiers liés)
            dossiers = farde.dossiers.all()
            for dossier in dossiers:
                if dossier.magistrat_assigne:
                    Notification.objects.create(
                        destinataire=dossier.magistrat_assigne,
                        message=f"La farde {farde.numero_farde} a été retournée par le procureur avec une note.",
                        farde_concerne=farde,
                        lien_associe=f"/dashboard/magistrat/farde/{farde.id}/instruire/"
                    )
            
            messages.success(request, f"La farde {farde.numero_farde} a été retournée au magistrat avec succès.")
            return redirect('dashboard_procureur')
        else:
            messages.error(request, "La note du procureur est obligatoire.")
    
    # Récupérer les dossiers liés à cette farde
    dossiers = farde.dossiers.all()
    
    context = {
        'farde': farde,
        'dossiers': dossiers,
    }
    return render(request, 'SIJI/retourner_farde_magistrat.html', context)

@login_required
@user_passes_test(is_greffier)
def enregistrer_peine_greffier_view(request, farde_id):
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    # Vérifier que le greffier appartient au tribunal de la farde
    if not hasattr(request.user, 'tribunal') or farde.tribunal != request.user.tribunal:
        messages.error(request, "Vous n'êtes pas autorisé à enregistrer une peine pour cette farde.")
        return redirect('dashboard_greffier')
    # Vérifier le statut de la farde
    if farde.statut_farde != 'renvoi_farde_tribunal':
        messages.error(request, "Cette farde n'est pas en attente d'une décision du greffier.")
        return redirect('dashboard_greffier')
    if request.method == 'POST':
        # Si acquittement/non-lieu
        if 'affaire_close' in request.POST:
            farde.statut_farde = 'AFFAIRE_CLOSE'
            farde.save()
            # Mettre à jour le dossier principal lié à la farde
            dossier = farde.dossiers.first() if farde.dossiers.exists() else None
            if dossier:
                dossier.statut = 'classement_sans_suite'  # ou 'retourne_secretaire' selon ta logique
                # Affecter au secrétaire du parquet si possible
                if not dossier.secretaire_assigne and dossier.parquet:
                    secretaire = Personne.objects.filter(parquet=dossier.parquet, role='secretaire').first()
                    if secretaire:
                        dossier.secretaire_assigne = secretaire
                dossier.save()
                # Notifier le secrétaire
                if dossier.secretaire_assigne:
                    Notification.objects.create(
                        destinataire=dossier.secretaire_assigne,
                        message=f"Le dossier {dossier.numerodossier} a été classé sans suite (acquittement/non-lieu) par le greffier.",
                        dossier_concerne=dossier
                    )
            messages.success(request, "Affaire clôturée (acquittement/non-lieu) et dossier transmis au secrétaire.")
            return redirect('dashboard_greffier')
        # Sinon, condamnation classique
        form = PeineForm(request.POST)
        if form.is_valid():
            peine = form.save(commit=False)
            peine.farde = farde
            peine.statut = 'CONDAMNATION_ENREGISTREE'
            farde.statut_farde = 'CONDAMNATION_ENREGISTREE'
            peine.save()
            farde.save()
            # Notifications internes
            notifier_peine_enregistree(
                farde,
                f"Une peine a été enregistrée pour la farde N° {farde.numero_farde}."
            )
            messages.success(request, "Décision enregistrée avec succès.")
            return redirect('detail_farde_et_dossier', farde.id)
    else:
        form = PeineForm()
    return render(request, 'SIJI/enregistrer_peine_greffier.html', {'farde': farde, 'form': form})

@login_required
def toutes_mes_notifications(request):
    notifications = request.user.notifications_recues.all().order_by('-date_creation')
    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'SIJI/toutes_notifications.html', {'page_obj': page_obj})

@login_required
def detail_farde_condamnation(request, id):
    farde = get_object_or_404(FardeJudiciaire, id=id)
    dossier = farde.dossiers.first() if farde.dossiers.exists() else None
    peines = farde.peines.all().order_by('-date_decision')
    readonly = is_inspecteur_judiciaire(request.user) if hasattr(request.user, 'role') else False
    return render(request, 'SIJI/detail_farde_condamnation.html', {
        'farde': farde,
        'dossier': dossier,
        'peines': peines,
        'readonly': readonly
    })

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def fardes_condamnees_inspecteur(request):
    """Vue pour afficher toutes les fardes ayant des peines avec statut CONDAMNATION_ENREGISTREE et SANS casier"""
    # Récupérer toutes les fardes qui ont des peines avec statut CONDAMNATION_ENREGISTREE
    fardes_condamnees = FardeJudiciaire.objects.filter(
        peines__statut='CONDAMNATION_ENREGISTREE'
    ).distinct().prefetch_related('dossiers', 'dossiers__prevenu', 'peines', 'casiers_judiciaires').order_by('-date_ouverture')
    
    # Préparer les données pour l'affichage
    fardes_data = []
    for farde in fardes_condamnees:
        # On ne garde que les fardes sans casier
        if farde.casiers_judiciaires.count() == 0:
            dossiers = farde.dossiers.all()
            for dossier in dossiers:
                casiers_existants = CasierJudiciaire.objects.filter(personne=dossier.prevenu).count()
                fardes_data.append({
                    'farde': farde,
                    'dossier': dossier,
                    'prevenu': dossier.prevenu,
                    'peines': farde.peines.filter(statut='CONDAMNATION_ENREGISTREE'),
                    'casiers_existants': casiers_existants,
                    'prochain_numero_casier': casiers_existants + 1
                })
    
    context = {
        'fardes_data': fardes_data,
    }
    return render(request, 'SIJI/fardes_condamnees_inspecteur.html', context)

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def creer_casier_judiciaire_inspecteur(request, farde_id, dossier_id):
    """Vue pour créer un casier judiciaire à partir d'une farde condamnée"""
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    dossier = get_object_or_404(DossierJudiciaire, numerodossier=dossier_id)
    personne = dossier.prevenu

    # Vérifier unicité farde → casier
    if CasierJudiciaire.objects.filter(farde=farde).exists():
        messages.error(request, "Un casier existe déjà pour cette farde.")
        return redirect('detail_farde_et_dossier', id=farde_id)

    # Vérifier que la farde a bien des peines condamnées
    if not farde.peines.filter(statut='CONDAMNATION_ENREGISTREE').exists():
        messages.error(request, "Cette farde n'a pas de condamnation enregistrée.")
        return redirect('fardes_condamnees_inspecteur')

    # Vérifier que le dossier appartient à cette farde
    if dossier not in farde.dossiers.all():
        messages.error(request, "Ce dossier n'appartient pas à cette farde.")
        return redirect('fardes_condamnees_inspecteur')

    if request.method == 'POST':
        form = CasierJudiciaireCreationForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    casiers_existants = CasierJudiciaire.objects.filter(personne=personne).count()
                    numero_casier = casiers_existants + 1
                    historique = form.cleaned_data['historique']
                    nouveau_casier = CasierJudiciaire(
                        personne=personne,
                        farde=farde,
                        numero_casier=numero_casier,
                        inspecteur_responsable=request.user,
                        historique=historique
                    )
                    nouveau_casier.save()
                    messages.success(request, f"Casier judiciaire #{numero_casier} créé avec succès pour {personne.nom} {personne.postnom} {personne.prenom}.")
                    return redirect('consolidation_casier_idnn', idnn=personne.idnn)
            except Exception as e:
                print("[DEBUG CASIER] Erreur lors de la création du casier:", str(e))
                messages.error(request, f"Erreur lors de la création du casier : {str(e)}")
                return redirect('fardes_condamnees_inspecteur')
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
    else:
        form = CasierJudiciaireCreationForm()
    casiers_existants = CasierJudiciaire.objects.filter(personne=personne).count()
    context = {
        'farde': farde,
        'dossier': dossier,
        'prevenu': personne,
        'casiers_existants': casiers_existants,
        'prochain_numero_casier': casiers_existants + 1,
        'peines': farde.peines.filter(statut='CONDAMNATION_ENREGISTREE'),
        'form': form,
    }
    return render(request, 'SIJI/creer_casier_judiciaire_inspecteur.html', context)

@login_required
@user_passes_test(lambda u: is_inspecteur_judiciaire(u) or is_dgm_agent(u) or is_agent_police(u))
def consolidation_casier_idnn(request, idnn):
    """Vue pour afficher tous les casiers et uniquement les fardes et dossiers associés à un casier pour un IDNN"""
    try:
        personne = CivileInfo.objects.get(idnn=idnn)
    except CivileInfo.DoesNotExist:
        messages.error(request, f"Personne avec l'IDNN {idnn} non trouvée.")
        return redirect('fardes_condamnees_inspecteur')
    # Récupérer tous les casiers de cette personne
    casiers = CasierJudiciaire.objects.filter(personne=personne).order_by('numero_casier')
    # Récupérer toutes les fardes qui ont un casier pour cette personne
    fardes_avec_casier = FardeJudiciaire.objects.filter(casiers_judiciaires__personne=personne).distinct().order_by('-date_ouverture')
    # Récupérer uniquement les dossiers liés à une farde ayant un casier pour ce prévenu
    dossiers = DossierJudiciaire.objects.filter(fardes__in=fardes_avec_casier, prevenu=personne).distinct().order_by('-datecreation')
    # Lecture seule pour DGM et Police
    readonly = False
    if hasattr(request.user, 'role') and request.user.role and request.user.role.lower() in ['dgm', 'agent_dgm', 'police', 'agent_police']:
        readonly = True
    context = {
        'personne': personne,
        'casiers': casiers,
        'dossiers': dossiers,
        'fardes': fardes_avec_casier,
        'readonly': readonly,
    }
    return render(request, 'SIJI/consolidation_casier_idnn.html', context)

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def recherche_casier_idnn_inspecteur(request):
    idnn = None
    has_casier = False
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        if idnn:
            # Vérifier si la personne existe et a au moins un casier
            from .models import CivileInfo, CasierJudiciaire
            try:
                personne = CivileInfo.objects.get(idnn=idnn)
                has_casier = CasierJudiciaire.objects.filter(personne=personne).exists()
                if not has_casier:
                    messages.error(request, "Aucun casier trouvé pour cet IDNN.")
                    idnn = None
            except CivileInfo.DoesNotExist:
                messages.error(request, "IDNN non trouvé.")
                idnn = None
        else:
            messages.error(request, "Veuillez saisir un IDNN.")
    return render(request, 'SIJI/recherche_casier_idnn_inspecteur.html', {'idnn': idnn, 'has_casier': has_casier})

@login_required
@user_passes_test(is_inspecteur_judiciaire)
def liste_idnn_avec_casier(request):
    # Récupérer tous les IDNN des personnes ayant au moins un casier judiciaire
    idnns = (
        CasierJudiciaire.objects.values_list('personne__idnn', flat=True)
        .distinct()
        .order_by('personne__idnn')
    )
    return render(request, 'SIJI/liste_idnn_avec_casier.html', {'idnns': idnns})

@login_required
@user_passes_test(is_dgm_agent)
def recherche_casier_idnn_dgm(request):
    idnn = None
    has_casier = False
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        if idnn:
            from .models import CivileInfo, CasierJudiciaire
            try:
                personne = CivileInfo.objects.get(idnn=idnn)
                has_casier = CasierJudiciaire.objects.filter(personne=personne).exists()
                if not has_casier:
                    messages.error(request, "Aucun casier trouvé pour cet IDNN.")
                    idnn = None
            except CivileInfo.DoesNotExist:
                messages.error(request, "IDNN non trouvé.")
                idnn = None
        else:
            messages.error(request, "Veuillez saisir un IDNN.")
    return render(request, 'SIJI/recherche_casier_idnn_inspecteur.html', {'idnn': idnn, 'has_casier': has_casier, 'role': 'dgm'})

@login_required
@user_passes_test(is_police_agent)
def recherche_casier_idnn_police(request):
    idnn = None
    has_casier = False
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        if idnn:
            from .models import CivileInfo, CasierJudiciaire
            try:
                personne = CivileInfo.objects.get(idnn=idnn)
                has_casier = CasierJudiciaire.objects.filter(personne=personne).exists()
                if not has_casier:
                    messages.error(request, "Aucun casier trouvé pour cet IDNN.")
                    idnn = None
            except CivileInfo.DoesNotExist:
                messages.error(request, "IDNN non trouvé.")
                idnn = None
        else:
            messages.error(request, "Veuillez saisir un IDNN.")
    return render(request, 'SIJI/recherche_casier_idnn_inspecteur.html', {'idnn': idnn, 'has_casier': has_casier, 'role': 'police'})

@login_required
@user_passes_test(is_opj)
def recherche_casier_idnn_opj(request):
    idnn = None
    has_casier = False
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        if idnn:
            from .models import CivileInfo, CasierJudiciaire
            try:
                personne = CivileInfo.objects.get(idnn=idnn)
                has_casier = CasierJudiciaire.objects.filter(personne=personne).exists()
                if not has_casier:
                    messages.error(request, "Aucun casier trouvé pour cet IDNN.")
                    idnn = None
            except CivileInfo.DoesNotExist:
                messages.error(request, "IDNN non trouvé.")
                idnn = None
        else:
            messages.error(request, "Veuillez saisir un IDNN.")
    return render(request, 'SIJI/recherche_casier_idnn_inspecteur.html', {'idnn': idnn, 'has_casier': has_casier, 'role': 'opj'})

@login_required
@user_passes_test(is_secretaire)
def recherche_casier_idnn_secretaire(request):
    idnn = None
    has_casier = False
    if request.method == 'POST':
        idnn = request.POST.get('idnn')
        if idnn:
            from .models import CivileInfo, CasierJudiciaire
            try:
                personne = CivileInfo.objects.get(idnn=idnn)
                has_casier = CasierJudiciaire.objects.filter(personne=personne).exists()
                if not has_casier:
                    messages.error(request, "Aucun casier trouvé pour cet IDNN.")
                    idnn = None
            except CivileInfo.DoesNotExist:
                messages.error(request, "IDNN non trouvé.")
                idnn = None
        else:
            messages.error(request, "Veuillez saisir un IDNN.")
    return render(request, 'SIJI/recherche_casier_idnn_inspecteur.html', {'idnn': idnn, 'has_casier': has_casier, 'role': 'secretaire'})

@login_required
@user_passes_test(is_dgm_agent)
def consulter_casier_dgm(request, idCasier=None):
    if idCasier:
        # Vue pour consulter un casier spécifique
        casier = get_object_or_404(CasierJudiciaire, idCasier=idCasier)
        return render(request, 'SIJI/consulter_casier_judiciaire_detail.html', {'casier': casier})
    else:
        # Vue pour lister tous les casiers
        casiers = CasierJudiciaire.objects.all().order_by('-date_creation')
        return render(request, 'SIJI/consulter_casier_judiciaire.html', {'casiers': casiers})

@login_required
@user_passes_test(is_police_agent)
def consulter_casier_police(request, idCasier=None):
    if idCasier:
        # Vue pour consulter un casier spécifique
        casier = get_object_or_404(CasierJudiciaire, idCasier=idCasier)
        return render(request, 'SIJI/consulter_casier_judiciaire_detail.html', {'casier': casier})
    else:
        # Vue pour lister tous les casiers
        casiers = CasierJudiciaire.objects.all().order_by('-date_creation')
        return render(request, 'SIJI/consulter_casier_judiciaire.html', {'casiers': casiers})

@login_required
@user_passes_test(is_opj)
def consulter_casier_opj(request, idCasier=None):
    if idCasier:
        # Vue pour consulter un casier spécifique
        casier = get_object_or_404(CasierJudiciaire, idCasier=idCasier)
        return render(request, 'SIJI/consulter_casier_judiciaire_detail.html', {'casier': casier})
    else:
        # Vue pour lister tous les casiers
        casiers = CasierJudiciaire.objects.all().order_by('-date_creation')
        return render(request, 'SIJI/consulter_casier_judiciaire.html', {'casiers': casiers})

@login_required
@user_passes_test(is_secretaire)
def consulter_casier_secretaire(request, idCasier=None):
    if idCasier:
        # Vue pour consulter un casier spécifique
        casier = get_object_or_404(CasierJudiciaire, idCasier=idCasier)
        return render(request, 'SIJI/consulter_casier_judiciaire_detail.html', {'casier': casier})
    else:
        # Vue pour lister tous les casiers
        casiers = CasierJudiciaire.objects.all().order_by('-date_creation')
        return render(request, 'SIJI/consulter_casier_judiciaire.html', {'casiers': casiers})

@login_required
@user_passes_test(is_procureur)
def fardes_transmises_procureur(request):
    fardes = FardeJudiciaire.objects.filter(statut_farde='transmis_farde_procureur').order_by('-date_ouverture')
    return render(request, 'SIJI/fardes_transmises_procureur.html', {'fardes': fardes})

@login_required
@user_passes_test(is_magistrat)
def fardes_retournees_par_procureur(request):
    fardes_retournees_procureur = []
    fardes_retournees = FardeJudiciaire.objects.filter(statut_farde='retourne_procureur_magistrat')
    for farde in fardes_retournees:
        for dossier in farde.dossiers.all():
            if dossier.magistrat_assigne == request.user:
                fardes_retournees_procureur.append({'dossier': dossier, 'farde': farde})
    return render(request, 'SIJI/fardes_retournees_par_procureur.html', {'fardes_retournees_procureur': fardes_retournees_procureur})

@login_required
@user_passes_test(is_magistrat)
def fardes_terminees_magistrat(request):
    fardes_clos = []
    fardes_fermees = FardeJudiciaire.objects.filter(
        statut_farde__in=['clos_farde', 'CONDAMNATION_ENREGISTREE', 'AFFAIRE_CLOSE']
    )
    for farde in fardes_fermees:
        for dossier in farde.dossiers.all():
            if dossier.magistrat_assigne == request.user:
                fardes_clos.append({'dossier': dossier, 'farde': farde})
    return render(request, 'SIJI/fardes_terminees_magistrat.html', {'fardes_clos': fardes_clos})

@login_required
@user_passes_test(is_secretaire_parquet)
def transmettre_farde_prison(request, farde_id):
    from .models import Prison
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    prisons = Prison.objects.select_related('chef_prison').all()
    if request.method == 'POST':
        prison_id = request.POST.get('prison')
        if prison_id:
            prison = Prison.objects.get(id=prison_id)
            # Ici, tu peux ajouter la logique de notification ou d'affectation
            farde.statut_farde = 'transmis_prison'
            farde.prison = prison  # Lier la farde à la prison
            farde.save()
            # Notifier le chef de prison
            if prison.chef_prison:
                Notification.objects.create(
                    destinataire=prison.chef_prison,
                    message=f"Une farde condamnée (N° {farde.numero_farde}) vous a été transmise pour exécution de la peine.",
                    farde_concerne=farde
                )
            messages.success(request, "Farde transmise à la prison avec succès.")
            return redirect('dashboard_secretaire')
        else:
            messages.error(request, "Veuillez choisir une prison.")
    return render(request, 'SIJI/transmettre_farde_prison.html', {'farde': farde, 'prisons': prisons})

@login_required
@user_passes_test(is_chef_prison)
def valider_farde_chef_prison(request, farde_id):
    from .models import FardeJudiciaire
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    if request.method == 'POST':
        # Vérifier que la farde est bien transmise à la prison du chef connecté
        if farde.statut_farde == 'transmis_prison' and farde.prison and farde.prison.chef_prison == request.user:
            farde.statut_farde = 'en_cours_detention'
            farde.save()
            messages.success(request, f"Farde {farde.numero_farde} validée et prise en charge.")
        else:
            messages.error(request, "Vous n'êtes pas autorisé à valider cette farde.")
    return redirect('dashboard_chef_prison')

@login_required
@user_passes_test(is_chef_prison)
def remplir_permission_sortie(request, farde_id):
    from .models import FardeJudiciaire, PermissionSortie
    farde = get_object_or_404(FardeJudiciaire, id=farde_id)
    peine = farde.peines.first()
    if not peine or not peine.duree or not peine.date_decision:
        messages.error(request, "Aucune peine complète n'est enregistrée pour cette farde.")
        return redirect('dashboard_chef_prison')
    # Calcul de la date de fin de peine
    date_fin = peine.date_decision + timezone.timedelta(days=peine.duree)
    if timezone.now().date() < date_fin:
        messages.error(request, "La durée de la peine n'est pas encore épuisée.")
        return redirect('dashboard_chef_prison')
    if request.method == 'POST':
        motif = request.POST.get('motif', 'Fin de peine')
        date_sortie = timezone.now()
        date_retour = date_sortie + timezone.timedelta(days=1)  # Par défaut, retour le lendemain
        permission = PermissionSortie.objects.create(
            personne=farde.dossiers.first().prevenu,
            motif=motif,
            date_sortie=date_sortie,
            date_retour=date_retour,
            statut='en_attente',
            chef_prison=request.user
        )
        # Notification mail automatique (HTML)
        html_message = f"""
        <h2>Permission de sortie à valider</h2>
        <p>Une permission de sortie doit être validée pour la farde <strong>{farde.numero_farde}</strong> (fin de peine atteinte).</p>
        <ul>
            <li><strong>Nom du détenu :</strong> {farde.dossiers.first.prevenu.get_full_name}</li>
            <li><strong>Date de sortie prévue :</strong> {date_sortie.strftime('%d/%m/%Y %H:%M')}</li>
            <li><strong>Date de retour prévue :</strong> {date_retour.strftime('%d/%m/%Y %H:%M')}</li>
            <li><strong>Motif :</strong> {motif}</li>
        </ul>
        <p>Merci de vous connecter à la plateforme pour valider ou refuser cette permission.</p>
        """
        send_mail(
            subject="Permission de sortie à valider",
            message=f"Une permission de sortie doit être validée pour la farde {farde.numero_farde} (fin de peine atteinte).",
            from_email=None,
            recipient_list=[request.user.email],
            fail_silently=True,
            html_message=html_message
        )
        messages.success(request, "Permission de sortie créée et notification envoyée.")
        return redirect('dashboard_chef_prison')
    return render(request, 'SIJI/remplir_permission_sortie.html', {'farde': farde, 'peine': peine})

@login_required
@user_passes_test(is_secretaire_parquet)
def page_fardes_terminees_secretaire(request):
    fardes_clos = FardeJudiciaire.objects.filter(
        statut_farde__in=['clos_farde', 'CONDAMNATION_ENREGISTREE', 'AFFAIRE_CLOSE']
    ).filter(
        dossiers__secretaire_assigne=request.user
    ).distinct().order_by('-date_ouverture')
    return render(request, 'SIJI/page_fardes_terminees_secretaire.html', {'fardes_clos': fardes_clos})

@login_required
@user_passes_test(is_secretaire_parquet)
def page_fardes_a_transmettre_magistrat_secretaire(request):
    fardes_a_transmettre_magistrat = FardeJudiciaire.objects.filter(
        statut_farde='transmis_farde_procureur',
        dossiers__secretaire_assigne=request.user,
        dossiers__magistrat_assigne__isnull=False
    ).distinct().order_by('-date_ouverture')
    return render(request, 'SIJI/page_fardes_a_transmettre_magistrat_secretaire.html', {'fardes_a_transmettre_magistrat': fardes_a_transmettre_magistrat})

@login_required
@user_passes_test(is_bcs)
def dashboard_bcs(request):
    return render(request, 'SIJI/dashboard_bcs.html')

@login_required
@user_passes_test(is_csc)
def dashboard_csc(request):
    return render(request, 'SIJI/dashboard_csc.html')