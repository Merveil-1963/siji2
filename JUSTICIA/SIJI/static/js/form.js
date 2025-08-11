function toggleRoleFields() {
    // Cacher tous les champs de rôle
    document.querySelectorAll('.role-field').forEach(field => {
        field.style.display = 'none';
    });
    
    // Cacher le champ type_civil
    document.querySelector('.type-civil-field').style.display = 'none';
    
    // Récupérer la catégorie sélectionnée
    const categorie = document.querySelector('select[name="categorie"]').value;
    console.log('Catégorie sélectionnée:', categorie);
    
    // Afficher les champs correspondants
    if (categorie === 'parquet') {
        console.log('Affichage des champs Parquet');
        document.querySelector('.parquet-field').style.display = 'block';
    } else if (categorie === 'tribunal') {
        console.log('Affichage des champs Tribunal');
        document.querySelector('.tribunal-field').style.display = 'block';
    } else if (categorie === 'civile') {
        console.log('Affichage des champs Civile');
        document.querySelector('.civile-field').style.display = 'block';
    } else if (categorie === 'militaire') {
        console.log('Affichage des champs Militaire');
        document.querySelector('.militaire-field').style.display = 'block';
    }
}

// Exécuter au chargement de la page
document.addEventListener('DOMContentLoaded', function() {
    console.log('Page chargée, initialisation des champs');
    toggleRoleFields();
    
    // Ajouter un écouteur d'événement sur le champ catégorie
    const categorieSelect = document.querySelector('select[name="categorie"]');
    if (categorieSelect) {
        categorieSelect.addEventListener('change', function() {
            console.log('Changement de catégorie détecté');
            toggleRoleFields();
        });
    }
}); 