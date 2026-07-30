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

export interface SortieStock {
  quantite: string
  /** VENTE est refusé par l'API : une sortie de vente vient de la caisse. */
  motif: MotifSortieManuelle
  commentaire?: string
}
