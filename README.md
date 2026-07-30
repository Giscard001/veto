# Veto — gestion de vente de produits vétérinaires

Logiciel de gestion de stock et de caisse pour un commerce de produits vétérinaires.
Le cadrage fonctionnel complet est dans [plan-logiciel-veterinaire.md](plan-logiciel-veterinaire.md).

## Structure

```
backend/    API REST Django + DRF (source de vérité métier)
frontend/   Application web React + TypeScript + Vite
```

## Stack

| Couche | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, Tailwind CSS, shadcn/ui, Motion, TanStack Query, React Router |
| Backend | Django 6, Django REST Framework, JWT (simplejwt) |
| Base de données | PostgreSQL (Supabase) |
| Reçus PDF | Playwright / Chromium (HTML/CSS → PDF) |

## Démarrage

### Backend

```bash
cd backend
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
cp .env.example .env    # puis renseigner les valeurs réelles
python manage.py migrate
python manage.py runserver
```

L'API écoute sur `http://localhost:8000`, préfixe `/api/v1/`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

L'interface écoute sur `http://localhost:5173`.

## Règles d'architecture

- **Toute la logique métier est côté serveur** : FEFO, contrôle de stock, totaux, numérotation. Le client n'est jamais une source de vérité.
- **Le stock d'un produit est dérivé de ses lots** (`SUM(quantite_restante)`), jamais stocké dans un compteur séparé.
- **Toute variation de stock crée un `MouvementStock`** — l'historique doit rester complet et auditable.
- **Django possède le schéma.** Les migrations Django sont la seule voie de modification de la base ; ne jamais altérer le schéma directement depuis le dashboard ou le MCP Supabase, sous peine de divergence avec l'état des migrations.
- **Aucun secret dans le dépôt.** Tout passe par des variables d'environnement.

## Accès à la base Supabase

Supabase expose par défaut le schéma `public` à son API REST (PostgREST) via les
rôles `anon` et `authenticated`, joignables avec la clé publishable — une clé
destinée à être publique. Cette application n'utilise pas PostgREST : Django est
son unique client et se connecte avec le rôle `postgres`.

Ces droits ont donc été révoqués, y compris pour les tables créées par les
migrations futures ([`backend/scripts/verrouiller_supabase.sql`](backend/scripts/verrouiller_supabase.sql)).
Sans cela, le catalogue, les prix d'achat, les marges et l'historique des ventes
seraient lisibles et modifiables en contournant les permissions par rôle — et une
écriture directe casserait l'invariant d'auditabilité, puisqu'elle n'émettrait
aucun `MouvementStock`.

À rejouer uniquement si le projet Supabase est recréé.

## Conventions

- Interface, libellés et messages d'erreur en **français**. Monnaie : **FCFA**.
- Le code (noms de variables, fonctions, classes) est en français lui aussi, pour rester aligné avec le vocabulaire métier du plan.
- Lint/format : Ruff + Black (backend), ESLint + Prettier (frontend).
