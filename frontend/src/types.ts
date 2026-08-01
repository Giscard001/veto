/** Types partagés, alignés sur les serializers de l'API. */

export type Role = 'ADMIN' | 'VENDEUR'

export interface Utilisateur {
  id: number
  nom: string
  email: string
  role: Role
  role_libelle: string
  is_active: boolean
  date_creation: string
}

export interface ReponseConnexion {
  access: string
  refresh: string
  utilisateur: Utilisateur
}

/** Enveloppe de pagination de DRF (PageNumberPagination). */
export interface Page<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

// ---------------------------------------------------------------------------
// Catalogue
// ---------------------------------------------------------------------------

export type EspeceCible = 'BOVINS' | 'VOLAILLES' | 'OVINS_CAPRINS' | 'COMPAGNIE' | 'AUTRE'

export type UniteVente =
  'UNITE' | 'FLACON' | 'BOITE' | 'SACHET' | 'DOSE' | 'KG' | 'LITRE' | 'SAC'

export interface Categorie {
  id: number
  nom: string
  description: string
  nombre_produits: number
}

export interface Produit {
  id: number
  reference: string
  nom: string
  description: string
  categorie: number
  categorie_nom: string
  espece_cible: EspeceCible
  espece_cible_libelle: string
  unite: UniteVente
  unite_libelle: string
  /** Montants et quantités arrivent en chaînes : DRF sérialise les décimaux
   *  ainsi pour ne pas perdre de précision en passant par un float JS. */
  prix_vente: string
  seuil_stock_bas: string
  actif: boolean
  /** Dérivé des lots à chaque requête, jamais stocké. */
  stock: string
  stock_bas: boolean
}

// ---------------------------------------------------------------------------
// Stock
// ---------------------------------------------------------------------------

export interface Fournisseur {
  id: number
  nom: string
  contact: string
  remarques: string
  actif: boolean
  nombre_lots: number
}

export interface Lot {
  id: number
  produit: number
  produit_nom: string
  produit_reference: string
  fournisseur: number
  fournisseur_nom: string
  numero_lot: string
  date_peremption: string
  prix_achat: string
  quantite_initiale: string
  quantite_restante: string
  date_reception: string
  est_perime: boolean
  jours_avant_peremption: number
}

export type TypeMouvement = 'ENTREE' | 'SORTIE' | 'AJUSTEMENT'

export type MotifMouvement =
  'RECEPTION' | 'VENTE' | 'CASSE' | 'PEREMPTION' | 'INVENTAIRE' | 'RETOUR' | 'AUTRE'

/**
 * Motifs saisissables à la main. VENTE vient de la caisse, qui applique le
 * FEFO ; RECEPTION qualifie une entrée. Ni l'un ni l'autre n'est une sortie
 * manuelle, et l'API les refuse à cet endroit.
 */
export type MotifSortieManuelle = Exclude<MotifMouvement, 'VENTE' | 'RECEPTION'>

export interface MouvementStock {
  id: number
  lot: number
  numero_lot: string
  produit_nom: string
  type: TypeMouvement
  type_libelle: string
  quantite: string
  motif: MotifMouvement
  motif_libelle: string
  commentaire: string
  utilisateur: number
  utilisateur_nom: string
  date: string
}

export interface ReceptionLot {
  produit: number
  fournisseur: number
  numero_lot: string
  date_peremption: string
  prix_achat: string
  quantite: string
  commentaire?: string
}

// ---------------------------------------------------------------------------
// Clients
// ---------------------------------------------------------------------------

export type TypeClient = 'PARTICULIER' | 'PROFESSIONNEL'

export interface Client {
  id: number
  nom: string
  /** Purement informatif : sans effet sur les prix. */
  type: TypeClient
  type_libelle: string
  telephone: string
  remarques: string
  actif: boolean
  date_creation: string
  nombre_achats: number
  /** `null` quand le client n'a encore rien acheté. */
  total_achats: string | null
  dernier_achat: string | null
}

// ---------------------------------------------------------------------------
// Ventes
// ---------------------------------------------------------------------------

export type MethodePaiement = 'ESPECES'
export type StatutVente = 'VALIDEE' | 'ANNULEE'
export type GabaritRecu = 'TICKET' | 'A5'

export interface LigneVente {
  id: number
  produit: number
  designation: string
  lot: number
  numero_lot: string
  date_peremption: string
  quantite: string
  prix_unitaire: string
  sous_total: string
}

export interface Vente {
  id: number
  numero: string
  date: string
  utilisateur: number
  vendeur_nom: string
  client: number | null
  client_nom: string | null
  total: string
  methode_paiement: MethodePaiement
  methode_paiement_libelle: string
  statut: StatutVente
  statut_libelle: string
  date_annulation: string | null
  annulee_par: number | null
  annulee_par_nom: string | null
  motif_annulation: string
  lignes: LigneVente[]
}

/** Ligne d'historique : sans le détail des lignes, trop coûteux à charger. */
export interface VenteResume {
  id: number
  numero: string
  date: string
  vendeur_nom: string
  client: number | null
  client_nom: string | null
  total: string
  methode_paiement: MethodePaiement
  statut: StatutVente
  statut_libelle: string
  nombre_lignes: number
}

// ---------------------------------------------------------------------------
// Journal d'activité
// ---------------------------------------------------------------------------

export type ActionJournal =
  | 'CREATION'
  | 'MODIFICATION'
  | 'DESACTIVATION'
  | 'REACTIVATION'
  | 'RECEPTION_STOCK'
  | 'SORTIE_STOCK'
  | 'ANNULATION_VENTE'
  | 'CONNEXION'

export interface EntreeJournal {
  id: number
  date: string
  utilisateur: number
  utilisateur_nom: string
  action: ActionJournal
  action_libelle: string
  entite: string
  entite_id: string
  description: string
  details: Record<string, unknown>
}

// ---------------------------------------------------------------------------
// Rapports
// ---------------------------------------------------------------------------

export interface Agregat {
  total: string
  nombre: number
}

export interface Alertes {
  stock_bas: number
  lots_perimes: number
  lots_proches_peremption: number
  seuil_peremption_jours: number
}

export interface TableauDeBord {
  date: string
  /** COMMERCE pour un admin, PERSONNELLE pour un vendeur : les montants n'ont
   *  pas la même signification, l'interface doit le dire. */
  portee: 'COMMERCE' | 'PERSONNELLE'
  jour: Agregat
  semaine: Agregat
  mois: Agregat
  alertes: Alertes
}

export interface TopProduit {
  produit: number
  nom: string
  reference: string
  unite: UniteVente
  quantite_vendue: string
  montant_vendu: string
  nombre_ventes: number
}

export interface ValeurCategorie {
  valeur_achat: string
  valeur_vente: string
  nombre_lots: number
}

export interface ValeurStock {
  vendable: ValeurCategorie
  perime: ValeurCategorie
  marge_potentielle: string
}

export interface LotSurveille {
  id: number
  numero_lot: string
  produit_nom: string
  produit_reference: string
  fournisseur_nom: string
  date_peremption: string
  jours_avant_peremption: number
  quantite_restante: string
  valeur_achat: string
}

export interface JourVentes {
  jour: string
  total: string
  nombre: number
}

export interface RapportVentes {
  debut: string
  fin: string
  total: string
  nombre: number
  par_jour: JourVentes[]
  ventes: {
    id: number
    numero: string
    date: string
    vendeur_nom: string
    client_nom: string | null
    nombre_lignes: number
    total: string
  }[]
}

/** Ce que la caisse envoie : jamais de prix ni de total, le serveur les établit. */
export interface CreationVente {
  articles: { produit: number; quantite: string }[]
  methode_paiement?: MethodePaiement
  /** Omis ou `null` pour un client de passage. */
  client?: number | null
}

export interface SortieStock {
  quantite: string
  /** VENTE est refusé par l'API : une sortie de vente vient de la caisse. */
  motif: MotifSortieManuelle
  commentaire?: string
}
