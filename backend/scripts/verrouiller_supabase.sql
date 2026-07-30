-- Ferme l'accès de l'API REST Supabase (PostgREST) aux tables de Django.
--
-- Contexte : Supabase expose le schéma `public` aux rôles `anon` et
-- `authenticated`, joignables avec la clé publishable — une clé destinée à être
-- publique. Cette application n'utilise pas PostgREST : Django est le seul
-- client de cette base et se connecte avec le rôle `postgres`. Laisser ces
-- droits ouverts permettrait de lire les prix d'achat et les ventes, et surtout
-- d'écrire dans le stock sans passer par les `MouvementStock` — ce qui casserait
-- l'invariant d'auditabilité.
--
-- Le bloc ALTER DEFAULT PRIVILEGES est le plus important : sans lui, chaque
-- table créée par une migration future serait de nouveau exposée. Vérifié en
-- créant une table après coup — elle naît avec `{postgres, service_role}` et
-- rien d'autre. Il n'y a donc rien à rejouer après un `migrate`.
--
-- Rejouable sans risque. À réexécuter seulement si le projet Supabase est
-- recréé, ou si quelqu'un a relancé un script d'initialisation Supabase.
--
-- Hors périmètre volontairement : `service_role` conserve ses droits. Sa clé
-- est secrète par conception et ne quitte jamais un serveur ; la révoquer
-- casserait des fonctions du dashboard sans fermer de surface publique.

-- 1. Droits déjà accordés sur les tables et séquences existantes.
revoke all on all tables in schema public from anon, authenticated;
revoke all on all sequences in schema public from anon, authenticated;
revoke all on all functions in schema public from anon, authenticated;

-- 2. Accès au schéma lui-même.
revoke usage on schema public from anon, authenticated;

-- 3. Tables futures : neutralise les droits accordés automatiquement.
--    `for role postgres` cible bien le rôle qui exécute les migrations Django.
alter default privileges for role postgres in schema public
  revoke all on tables from anon, authenticated;
alter default privileges for role postgres in schema public
  revoke all on sequences from anon, authenticated;
alter default privileges for role postgres in schema public
  revoke all on functions from anon, authenticated;

-- 4. Contrôle : cette requête doit ne renvoyer aucune ligne.
select grantee, table_name, privilege_type
from information_schema.role_table_grants
where table_schema = 'public'
  and grantee in ('anon', 'authenticated');
