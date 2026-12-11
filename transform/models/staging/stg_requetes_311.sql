-- Staging : une ligne par requête et par snapshot.
-- Rôle : renommer, typer, normaliser. Aucune logique d'affaires ici.

with source as (

    select * from {{ source('bronze', 'requetes_311') }}

),

renamed as (

    select
        -- Identification
        ID_UNIQUE                                       as requete_id,
        case NATURE
            when 'Requete' then 'Requête'               -- la source omet l'accent
            else NATURE
        end                                             as nature,
        ACTI_NOM                                        as activite,
        TYPE_LIEU_INTERV                                as type_lieu,

        -- Organisation
        ARRONDISSEMENT                                  as arrondissement_responsable,
        ARRONDISSEMENT_GEO                              as arrondissement_geo,
        UNITE_RESP_PARENT                               as unite_responsable,

        -- Cycle de vie (heure locale de Montréal, sans fuseau dans la source)
        cast(DDS_DATE_CREATION as timestamp)            as cree_le,
        DERNIER_STATUT                                  as dernier_statut,
        cast(DATE_DERNIER_STATUT as timestamp)          as dernier_statut_le,

        -- Canaux
        PROVENANCE_ORIGINALE                            as canal_origine,
        try_cast(PROVENANCE_TELEPHONE    as integer)    as nb_demandeurs_telephone,
        try_cast(PROVENANCE_COURRIEL     as integer)    as nb_demandeurs_courriel,
        try_cast(PROVENANCE_PERSONNE     as integer)    as nb_demandeurs_en_personne,
        try_cast(PROVENANCE_COURRIER     as integer)    as nb_demandeurs_courrier,
        try_cast(PROVENANCE_TELECOPIEUR  as integer)    as nb_demandeurs_telecopieur,
        try_cast(PROVENANCE_INSTANCE     as integer)    as nb_demandeurs_instance,
        try_cast(PROVENANCE_MOBILE       as integer)    as nb_demandeurs_mobile,
        try_cast(PROVENANCE_MEDIASOCIAUX as integer)    as nb_demandeurs_medias_sociaux,
        try_cast(PROVENANCE_SITEINTERNET as integer)    as nb_demandeurs_site_internet,

        -- Localisation (position brouillée par la Ville pour la vie privée)
        RUE                                             as rue,
        RUE_INTERSECTION1                               as rue_intersection_1,
        RUE_INTERSECTION2                               as rue_intersection_2,
        LIN_CODE_POSTAL                                 as code_postal,
        cast(LOC_LAT  as double)                        as latitude,
        cast(LOC_LONG as double)                        as longitude,
        cast(LOC_X    as double)                        as mtm8_x,
        cast(LOC_Y    as double)                        as mtm8_y,
        LOC_ERREUR_GDT = '1'                            as localisation_approximative,

        -- Métadonnées d'ingestion
        _snapshot_date                                  as snapshot_date,
        _ingested_at                                    as ingere_le

    from source

)

select * from renamed