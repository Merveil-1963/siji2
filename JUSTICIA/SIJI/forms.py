from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import (
    Personne, DossierJudiciaire, FardeJudiciaire, CasierJudiciaire,
    CivileInfo, Province, Ville, Commune, GENRE_CHOICES, GROUPE_SANGUIN_CHOICES,
    ETAT_CIVIL_CHOICES, CentrePolice, Parquet, PreuveFarde, Peine
)
from django.utils import timezone
from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Province, Ville, Commune, CentrePolice

class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Nom d'utilisateur",
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Entrez votre nom d\'utilisateur',
            'autocomplete': 'username'
        })
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Entrez votre mot de passe',
            'autocomplete': 'current-password'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control'})
        self.fields['password'].widget.attrs.update({'class': 'form-control'})
        self.fields['username'].label = "Nom d'utilisateur"
        self.fields['password'].label = "Mot de passe"

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')

        if username and password:
            if not self.user_cache:
                raise forms.ValidationError(
                    "Nom d'utilisateur ou mot de passe incorrect.",
                    code='invalid_login'
                )
        return cleaned_data

class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    nom = forms.CharField(max_length=100, required=True)
    postnom = forms.CharField(max_length=100, required=True)
    prenom = forms.CharField(max_length=100, required=True)
    genre = forms.ChoiceField(choices=GENRE_CHOICES, required=True)
    date_naissance = forms.DateField(required=True, widget=forms.DateInput(attrs={'type': 'date'}))
    lieu_naissance = forms.CharField(max_length=100, required=True)
    role = forms.ChoiceField(choices=Personne.ROLE_CHOICES, required=True)

    class Meta:
        model = Personne
        fields = ('username', 'email', 'nom', 'postnom', 'prenom', 'genre', 
                 'date_naissance', 'lieu_naissance', 'role', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Personnalisation des widgets
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})
        
        # Personnalisation des labels
        self.fields['username'].label = "Nom d'utilisateur"
        self.fields['password1'].label = "Mot de passe"
        self.fields['password2'].label = "Confirmer le mot de passe"
        self.fields['email'].label = "Adresse email"
        self.fields['nom'].label = "Nom"
        self.fields['postnom'].label = "Post-nom"
        self.fields['prenom'].label = "Prénom"
        self.fields['genre'].label = "Genre"
        self.fields['date_naissance'].label = "Date de naissance"
        self.fields['lieu_naissance'].label = "Lieu de naissance"
        self.fields['role'].label = "Rôle"
        self.fields['role'].choices = list(Personne.ROLE_CHOICES)

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.nom = self.cleaned_data['nom']
        user.postnom = self.cleaned_data['postnom']
        user.prenom = self.cleaned_data['prenom']
        user.genre = self.cleaned_data['genre']
        user.date_naissance = self.cleaned_data['date_naissance']
        user.lieu_naissance = self.cleaned_data['lieu_naissance']
        user.role = self.cleaned_data['role']
        
        if commit:
            user.save()
        return user

class PersonneForm(forms.ModelForm):
    password1 = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=True
    )
    password2 = forms.CharField(
        label="Confirmer le mot de passe",
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=True
    )

    class Meta:
        model = Personne
        fields = [
            'username', 'nom', 'postnom', 'prenom', 'genre', 
            'lieu_naissance', 'date_naissance', 'role',
            'email', 'password1', 'password2'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'postnom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'genre': forms.Select(attrs={'class': 'form-control'}),
            'lieu_naissance': forms.TextInput(attrs={'class': 'form-control'}),
            'date_naissance': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return password2

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
        return user
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control'})
        self.fields['password1'].label = "Mot de passe"
        self.fields['password2'].label = "Confirmer le mot de passe"
        
    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        
        if not role:
            raise forms.ValidationError("Veuillez sélectionner un rôle.")

        return cleaned_data

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = single_file_clean(data, initial)
        return result

class CivileInfoForm(forms.ModelForm):
    class Meta:
        model = CivileInfo
        fields = [
            'idnn', 'nom', 'postnom', 'prenom', 'genre', 'profession',
            'etatcivile', 'lieu_naissance', 'date_naissance', 'telephone',
            'email', 'adresse', 'numeromaison', 'avenue_historique',
            'province', 'ville', 'commune', 'nompere', 'nommere',
            'groupesanguin', 'taille', 'poids', 'couleurcheveux', 'couleuryeux',
            'village', 'territoire', 'photo'
        ]
        widgets = {
            'idnn': forms.TextInput(attrs={'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'postnom': forms.TextInput(attrs={'class': 'form-control'}),
            'prenom': forms.TextInput(attrs={'class': 'form-control'}),
            'genre': forms.Select(attrs={'class': 'form-control'}),
            'profession': forms.TextInput(attrs={'class': 'form-control'}),
            'etatcivile': forms.Select(attrs={'class': 'form-control'}),
            'lieu_naissance': forms.TextInput(attrs={'class': 'form-control'}),
            'date_naissance': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'adresse': forms.TextInput(attrs={'class': 'form-control'}),
            'numeromaison': forms.TextInput(attrs={'class': 'form-control'}),
            'avenue_historique': forms.TextInput(attrs={'class': 'form-control'}),
            'province': forms.Select(attrs={'class': 'form-control', 'id': 'province'}),
            'ville': forms.Select(attrs={'class': 'form-control', 'id': 'ville'}),
            'commune': forms.Select(attrs={'class': 'form-control', 'id': 'commune'}),
            'nompere': forms.TextInput(attrs={'class': 'form-control'}),
            'nommere': forms.TextInput(attrs={'class': 'form-control'}),
            'groupesanguin': forms.Select(attrs={'class': 'form-control'}),
            'taille': forms.NumberInput(attrs={'class': 'form-control'}),
            'poids': forms.NumberInput(attrs={'class': 'form-control'}),
            'couleurcheveux': forms.TextInput(attrs={'class': 'form-control'}),
            'couleuryeux': forms.TextInput(attrs={'class': 'form-control'}),
            'village': forms.TextInput(attrs={'class': 'form-control'}),
            'territoire': forms.TextInput(attrs={'class': 'form-control'}),
            'photo': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        data = self.data or None
        instance = kwargs.get('instance', None)
        print("DEBUG INIT CIVILEINFOFORM: data=", self.data, "instance.province_id=", getattr(instance, 'province_id', None), "instance.ville_id=", getattr(instance, 'ville_id', None))
        
        # Cas création (POST) ou modification (instance)
        province_id = data.get('province') if data else None
        ville_id = data.get('ville') if data else None

        # Initialisation du champ ville
        if province_id:
            # Si une province est sélectionnée dans le formulaire
            self.fields['ville'].queryset = Ville.objects.filter(province_id=province_id)
        elif instance and instance.province_id:
            # Si on modifie un instance existant avec une province
            self.fields['ville'].queryset = Ville.objects.filter(province_id=instance.province_id)
        else:
            # Cas création initiale : afficher toutes les villes
            self.fields['ville'].queryset = Ville.objects.all().order_by('nom')

        # Initialisation du champ commune
        if ville_id:
            # Si une ville est sélectionnée dans le formulaire
            self.fields['commune'].queryset = Commune.objects.filter(ville_id=ville_id)
        elif instance and instance.ville_id:
            # Si on modifie un instance existant avec une ville
            self.fields['commune'].queryset = Commune.objects.filter(ville_id=instance.ville_id)
        else:
            # Cas création initiale : afficher toutes les communes
            self.fields['commune'].queryset = Commune.objects.all().order_by('nom')

    def clean(self):
        """
        Validation personnalisée pour s'assurer que les dépendances entre province, ville et commune sont respectées
        """
        cleaned_data = super().clean()
        province = cleaned_data.get('province')
        ville = cleaned_data.get('ville')
        commune = cleaned_data.get('commune')

        # Si une province est sélectionnée, vérifier que la ville appartient à cette province
        if province and ville:
            if ville.province != province:
                # Corriger le queryset de ville pour la validation
                self.fields['ville'].queryset = Ville.objects.filter(province=province)
                raise forms.ValidationError({
                    'ville': f"La ville sélectionnée n'appartient pas à la province '{province.nom}'. Veuillez sélectionner une ville de cette province."
                })

        # Si une ville est sélectionnée, vérifier que la commune appartient à cette ville
        if ville and commune:
            if commune.ville != ville:
                # Corriger le queryset de commune pour la validation
                self.fields['commune'].queryset = Commune.objects.filter(ville=ville)
                raise forms.ValidationError({
                    'commune': f"La commune sélectionnée n'appartient pas à la ville '{ville.nom}'. Veuillez sélectionner une commune de cette ville."
                })

        return cleaned_data

class CivileInfoModificationForm(CivileInfoForm):
    """Formulaire spécifique pour la modification avec IDNN en lecture seule"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Rendre l'IDNN en lecture seule uniquement pour la modification
        self.fields['idnn'].widget.attrs['readonly'] = 'readonly'

class DossierJudiciaireOPJForm(forms.ModelForm):
    class Meta:
        model = DossierJudiciaire
        fields = [
            'numerodossier', 'previsions', 'description',
            'plaignant', 'temoins', 'centre_police', 'preuve_upload',
            'date_arrestation', 'date_mandat_arret', 'date_confirmation'
        ]
        widgets = {
            'centre_police': forms.Select(attrs={'class': 'form-control'}),
            'preuve_upload': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        centre_police = cleaned_data.get('centre_police')
        if not centre_police:
            raise forms.ValidationError("Vous devez sélectionner un centre de police")
        return cleaned_data

class DossierJudiciaireSecretaireForm(forms.ModelForm):
    class Meta:
        model = DossierJudiciaire
        fields = [
            'numerodossier', 'previsions', 'description',
            'plaignant', 'temoins', 'parquet', 'preuve_upload',
            'date_arrestation', 'date_mandat_arret', 'date_confirmation'
        ]
        widgets = {
            'parquet': forms.Select(attrs={'class': 'form-control'}),
            'preuve_upload': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        parquet = cleaned_data.get('parquet')
        if not parquet:
            raise forms.ValidationError("Vous devez sélectionner un parquet")
        return cleaned_data

class FardeJudiciaireForm(forms.ModelForm):
    class Meta:
        model = FardeJudiciaire
        fields = ['numero_farde', 'type_infraction', 'date_ouverture', 'date_fermeture', 'type_farde']
        widgets = {
            'numero_farde': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Numéro de la farde'}),
            'type_infraction': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Type d\'infraction'}),
            'date_ouverture': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_fermeture': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'type_farde': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean_numero_farde(self):
        numero = self.cleaned_data.get('numero_farde')
        qs = FardeJudiciaire.objects.filter(numero_farde=numero)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if numero and qs.exists():
            raise ValidationError("Ce numéro de farde existe déjà.")
        return numero

    def save(self, commit=True):
        instance = super().save(commit=False)
        if commit:
            instance.save()
        return instance

class CasierJudiciaireForm(forms.ModelForm):
    class Meta:
        model = CasierJudiciaire
        fields = ['historique', 'personne']
        widgets = {
            'historique': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'personne': forms.Select(attrs={'class': 'form-control'})
        }
        labels = {
            'historique': 'Historique du casier',
            'personne': 'Personne concernée'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrer les personnes pour n'afficher que les suspects/présumés
        self.fields['personne'].queryset = Personne.objects.filter(role='presume')

class CasierJudiciaireCreationForm(forms.ModelForm):
    class Meta:
        model = CasierJudiciaire
        fields = ['historique']
        widgets = {
            'historique': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Renseignez l\'historique du casier ici...'}),
        }
        labels = {
            'historique': 'Historique du casier',
        }

class DossierJudiciaireCompletForm(forms.Form):
    # Informations civiles
    idnn = forms.CharField(
        max_length=20,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Numéro IDNN'})
    )
    nom = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom de famille'})
    )
    postnom = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Post-nom'})
    )
    prenom = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Prénom'})
    )
    genre = forms.ChoiceField(
        choices=[("M", "Masculin"), ("F", "Féminin")],
        required=True,
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    date_naissance = forms.DateField(
        required=True,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    lieu_naissance = forms.CharField(
        max_length=100,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Lieu de naissance'})
    )
    telephone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+243 XX XXX XXXX'})
    )
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'exemple@email.com'})
    )
    adresse = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Adresse complète'})
    )

    # Champs pour la sélection dynamique
    province = forms.ModelChoiceField(
        queryset=Province.objects.all().order_by('nom'),
        required=True,
        empty_label="Sélectionnez une province",
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'province'})
    )
    
    ville = forms.ModelChoiceField(
        queryset=Ville.objects.none(),
        required=True,
        empty_label="Sélectionnez une ville",
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'ville'})
    )
    
    commune = forms.ModelChoiceField(
        queryset=Commune.objects.none(),
        required=True,
        empty_label="Sélectionnez une commune",
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'commune'})
    )

    # Informations supplémentaires civiles
    nompere = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom du père'})
    )
    nommere = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom de la mère'})
    )
    village = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Village'})
    )
    territoire = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Territoire'})
    )
    profession = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Profession'})
    )
    etatcivile = forms.ChoiceField(
        choices=[("C", "Célibataire"), ("M", "Marié(e)"), ("D", "Divorcé(e)"), ("V", "Veuf(ve)")],
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    # Informations du dossier judiciaire
    numerodossier = forms.CharField(
        max_length=50,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Numéro du dossier'})
    )
    previsions = forms.CharField(
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Prévisions du dossier'})
    )
    description = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Description du dossier'})
    )
    plaignant = forms.CharField(
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom du plaignant'})
    )
    temoins = forms.CharField(
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Noms des témoins'})
    )
    centre_police = forms.ModelChoiceField(
        queryset=CentrePolice.objects.all(),
        required=True,
        empty_label="Sélectionnez un centre de police",
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    date_arrestation = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    date_mandat_arret = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )
    date_confirmation = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Si l'instance existe, charger les villes et communes correspondantes
        if 'instance' in kwargs and kwargs['instance']:
            instance = kwargs['instance']
            if instance.province:
                self.fields['ville'].queryset = Ville.objects.filter(province=instance.province)
                if instance.ville:
                    self.fields['commune'].queryset = Commune.objects.filter(ville=instance.ville)
            else:
                # Si pas de province, vider les querysets des villes et communes
                self.fields['ville'].queryset = Ville.objects.none()
                self.fields['commune'].queryset = Commune.objects.none()

    def clean(self):
        cleaned_data = super().clean()
        date_arrestation = cleaned_data.get('date_arrestation')
        date_mandat_arret = cleaned_data.get('date_mandat_arret')
        date_confirmation = cleaned_data.get('date_confirmation')
        ville = cleaned_data.get('ville')
        province = cleaned_data.get('province')
        commune = cleaned_data.get('commune')

        # Validation des dates
        if date_arrestation and date_mandat_arret and date_arrestation > date_mandat_arret:
            raise ValidationError("La date d'arrestation ne peut pas être après la date du mandat d'arrêt.")

        if date_mandat_arret and date_confirmation and date_mandat_arret > date_confirmation:
            raise ValidationError("La date du mandat d'arrêt ne peut pas être après la date de confirmation.")

        # Validation de la hiérarchie province-ville-commune
        if ville and province and ville.province != province:
            raise ValidationError("La ville sélectionnée n'appartient pas à la province choisie.")

        if commune and ville and commune.ville != ville:
            raise ValidationError("La commune sélectionnée n'appartient pas à la ville choisie.")

        return cleaned_data

class RechercheDossierForm(forms.Form):
    numero_dossier = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Numéro du dossier'
        })
    )
    date_creation = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    nom_civil = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Nom du civil'
        })
    )

class TransmettreDossierParquetForm(forms.Form):
    parquet = forms.ModelChoiceField(
        queryset=Parquet.objects.all(),
        label="Choisir le parquet destinataire",
        widget=forms.Select(attrs={'class': 'form-control'})
    )

class PreuveFardeForm(forms.ModelForm):
    class Meta:
        model = PreuveFarde
        fields = ['fichier', 'description']
        widgets = {
            'fichier': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Description détaillée de la preuve (optionnelle)...'}),
        }

class PeineForm(forms.ModelForm):
    type_peine = forms.ChoiceField(choices=Peine.TYPE_PEINE_CHOICES, required=False, widget=forms.Select(attrs={'class': 'form-control'}))
    class Meta:
        model = Peine
        fields = ['juge', 'date_decision', 'type_peine', 'duree', 'notes']
        widgets = {
            'juge': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nom du juge'}),
            'date_decision': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'duree': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Durée en jours (si applicable)'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Observations éventuelles'}),
        }
        labels = {
            'juge': 'Nom du juge',
            'date_decision': 'Date de la décision',
            'type_peine': 'Type de peine',
            'duree': 'Durée (jours)',
            'notes': 'Notes',
        }