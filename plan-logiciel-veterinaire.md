# Plan de développement — Logiciel de gestion de vente de produits vétérinaires

> Document de cadrage destiné à être fourni à un assistant de code (Claude Code) pour guider l'implémentation.
> Cible prioritaire : **application web**. Une application mobile suivra en phase ultérieure, une fois le web validé par le client.

---

## 1. Contexte & objectifs

Le client exploite un commerce de produits vétérinaires (médicaments, vaccins, vermifuges, aliments/compléments, matériel). Il vend à une clientèle mixte : particuliers (éleveurs, propriétaires d'animaux) et professionnels (vétérinaires, revendeurs). Le logiciel doit lui permettre de :

- gérer les **entrées et sorties de stock** de manière fiable ;
- **générer un reçu** pour chaque achat client ;
- suivre son activité (ventes, stock, alertes) depuis un tableau de bord clair.

Objectif de conception : un outil **rapide, fiable et agréable à utiliser au quotidien**, adapté à un usage intensif en point de vente, avec une interface soignée et fluide.

### Décisions de cadrage déjà arrêtées

| Sujet | Décision |
|---|---|
| Prix | **Prix unique** pour tous les clients (pas de tarif gros/détail) |
| Vente à crédit | **Non** — chaque vente est réglée immédiatement |
| Paiement | **Espèces** au lancement ; module de paiement conçu comme extensible (mobile money Orange/Moov plus tard) |
| Clientèle | Mixte (particuliers + pros) — la distinction est **informative** sur la fiche client, sans impact tarifaire |
| Plateforme | **Web d'abord**, mobile ensuite |

---

## 2. Périmètre fonctionnel

Six modules. Chaque fonctionnalité ci-dessous est un besoin réel, priorisé plus loin dans la roadmap (section 8).

### Module 1 — Produits & stock (le cœur)

- **Catalogue produits** : nom, description, catégorie, espèce cible (bovins, volailles, ovins/caprins, animaux de compagnie, autre), unité de vente, prix de vente, code/référence.
- **Catégories** de produits (CRUD).
- **Réception de stock (entrées)** : chaque approvisionnement crée un ou plusieurs **lots** rattachés à un fournisseur, avec numéro de lot, date de péremption, quantité reçue, prix d'achat unitaire et date de réception.
- **Sorties de stock** : automatiques à chaque vente ; possibilité de sorties manuelles justifiées (casse, péremption, ajustement d'inventaire) avec motif.
- **Suivi de péremption** : chaque lot porte sa date de péremption. Le système signale les produits **périmés** et **proches de la péremption** (seuil configurable, ex. 30/60 jours).
- **Alertes de stock bas** : seuil minimum par produit ; alerte quand le stock total descend en dessous.
- **Traçabilité par lot** : à tout moment on sait de quel(s) lot(s) provient une vente (utile en cas de rappel produit).

> **Règle métier importante — déstockage FEFO** (*First Expired, First Out*) : à la vente, le stock est déduit en priorité du lot dont la date de péremption est la plus proche. Cela minimise les pertes.

### Module 2 — Ventes & caisse (le cœur)

- **Écran de vente** rapide : recherche produit (nom/code), ajout au panier, ajustement des quantités, calcul automatique du total.
- **Contrôle de stock** en temps réel (impossible de vendre plus que le stock disponible).
- **Paiement** : espèces au lancement, via un module « méthode de paiement » extensible.
- **Génération du reçu** (PDF imprimable + format ticket) avec numéro unique, date, liste des articles, quantités, prix unitaires, total, et informations du commerce.
- **Historique des ventes** consultable et filtrable (par date, par client, par vendeur).
- **Retours / annulations** avec réintégration du stock dans le bon lot et traçabilité de l'opération.

### Module 3 — Clients

- **Fiches clients** : nom, type (particulier / professionnel), téléphone, remarques. Type purement informatif.
- **Historique d'achats** par client.
- Vente possible **sans client identifié** (client de passage).
- *Pas de gestion de crédit/dette.*

### Module 4 — Fournisseurs

- **Fiches fournisseurs** : nom, contact, remarques.
- **Historique des approvisionnements** (lots reçus) par fournisseur.

### Module 5 — Tableau de bord & rapports

- **Tableau de bord** : ventes du jour, chiffre d'affaires (jour/semaine/mois), nombre de ventes, alertes actives (stock bas + péremption).
- **Rapports** : produits les plus vendus, valeur du stock (au prix d'achat et de vente), produits périmés / à périmer, ventes sur une période donnée.
- Export **CSV/PDF** des rapports.

### Module 6 — Utilisateurs & sécurité

- **Rôles** : *Administrateur/Propriétaire* (accès total, gestion produits, rapports, utilisateurs) et *Vendeur* (ventes, consultation stock, ses propres ventes).
- **Authentification** (connexion sécurisée).
- **Journal d'activité** : trace horodatée des actions sensibles (création/modification produit, entrée de stock, annulation de vente, etc.) avec l'utilisateur associé.

---

## 3. Modèle de données (entités principales)

```
Utilisateur      (id, nom, email, mot_de_passe_hash, rôle, actif, date_création)
Catégorie        (id, nom, description)
Produit          (id, nom, description, catégorie→, espèce_cible, unité,
                  prix_vente, seuil_stock_bas, actif)
Fournisseur      (id, nom, contact, remarques)
Lot              (id, produit→, fournisseur→, numéro_lot, date_péremption,
                  prix_achat, quantité_initiale, quantité_restante, date_réception)
MouvementStock   (id, lot→, type[ENTREE|SORTIE|AJUSTEMENT], quantité, motif,
                  utilisateur→, date, référence_vente?)
Client           (id, nom, type[PARTICULIER|PROFESSIONNEL], téléphone, remarques)
Vente            (id, numéro, client→ (nullable), utilisateur→, date,
                  total, méthode_paiement, statut[VALIDÉE|ANNULÉE])
LigneVente       (id, vente→, produit→, lot→, quantité, prix_unitaire, sous_total)
Reçu             (id, vente→, numéro, chemin_pdf, date_génération)
JournalActivité  (id, utilisateur→, action, entité, entité_id, détails, date)
```

Notes de conception :
- Le **stock d'un produit** = somme des `quantité_restante` de ses lots. On ne stocke pas un compteur global redondant : le stock est toujours dérivé des lots (source de vérité unique).
- Chaque `LigneVente` référence le **lot précis** décrémenté (traçabilité + FEFO).
- Toute variation de stock passe par un `MouvementStock` (auditabilité complète).

---

## 4. Stack technique

Stack choisie pour être **bien documentée, productive en solo, excellente pour une UI soignée et animée**, et réutilisable pour le mobile.

### Frontend web
- **React + TypeScript** (typage = moins de bugs, meilleure autocomplétion pour l'assistant de code).
- **Vite** comme outil de build (rapide, simple ; pas besoin de SSR pour un outil derrière connexion).
- **Tailwind CSS** pour le style + **shadcn/ui** comme base de composants accessibles à personnaliser.
- **Motion** (anciennement Framer Motion) pour le motion design.
- **TanStack Query** pour la gestion des données serveur (cache, revalidation, états de chargement).
- **React Router** pour la navigation.
- **PWA** (installable, met en cache le shell de l'app) — utile en contexte de connexion instable.

### Backend
- **Django + Django REST Framework** (Python) : mature, sécurisé, idéal pour un domaine CRUD riche, admin intégré pour le dépannage.
- **PostgreSQL** comme base de données.
- **Authentification par JWT** (djangorestframework-simplejwt).
- **Génération de reçus PDF** : **WeasyPrint** (HTML/CSS → PDF) pour des reçus stylés à partir d'un template ; prévoir un gabarit **ticket 80mm** pour impression thermique en plus du format A5/A4.

### Outils & qualité
- Gestion des versions : **Git**.
- Variables d'environnement pour la config (jamais de secrets en dur).
- Linting/formatage : ESLint + Prettier (front), Black + Ruff (back).
- Tests : pytest (back) sur les règles métier critiques (FEFO, contrôle de stock, annulation).

### Mobile (phase future)
- **Flutter** consommant la **même API REST** Django. Le travail backend est ainsi entièrement réutilisé.

---

## 5. Architecture

```
┌────────────────────────────┐        ┌──────────────────────────┐
│   Frontend web (React/TS)  │        │   Mobile Flutter (futur) │
│   Vite · Tailwind · Motion │        └────────────┬─────────────┘
└──────────────┬─────────────┘                     │
               │  HTTPS / JSON (REST)               │
               └───────────────┬───────────────────┘
                               ▼
                 ┌───────────────────────────┐
                 │   API REST (Django + DRF) │
                 │   Auth JWT · règles métier│
                 │   Génération PDF          │
                 └─────────────┬─────────────┘
                               ▼
                 ┌───────────────────────────┐
                 │        PostgreSQL         │
                 └───────────────────────────┘
```

Principes :
- **Séparation claire** front/back via une API REST versionnée (`/api/v1/...`).
- **Logique métier côté serveur** (FEFO, contrôle de stock, totaux, numérotation des ventes/reçus) : jamais faire confiance au client pour ces calculs.
- Découpage back en apps Django cohérentes : `authentification`, `catalogue`, `stock`, `ventes`, `clients`, `rapports`.

---

## 6. Direction design & motion

Objectif : une interface **soignée, lisible et fluide**, qui reste **rapide** (un outil de caisse est utilisé des dizaines de fois par jour — le motion doit servir l'usage, jamais le ralentir).

### Identité visuelle
Ancrer le design dans l'univers du sujet : santé animale, soin, précision, contexte sahélien. On évite les rendus « génériques ».

- **Palette** (indicative, à affiner) :
  - `--vert-profond: #1F6F5C` — couleur primaire (santé, vivant, la terre / l'élevage)
  - `--surface: #FAFAF7` — fond clair et chaud, reposant
  - `--ambre: #E0A100` — accent secondaire (touche sahélienne), à utiliser avec parcimonie
  - `--rouge-alerte: #D64545` — périmé / rupture
  - `--ambre-alerte: #E8A33D` — proche péremption / stock bas
  - `--encre: #1A2420` — texte principal
- **Typographie à 3 rôles** :
  - un **display** au caractère affirmé pour titres/en-têtes (avec retenue),
  - un **sans lisible** pour le corps et l'interface,
  - une **police à chiffres tabulaires** (mono ou sans à figures tabulaires) pour **prix, quantités, numéros de lot** — choix ancré dans le sujet : dans un outil de données, l'alignement des chiffres se lit d'un coup d'œil.
- Cartes à coins arrondis, ombres discrètes, espacements généreux et cohérents.

### Navigation
- **Layout desktop** : barre latérale de navigation (Tableau de bord · Vente · Stock · Clients · Fournisseurs · Rapports) + contenu principal.
- **Écran de vente** pensé pour la vitesse : recherche au clavier, ajout rapide, total toujours visible.
- Transitions **fluides et courtes** entre les sections.

### Motion design (avec Motion / Framer Motion)
Le mouvement doit **donner du feedback et guider**, pas décorer. Durées courtes (≈ 150–250 ms).

- **Transitions de page/route** douces (fondu + léger glissement).
- **Apparition en cascade (stagger)** des lignes de listes et cartes au chargement.
- **Micro-interactions** : retour visuel au clic des boutons, animation « ajout au panier ».
- **Toasts animés** pour confirmer une vente, une entrée de stock, une erreur.
- **Skeletons** (états de chargement) plutôt que des spinners bruts.
- **Alertes animées** discrètes sur les compteurs de stock bas / péremption.
- **Moment signature** : une animation soignée à la **validation d'une vente** (confirmation + reçu généré) — le seul endroit où l'on se permet un effet un peu plus marqué.
- Respecter **`prefers-reduced-motion`** : désactiver/atténuer les animations pour les utilisateurs concernés.

Règle d'or : **un seul** moment « spectaculaire » (la validation de vente) ; tout le reste reste sobre et rapide.

---

## 7. Découpage en phases de développement

Chaque phase est livrable et testable indépendamment. On ne commence pas les ventes tant que le stock n'existe pas.

### Phase 0 — Fondations
- Initialisation des dépôts (front + back), configuration environnements.
- Base de données PostgreSQL, modèles de base, migrations.
- Authentification JWT + gestion des rôles (Admin / Vendeur).
- Squelette de l'interface : layout, navigation, **design system de base** (palette, typo, composants shadcn/ui personnalisés, configuration Motion).

### Phase 1 — Produits & stock
- CRUD catégories, produits, fournisseurs.
- Réception de stock → création de lots (numéro, péremption, prix d'achat, quantité).
- Consultation du stock (dérivé des lots) + mouvements de stock.
- Alertes stock bas et péremption.

### Phase 2 — Ventes & caisse
- Écran de vente + panier + contrôle de stock temps réel.
- Déstockage **FEFO** + création des mouvements et lignes de vente.
- Paiement espèces (module extensible).
- **Génération du reçu PDF** (formats ticket + A5) et numérotation des ventes.
- Historique des ventes ; retours/annulations avec réintégration de stock.

### Phase 3 — Clients
- Fiches clients (particulier/professionnel), rattachement optionnel aux ventes, historique d'achats.

### Phase 4 — Tableau de bord & rapports
- Tableau de bord (CA, ventes du jour, alertes).
- Rapports (top produits, valeur de stock, périmés, ventes par période) + exports CSV/PDF.

### Phase 5 — Finition & expérience
- Motion design complet, transitions, moment signature.
- Responsive, accessibilité (focus clavier, contrastes), `prefers-reduced-motion`.
- PWA (installable, mise en cache du shell).
- Journal d'activité complet, optimisations, tests des règles métier.

### Phase 6 — Extensions (après validation du web)
- Intégration **mobile money** (Orange Money / Moov) dans le module de paiement.
- **Application mobile Flutter** sur la même API.
- (Optionnel) file d'attente hors-ligne des ventes avec synchronisation, si le besoin se confirme.

---

## 8. Considérations transverses

- **Sécurité** : mots de passe hachés, JWT, permissions par rôle côté API (un vendeur ne voit pas les rapports financiers globaux ni la gestion des utilisateurs), validation stricte des entrées.
- **Intégrité du stock** : toute opération de stock est atomique (transactions base de données) pour éviter les incohérences en cas de ventes simultanées.
- **Extensibilité paiement** : modéliser `méthode_paiement` comme une valeur/type dès le départ, pour brancher le mobile money sans refonte.
- **Connexion instable** (contexte local) : PWA + états de chargement soignés en Phase 5 ; synchro hors-ligne repoussée en Phase 6 pour ne pas alourdir le socle.
- **Sauvegarde** : prévoir une stratégie de sauvegarde de la base PostgreSQL (les données de stock/ventes sont critiques pour le client).
- **Localisation** : interface en français ; formats de date, monnaie (FCFA) et reçus adaptés au contexte.

---

## 9. Notes pour l'assistant de code (Claude Code)

- Développer **phase par phase**, dans l'ordre ci-dessus ; valider chaque phase avant la suivante.
- **Backend d'abord** pour chaque fonctionnalité (modèles → API → tests des règles métier), puis le frontend qui consomme l'API.
- Écrire des **tests** pour les règles critiques : déstockage FEFO, refus de vente si stock insuffisant, annulation avec réintégration correcte, calcul des totaux, numérotation unique des ventes/reçus.
- Ne jamais mettre de secret en dur : tout en variables d'environnement.
- Respecter la direction design de la section 6 ; garder le motion **court et utile**.
- Commits atomiques et messages clairs pour faciliter le suivi.
