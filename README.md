# Wiki

🚧 Projet en construction

Ce projet est actuellement en cours de développement.
De nouvelles fonctionnalités, améliorations et mises à jour arriveront prochainement.

Merci de votre patience !
## Structure du projet

```
├── .github/workflows/     # CI : build Docker et tests
├── src/
│   ├── api/               # FastAPI
│   ├── db/                # Connexion et tables PostgreSQL
│   └── ui/                # Streamlit (accueil + écrans)
├── test/                  # Tests API, base de données et UI
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml         # Dépendances (uv) et configuration Ruff
```

## 🚀 **Installation et Exécution**


1. **Construire les images Docker et lancer les containeurs :**  
   ```bash
   docker-compose up -d
   ```
   
| Service | URL |
|---------|-----|
| API (Swagger) | http://localhost:8000/docs |
| Interface Streamlit | http://localhost:8501 |

## Historique des pages

Chaque changement du contenu d'une page crée une version. Le bouton
« Historique » d'une page permet de voir les modifications et de restaurer une
version. Le titre et les thèmes ne sont pas versionnés.

## Vues des pages

Chaque ouverture d'une page dans l'interface ajoute une ligne datée dans la table
`page_view`. Le nombre de vues et la date de la dernière sont affichés dans la liste.

### Qualité de code (développeurs)

```bash
uv run pre-commit install
uv run pre-commit run --all-files
```

## Licence

Voir le fichier [LICENSE](LICENSE).