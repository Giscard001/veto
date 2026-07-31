import { FileText, Printer } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { ouvrirRecu, useAnnulerVente, useVente, useVentes } from '@/api/requetes'
import { useAuth } from '@/auth/contexte'
import { Badge } from '@/composants/Badge'
import { Bouton } from '@/composants/Bouton'
import { ZoneTexte } from '@/composants/Champ'
import { EnTetePage } from '@/composants/EnTetePage'
import { Modale } from '@/composants/Modale'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { dateHeure, montant, nombre } from '@/lib/format'
import type { VenteResume } from '@/types'

export default function HistoriqueVentes() {
  const { estAdmin } = useAuth()
  const [venteOuverte, setVenteOuverte] = useState<number | null>(null)
  const { data, isPending } = useVentes({ page_size: 50 })

  const colonnes: Colonne<VenteResume>[] = [
    {
      cle: 'numero',
      entete: 'Numéro',
      rendu: (v) => <span className="code font-medium">{v.numero}</span>,
    },
    { cle: 'date', entete: 'Date', rendu: (v) => dateHeure(v.date) },
    { cle: 'vendeur', entete: 'Vendeur', rendu: (v) => v.vendeur_nom },
    {
      cle: 'client',
      entete: 'Client',
      rendu: (v) => v.client_nom ?? <span className="text-texte-doux">Passage</span>,
    },
    {
      cle: 'lignes',
      entete: 'Lignes',
      numerique: true,
      rendu: (v) => nombre(v.nombre_lignes),
    },
    {
      cle: 'total',
      entete: 'Total',
      numerique: true,
      rendu: (v) => (
        <span className={v.statut === 'ANNULEE' ? 'text-texte-doux line-through' : ''}>
          {montant(v.total)}
        </span>
      ),
    },
    {
      cle: 'statut',
      entete: 'Statut',
      rendu: (v) => (v.statut === 'ANNULEE' ? <Badge ton="danger">Annulée</Badge> : null),
    },
  ]

  return (
    <>
      <EnTetePage
        titre="Historique des ventes"
        sousTitre={
          estAdmin
            ? 'Toutes les ventes du commerce.'
            : 'Vos ventes. Seul un administrateur voit celles des autres vendeurs.'
        }
      />

      <Tableau
        colonnes={colonnes}
        lignes={data?.results ?? []}
        cleDeLigne={(v) => v.id}
        chargement={isPending}
        onLigneCliquee={(v) => setVenteOuverte(v.id)}
        messageVide="Aucune vente enregistrée."
      />

      {venteOuverte !== null && (
        <DetailVente id={venteOuverte} onFermer={() => setVenteOuverte(null)} />
      )}
    </>
  )
}

function DetailVente({ id, onFermer }: { id: number; onFermer: () => void }) {
  const { estAdmin } = useAuth()
  const { data: vente, isPending } = useVente(id)
  const annuler = useAnnulerVente()
  const toasts = useToasts()
  const [confirmationAnnulation, setConfirmationAnnulation] = useState(false)

  async function imprimer(gabarit: 'TICKET' | 'A5') {
    try {
      await ouvrirRecu(id, gabarit)
    } catch (echec) {
      toasts.erreur(messageErreur(echec, "Le reçu n'a pas pu être ouvert."))
    }
  }

  async function confirmerAnnulation(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    const motif = String(new FormData(evenement.currentTarget).get('motif') ?? '')
    try {
      await annuler.mutateAsync({ id, motif })
      toasts.succes('Vente annulée, stock réintégré.')
      setConfirmationAnnulation(false)
      onFermer()
    } catch (echec) {
      toasts.erreur(messageErreur(echec, "La vente n'a pas pu être annulée."))
    }
  }

  return (
    <>
      <Modale
        ouverte
        onFermer={onFermer}
        titre={vente?.numero ?? 'Vente'}
        description={
          vente
            ? `${dateHeure(vente.date)} · ${vente.vendeur_nom}${
                vente.client_nom ? ` · ${vente.client_nom}` : ''
              }`
            : undefined
        }
      >
        {isPending || !vente ? (
          <p className="text-texte-doux py-8 text-center text-sm">Chargement…</p>
        ) : (
          <>
            {vente.statut === 'ANNULEE' && (
              <div className="bg-alerte-rouge-fond text-alerte-rouge mb-4 rounded-lg px-3 py-2 text-sm">
                <p className="font-medium">
                  Annulée le {dateHeure(vente.date_annulation)}
                  {vente.annulee_par_nom ? ` par ${vente.annulee_par_nom}` : ''}
                </p>
                {vente.motif_annulation && (
                  <p className="mt-0.5">{vente.motif_annulation}</p>
                )}
              </div>
            )}

            <table className="w-full text-sm">
              <thead>
                <tr className="border-bordure text-texte-doux border-b text-xs">
                  <th className="pb-2 text-left font-medium">Article</th>
                  <th className="pb-2 text-right font-medium">Qté</th>
                  <th className="pb-2 text-right font-medium">P.U.</th>
                  <th className="pb-2 text-right font-medium">Montant</th>
                </tr>
              </thead>
              <tbody>
                {vente.lignes.map((ligne) => (
                  <tr key={ligne.id} className="border-bordure border-b last:border-0">
                    <td className="py-2">
                      {ligne.designation}
                      {/* Le lot est ce qui rend une vente traçable en cas de
                          rappel produit : il a sa place dans le détail. */}
                      <div className="code text-texte-doux text-xs">
                        Lot {ligne.numero_lot}
                      </div>
                    </td>
                    <td className="chiffres py-2 text-right">{nombre(ligne.quantite)}</td>
                    <td className="chiffres py-2 text-right">
                      {montant(ligne.prix_unitaire)}
                    </td>
                    <td className="chiffres py-2 text-right font-medium">
                      {montant(ligne.sous_total)}
                    </td>
                  </tr>
                ))}
              </tbody>
              <tfoot>
                <tr>
                  <td className="pt-3 font-medium" colSpan={3}>
                    Total
                  </td>
                  <td className="chiffres text-encre pt-3 text-right text-lg font-semibold">
                    {montant(vente.total)}
                  </td>
                </tr>
              </tfoot>
            </table>

            <div className="mt-6 flex gap-2">
              <Bouton variante="secondaire" onClick={() => imprimer('TICKET')}>
                <Printer className="size-4" aria-hidden />
                Ticket
              </Bouton>
              <Bouton variante="secondaire" onClick={() => imprimer('A5')}>
                <FileText className="size-4" aria-hidden />
                A5
              </Bouton>
              {estAdmin && vente.statut === 'VALIDEE' && (
                <Bouton
                  variante="danger"
                  className="ml-auto"
                  onClick={() => setConfirmationAnnulation(true)}
                >
                  Annuler la vente
                </Bouton>
              )}
            </div>
          </>
        )}
      </Modale>

      {confirmationAnnulation && (
        <Modale
          ouverte
          onFermer={() => setConfirmationAnnulation(false)}
          titre="Annuler cette vente ?"
          description="Le stock sera réintégré dans les lots d'origine. La vente reste visible dans l'historique, marquée comme annulée."
        >
          <form onSubmit={confirmerAnnulation} className="space-y-4">
            <ZoneTexte
              label="Motif"
              name="motif"
              autoFocus
              aide="Restera attaché à la vente."
            />
            <div className="flex justify-end gap-2">
              <Bouton
                type="button"
                variante="secondaire"
                onClick={() => setConfirmationAnnulation(false)}
              >
                Retour
              </Bouton>
              <Bouton type="submit" variante="danger" disabled={annuler.isPending}>
                {annuler.isPending ? 'Annulation…' : "Confirmer l'annulation"}
              </Bouton>
            </div>
          </form>
        </Modale>
      )}
    </>
  )
}
