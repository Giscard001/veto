/**
 * Hooks d'accès à l'API.
 *
 * Toutes les mutations invalident les clés touchées : le stock affiché est
 * dérivé des lots côté serveur, donc une réception ou une sortie change à la
 * fois les lots, les mouvements et le stock des produits. Recalculer localement
 * ferait diverger l'affichage de la vérité serveur.
 */

import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseQueryOptions,
} from '@tanstack/react-query'

import { api } from '@/lib/api'
import type {
  Categorie,
  Client,
  CreationVente,
  Fournisseur,
  GabaritRecu,
  Lot,
  MouvementStock,
  Page,
  Produit,
  ReceptionLot,
  SortieStock,
  Vente,
  VenteResume,
} from '@/types'

export const cles = {
  categories: ['categories'] as const,
  produits: (filtres?: Record<string, unknown>) => ['produits', filtres ?? {}] as const,
  produit: (id: number) => ['produits', id] as const,
  stockBas: ['produits', 'stock-bas'] as const,
  fournisseurs: ['fournisseurs'] as const,
  lots: (filtres?: Record<string, unknown>) => ['lots', filtres ?? {}] as const,
  lotsPerimes: ['lots', 'perimes'] as const,
  lotsProchesPeremption: (jours?: number) =>
    ['lots', 'proches-peremption', jours ?? null] as const,
  mouvements: (filtres?: Record<string, unknown>) =>
    ['mouvements', filtres ?? {}] as const,
  ventes: (filtres?: Record<string, unknown>) => ['ventes', filtres ?? {}] as const,
  vente: (id: number) => ['ventes', id] as const,
  clients: (filtres?: Record<string, unknown>) => ['clients', filtres ?? {}] as const,
  achatsClient: (id: number) => ['clients', id, 'achats'] as const,
}

/** Tout ce que touche une opération de stock, à réinvalider ensemble. */
function invaliderStock(client: ReturnType<typeof useQueryClient>) {
  client.invalidateQueries({ queryKey: ['produits'] })
  client.invalidateQueries({ queryKey: ['lots'] })
  client.invalidateQueries({ queryKey: ['mouvements'] })
  client.invalidateQueries({ queryKey: ['fournisseurs'] })
}

async function lister<T>(url: string, params?: Record<string, unknown>) {
  const { data } = await api.get<Page<T>>(url, { params })
  return data
}

// ---------------------------------------------------------------------------
// Catégories
// ---------------------------------------------------------------------------

export function useCategories() {
  return useQuery({
    queryKey: cles.categories,
    queryFn: () => lister<Categorie>('/categories/', { page_size: 200 }),
  })
}

export function useCreerCategorie() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async (donnees: { nom: string; description?: string }) => {
      const { data } = await api.post<Categorie>('/categories/', donnees)
      return data
    },
    onSuccess: () => client.invalidateQueries({ queryKey: cles.categories }),
  })
}

// ---------------------------------------------------------------------------
// Produits
// ---------------------------------------------------------------------------

export function useProduits(filtres: Record<string, unknown> = {}) {
  return useQuery({
    queryKey: cles.produits(filtres),
    queryFn: () => lister<Produit>('/produits/', filtres),
    placeholderData: (precedent) => precedent,
  })
}

export function useProduit(id: number | null) {
  return useQuery({
    queryKey: cles.produit(id ?? 0),
    queryFn: async () => {
      const { data } = await api.get<Produit>(`/produits/${id}/`)
      return data
    },
    enabled: id !== null,
  })
}

export function useProduitsStockBas() {
  return useQuery({
    queryKey: cles.stockBas,
    queryFn: () => lister<Produit>('/produits/stock-bas/'),
  })
}

type BrouillonProduit = Partial<
  Pick<
    Produit,
    | 'reference'
    | 'nom'
    | 'description'
    | 'categorie'
    | 'espece_cible'
    | 'unite'
    | 'prix_vente'
    | 'seuil_stock_bas'
    | 'actif'
  >
>

export function useEnregistrerProduit() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...donnees }: BrouillonProduit & { id?: number }) => {
      const reponse = id
        ? await api.patch<Produit>(`/produits/${id}/`, donnees)
        : await api.post<Produit>('/produits/', donnees)
      return reponse.data
    },
    onSuccess: () => client.invalidateQueries({ queryKey: ['produits'] }),
  })
}

export function useDesactiverProduit() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api.delete(`/produits/${id}/`),
    onSuccess: () => client.invalidateQueries({ queryKey: ['produits'] }),
  })
}

// ---------------------------------------------------------------------------
// Fournisseurs
// ---------------------------------------------------------------------------

export function useFournisseurs() {
  return useQuery({
    queryKey: cles.fournisseurs,
    queryFn: () => lister<Fournisseur>('/fournisseurs/', { page_size: 200 }),
  })
}

type BrouillonFournisseur = Partial<
  Pick<Fournisseur, 'nom' | 'contact' | 'remarques' | 'actif'>
>

export function useEnregistrerFournisseur() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...donnees }: BrouillonFournisseur & { id?: number }) => {
      const reponse = id
        ? await api.patch<Fournisseur>(`/fournisseurs/${id}/`, donnees)
        : await api.post<Fournisseur>('/fournisseurs/', donnees)
      return reponse.data
    },
    onSuccess: () => client.invalidateQueries({ queryKey: cles.fournisseurs }),
  })
}

export function useDesactiverFournisseur() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api.delete(`/fournisseurs/${id}/`),
    onSuccess: () => client.invalidateQueries({ queryKey: cles.fournisseurs }),
  })
}

// ---------------------------------------------------------------------------
// Lots et mouvements
// ---------------------------------------------------------------------------

export function useLots(
  filtres: Record<string, unknown> = {},
  options?: Partial<UseQueryOptions<Page<Lot>>>,
) {
  return useQuery({
    queryKey: cles.lots(filtres),
    queryFn: () => lister<Lot>('/lots/', filtres),
    ...options,
  })
}

export function useLotsProchesPeremption(jours?: number) {
  return useQuery({
    queryKey: cles.lotsProchesPeremption(jours),
    queryFn: () =>
      lister<Lot>('/lots/proches-peremption/', jours ? { jours } : undefined),
  })
}

export function useLotsPerimes() {
  return useQuery({
    queryKey: cles.lotsPerimes,
    queryFn: () => lister<Lot>('/lots/perimes/'),
  })
}

export function useReceptionnerLot() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async (donnees: ReceptionLot) => {
      const { data } = await api.post<Lot>('/lots/reception/', donnees)
      return data
    },
    onSuccess: () => invaliderStock(client),
  })
}

export function useSortirDuLot() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async ({ lot, ...donnees }: SortieStock & { lot: number }) => {
      const { data } = await api.post<MouvementStock>(`/lots/${lot}/sortie/`, donnees)
      return data
    },
    onSuccess: () => invaliderStock(client),
  })
}

export function useMouvements(filtres: Record<string, unknown> = {}) {
  return useQuery({
    queryKey: cles.mouvements(filtres),
    queryFn: () => lister<MouvementStock>('/mouvements/', filtres),
  })
}

// ---------------------------------------------------------------------------
// Ventes
// ---------------------------------------------------------------------------

export function useVentes(filtres: Record<string, unknown> = {}) {
  return useQuery({
    queryKey: cles.ventes(filtres),
    queryFn: () => lister<VenteResume>('/ventes/', filtres),
    placeholderData: (precedent) => precedent,
  })
}

export function useVente(id: number | null) {
  return useQuery({
    queryKey: cles.vente(id ?? 0),
    queryFn: async () => {
      const { data } = await api.get<Vente>(`/ventes/${id}/`)
      return data
    },
    enabled: id !== null,
  })
}

export function useEncaisser() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async (donnees: CreationVente) => {
      const { data } = await api.post<Vente>('/ventes/', donnees)
      return data
    },
    // Une vente déstocke : le catalogue, les lots et les mouvements changent
    // tous, en plus de l'historique des ventes.
    onSuccess: () => {
      invaliderStock(client)
      client.invalidateQueries({ queryKey: ['ventes'] })
      // Les agrégats d'achat du client changent aussi.
      client.invalidateQueries({ queryKey: ['clients'] })
    },
  })
}

export function useAnnulerVente() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, motif }: { id: number; motif: string }) => {
      const { data } = await api.post<Vente>(`/ventes/${id}/annuler/`, { motif })
      return data
    },
    onSuccess: () => {
      invaliderStock(client)
      client.invalidateQueries({ queryKey: ['ventes'] })
      client.invalidateQueries({ queryKey: ['clients'] })
    },
  })
}

// ---------------------------------------------------------------------------
// Clients
// ---------------------------------------------------------------------------

export function useClients(filtres: Record<string, unknown> = {}) {
  return useQuery({
    queryKey: cles.clients(filtres),
    queryFn: () => lister<Client>('/clients/', { page_size: 200, ...filtres }),
    placeholderData: (precedent) => precedent,
  })
}

export function useAchatsClient(id: number | null) {
  return useQuery({
    queryKey: cles.achatsClient(id ?? 0),
    queryFn: () => lister<VenteResume>(`/clients/${id}/achats/`, { page_size: 100 }),
    enabled: id !== null,
  })
}

type BrouillonClient = Partial<
  Pick<Client, 'nom' | 'type' | 'telephone' | 'remarques' | 'actif'>
>

export function useEnregistrerClient() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: async ({ id, ...donnees }: BrouillonClient & { id?: number }) => {
      const reponse = id
        ? await api.patch<Client>(`/clients/${id}/`, donnees)
        : await api.post<Client>('/clients/', donnees)
      return reponse.data
    },
    onSuccess: () => client.invalidateQueries({ queryKey: ['clients'] }),
  })
}

export function useDesactiverClient() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => api.delete(`/clients/${id}/`),
    onSuccess: () => client.invalidateQueries({ queryKey: ['clients'] }),
  })
}

/** Ouvre le reçu dans un nouvel onglet, jeton compris. */
export async function ouvrirRecu(venteId: number, gabarit: GabaritRecu = 'TICKET') {
  const { data } = await api.get<Blob>(`/ventes/${venteId}/recu/`, {
    params: { gabarit },
    responseType: 'blob',
  })
  const url = URL.createObjectURL(data)
  window.open(url, '_blank', 'noopener')
  // Laisse le temps au navigateur d'ouvrir l'onglet avant de libérer l'URL.
  setTimeout(() => URL.revokeObjectURL(url), 60_000)
}
