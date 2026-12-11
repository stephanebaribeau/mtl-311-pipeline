-- Historique des statuts (SCD type 2) : une ligne par période de validité d'un statut.
-- Construit en comparant les snapshots quotidiens de la couche bronze.

with etats_observes as (

    -- Chaque snapshot nous dit : « ce jour-là, la requête était dans tel statut, depuis telle date »
    select
        requete_id,
        dernier_statut       as statut,
        dernier_statut_le    as statut_depuis,
        snapshot_date
    from {{ ref('stg_requetes_311') }}
    where requete_id is not null

),

etats_distincts as (

    -- Un même état vu dans plusieurs snapshots ne forme qu'une seule période
    select
        requete_id,
        statut,
        statut_depuis,
        min(snapshot_date) as premier_snapshot_vu,
        max(snapshot_date) as dernier_snapshot_vu
    from etats_observes
    group by 1, 2, 3

)

select
    {{ dbt_utils.generate_surrogate_key(['requete_id', 'statut', 'statut_depuis']) }}
                                                    as statut_historique_key,
    requete_id,
    statut,
    statut_depuis                                   as valide_du,
    lead(statut_depuis) over (
        partition by requete_id order by statut_depuis
    )                                               as valide_au,
    lead(statut_depuis) over (
        partition by requete_id order by statut_depuis
    ) is null                                       as est_courant,
    premier_snapshot_vu,
    dernier_snapshot_vu
from etats_distincts
