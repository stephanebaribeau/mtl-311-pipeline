-- Dimension des territoires (arrondissements, villes liées, etc.).
-- Inclut un « membre inconnu » pour les requêtes sans arrondissement.

with seed as (

    select arrondissement, type_territoire
    from {{ ref('arrondissements') }}

),

membre_inconnu as (

    select
        'Non spécifié' as arrondissement,
        'Non spécifié' as type_territoire

),

territoires as (

    select * from seed
    union all
    select * from membre_inconnu

)

select
    {{ dbt_utils.generate_surrogate_key(['arrondissement']) }} as arrondissement_key,
    arrondissement,
    type_territoire,
    type_territoire = 'Arrondissement'                         as est_arrondissement_montreal
from territoires
