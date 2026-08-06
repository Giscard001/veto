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
| Backend | Django 6, Django REST Framework |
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

### Reçus PDF

Les reçus sont rendus par Chromium, piloté par Playwright. Après
`pip install -r requirements.txt`, télécharger le navigateur une fois :

```bash
python -m playwright install chromium
```

Les coordonnées imprimées sur les reçus se règlent dans `.env`
(`COMMERCE_NOM`, `COMMERCE_ADRESSE`, `COMMERCE_TELEPHONE`, `COMMERCE_MENTION`).
Laissées vides, l'en-tête du reçu sort vide : aucune valeur par défaut n'est
inventée sur un document remis à un client.

## Règles d'architecture

- **Toute la logique métier est côté serveur** : FEFO, contrôle de stock, totaux, numérotation. Le client n'est jamais une source de vérité.
- **Le stock d'un produit est dérivé de ses lots** (`SUM(quantite_restante)`), jamais stocké dans un compteur séparé.
- **Toute variation de stock crée un `MouvementStock`** — l'historique doit rester complet et auditable.
- **Une vente validée ne se modifie pas.** C'est un document comptable : corriger une erreur passe par l'annulation, qui réintègre chaque quantité dans le lot exact d'où elle venait et laisse une trace datée.
- **Le prix est unique pour tous.** Le type de client (particulier / professionnel) est une information de contact ; il n'entre dans aucun calcul de montant. Il n'y a pas non plus de vente à crédit, donc aucun solde ni encours n'est suivi.
- **Django possède le schéma.** Les migrations Django sont la seule voie de modification de la base ; ne jamais altérer le schéma directement depuis le dashboard ou le MCP Supabase, sous peine de divergence avec l'état des migrations.
- **Aucun secret dans le dépôt.** Tout passe par des variables d'environnement.

## Accès à l'application

**Un seul mot de passe protège tout le site.** Il n'y a ni comptes, ni
inscription, ni rôles : l'outil sert un commerce tenu par une personne. Le mot
de passe est celui posé dans `ACCES_MOT_DE_PASSE` côté serveur.

Le déroulé : l'écran d'entrée l'échange une fois contre un jeton signé
(`django.core.signing`), conservé par le navigateur et envoyé en en-tête
`Authorization: Bearer …` sur chaque appel. Le jeton expire au bout de
`ACCES_DUREE_SESSION_SECONDES` (12 h par défaut), après quoi le mot de passe est
redemandé. Changer le mot de passe invalide les jetons en circulation.

Toutes les routes de l'API l'exigent, sauf `POST /api/v1/acces/` — celle qui le
délivre — et `/sante/`, qui ne renvoie qu'un `{"statut": "ok"}`.

Le mot de passe ne protège pas *des* utilisateurs les uns des autres : qui
l'a peut tout faire, y compris annuler des ventes. Ce que l'application
authentifie, c'est le commerce, pas une personne. Un compte « opérateur »
unique subsiste en base, auquel les ventes, les mouvements de stock et le
journal d'activité sont rattachés.

L'admin Django (`/admin/`) conserve, lui, son authentification propre.

## Déploiement

Le frontend part sur **Vercel**, l'API sur **Render**, la base reste sur
**Supabase**. Les deux fichiers de configuration sont versionnés :
[`render.yaml`](render.yaml) et [`frontend/vercel.json`](frontend/vercel.json).

### API — Render

Le service tourne en **Docker**, pas dans l'environnement Python natif de
Render : la génération des reçus lance un vrai Chromium, qui réclame une
trentaine de bibliothèques système. Les installer demanderait `apt`, donc des
droits que l'environnement natif n'accorde pas. L'image officielle Playwright
([`backend/Dockerfile`](backend/Dockerfile)) les porte déjà.

Sa version doit rester alignée sur celle de `playwright` dans
`requirements.txt` — Playwright refuse de démarrer un navigateur qu'il n'a pas
installé lui-même. Mettre l'un à jour, c'est mettre l'autre à jour.

1. *New* → *Blueprint*, pointer sur le dépôt : Render lit `render.yaml`.
2. Renseigner les variables marquées `sync: false` — elles ne sont pas dans le
   dépôt : `ACCES_MOT_DE_PASSE`, `DATABASE_URL` (transaction pooler Supabase,
   port 6543), `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, et les quatre
   `COMMERCE_*` imprimées sur les reçus.
3. `ALLOWED_HOSTS` reçoit le domaine Render (`veto-api.onrender.com`, sans
   protocole) ; `CORS_ALLOWED_ORIGINS` reçoit le domaine Vercel **avec**
   protocole (`https://veto.vercel.app`).

Les migrations sont jouées au démarrage du conteneur : l'offre gratuite n'a pas
d'étape de pré-déploiement, et l'application tourne en un seul exemplaire.

### Interface — Vercel

*Root Directory* = `frontend`. Une seule variable d'environnement :
`VITE_API_URL` = l'adresse du service Render, **sans** `/api/v1` — le client
HTTP l'ajoute. Sans elle, l'application interrogerait Vercel au lieu de l'API.

`vercel.json` réécrit toutes les routes vers `index.html` : sans cela, ouvrir
directement `/stock` renverrait un 404 de Vercel, puisque le routage vit dans
le navigateur. Les fichiers réellement présents (les `assets/`, `sw.js`) sont
servis avant la réécriture.

### Ce qu'il faut savoir de l'offre gratuite

- **Render endort le service au bout de 15 min sans requête.** Le premier appel
  qui le réveille prend une cinquantaine de secondes ; l'écran d'accès semble
  alors bloqué. Le plan payant supprime cette mise en veille.
- **Supabase met le projet en pause après une semaine sans activité.** Il faut
  le réactiver depuis le tableau de bord.
- **Le disque de Render est éphémère** : tout fichier écrit disparaît à chaque
  redéploiement. Les PDF de reçus sont donc regénérés à la demande quand le
  fichier a disparu mais que la ligne existe encore en base. Conséquence
  assumée : un reçu réimprimé après un changement de gabarit ou de coordonnées
  ne sera pas l'exact jumeau de celui remis au client. Passer les médias sur un
  stockage objet (Supabase Storage, S3) lèverait la réserve.
- **512 Mo de mémoire.** D'où un seul worker gunicorn : Chromium occupe déjà
  200 à 300 Mo pendant la génération d'un reçu.
- **Région** : `frankfurt`, parce que la base Supabase est en Irlande. Un
  serveur américain ajouterait un aller-retour transatlantique à chaque requête.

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

### Choix du pooler

Le projet utilise le **transaction pooler** (port `6543`), avec
`POOLER_TRANSACTION=True` et `CONN_MAX_AGE=60`.

Le session pooler (port `5432`) plafonne à 15 clients sur l'offre gratuite :
avec des connexions persistantes et les quelques requêtes qu'un seul écran lance
en parallèle, il sature et l'API répond `500 max clients reached`. Le transaction
pooler accepte beaucoup plus de clients et autorise les connexions persistantes ;
en contrepartie il ne conserve aucun état de session, d'où la désactivation des
prepared statements et des curseurs serveur.

Les transactions et les verrous `SELECT ... FOR UPDATE` du déstockage FEFO
fonctionnent normalement dans ce mode : ils vivent à l'intérieur d'une
transaction, qui est justement l'unité de regroupement du pooler. Les 35 tests
des règles de stock passent contre cette configuration.

### Latence en développement

La base est distante (Irlande). Chaque requête SQL coûte ~130 ms d'aller-retour,
donc un appel d'API qui fait trois requêtes tourne autour de 400 ms. C'est le
plancher tant que l'application et la base ne sont pas dans la même région.

Le proxy de développement Vite est configuré avec `keepAlive` et vise
`127.0.0.1` plutôt que `localhost`. Sans cela, chaque appel ouvrait une nouvelle
connexion TCP vers Django, qui crée un thread par connexion et donc une
connexion base neuve à chaque fois : ~1 450 ms par appel au lieu de ~400 ms.

## Conventions

- Interface, libellés et messages d'erreur en **français**. Monnaie : **FCFA**.
- Le code (noms de variables, fonctions, classes) est en français lui aussi, pour rester aligné avec le vocabulaire métier du plan.
- Lint/format : Ruff + Black (backend), ESLint + Prettier (frontend).
