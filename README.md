# BuildTrack Pro — Corrections appliquées

## Bugs corrigés

### 1. Erreur à la connexion (bug critique)
**Cause :** Conflit de blueprints Flask.
Les fichiers `routes/members.py`, `routes/documents.py`, `routes/chat.py`, `routes/reports.py` et `routes/admin.py` 
réimportaient les blueprints depuis `routes/__init__.py`, et `app.py` essayait de les réimporter une deuxième fois 
avec `from routes.documents import documents_bp` etc. — ce qui causait une erreur de blueprint dupliqué au démarrage.

**Correction dans `app.py` :** 
```python
# Avant (bug) :
from routes.documents import documents_bp  # -> cherche un blueprint dans le fichier stub

# Après (corrigé) :
from routes import documents_bp  # -> importe directement depuis routes/__init__.py
```

### 2. Tableau de bord — isolation par utilisateur
**Comportement attendu :**
- Chaque utilisateur ne voit QUE ses propres projets (ceux qu'il a créés, managés ou dont il est membre)
- Un nouvel utilisateur voit des stats à zéro et un message d'accueil
- Les comptes démo (admin@chantier.cm, jean.mbarga@chantier.cm, etc.) n'apparaissent pas chez les vrais utilisateurs

**Statut :** La logique dans `routes/dashboard.py` filtrait déjà correctement par `current_user.id`.
Le problème venait uniquement du bug de connexion ci-dessus.

### 3. Page d'accueil vide améliorée
Pour un nouvel utilisateur sans projet, au lieu d'un simple message vide, on affiche :
- Un message de bienvenue personnalisé avec le prénom
- Un bouton "Créer mon premier projet" bien visible
- 3 encadrés présentant les fonctionnalités clés (équipe, documents, statistiques)

## Comptes de démonstration (pour tests uniquement)
| Email | Mot de passe | Rôle |
|-------|-------------|------|
| admin@chantier.cm | Admin2024! | Administrateur |
| jean.mbarga@chantier.cm | Demo2024! | Ingénieur |
| marie.essomba@chantier.cm | Demo2024! | Architecte |
| paul.nkemdirim@chantier.cm | Demo2024! | Chef de chantier |
| sophie.atangana@chantier.cm | Demo2024! | Client |

Ces comptes n'ont pas de projets associés par défaut — chaque vrai utilisateur voit uniquement ses propres données.

## Lancement
```bash
pip install flask flask-sqlalchemy flask-login werkzeug
python app.py
# Ouvrir http://localhost:5000
```
