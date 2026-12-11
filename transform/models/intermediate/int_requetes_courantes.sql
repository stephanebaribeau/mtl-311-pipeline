-- État actuel des requêtes : uniquement le snapshot le plus récent.
-- On exclut les demandes « Information », qui n'ont ni identifiant ni statut.

with stg as (

    select * from {{ ref('stg_requetes_311') }}

)

select *
from stg
where snapshot_date = (select max(snapshot_date) from stg)
  and requete_id is not null