-- Table de faits : une ligne par requête (état actuel).
-- Les clés pointent vers les dimensions ; les mesures servent aux analyses.

with requetes as (

    select * from {{ ref('int_requetes_courantes') }}

),

enrichies as (

    select
        *,
        -- Familles de statuts : une requête « fermée » ne changera plus
        dernier_statut in ('Terminée', 'Refusée', 'Annulée', 'Supprimée') as est_fermee
    from requetes

)

select
    -- Identifiant
    requete_id,

    -- Clés vers les dimensions
    {{ dbt_utils.generate_surrogate_key(["coalesce(arrondissement_responsable, 'Non spécifié')"]) }}
                                                        as arrondissement_key,
    {{ dbt_utils.generate_surrogate_key(["coalesce(activite, 'Non spécifiée')"]) }}
                                                        as activite_key,
    cast(strftime(cree_le, '%Y%m%d') as integer)        as date_creation_key,

    -- Attributs descriptifs propres à la requête (dimensions « dégénérées »)
    nature,
    canal_origine,
    type_lieu,
    dernier_statut,

    -- Dates et mesures
    cree_le,
    dernier_statut_le,
    est_fermee,
    case
        when est_fermee
        then date_diff('minute', cree_le, dernier_statut_le) / 1440.0
    end                                                 as delai_traitement_jours,

    -- Localisation
    latitude,
    longitude,
    localisation_approximative,

    -- Traçabilité
    snapshot_date

from enrichies