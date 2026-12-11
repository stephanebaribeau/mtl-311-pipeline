-- Dimension des types d'activité (nid-de-poule, collecte, déneigement…).

with activites as (

    select distinct coalesce(activite, 'Non spécifiée') as activite
    from {{ ref('int_requetes_courantes') }}

)

select
    {{ dbt_utils.generate_surrogate_key(['activite']) }} as activite_key,
    activite
from activites