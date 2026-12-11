-- Dimension calendrier : une ligne par jour, de 2022 à un an dans le futur.

with jours as (

    select cast(t.jour as date) as date_jour
    from range(date '2022-01-01', current_date + interval 366 day, interval 1 day) as t(jour)

)

select
    cast(strftime(date_jour, '%Y%m%d') as integer)        as date_key,
    date_jour,
    year(date_jour)                                       as annee,
    quarter(date_jour)                                    as trimestre,
    month(date_jour)                                      as mois,
    ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet',
     'août', 'septembre', 'octobre', 'novembre', 'décembre'][month(date_jour)]
                                                          as nom_mois,
    day(date_jour)                                        as jour,
    isodow(date_jour)                                     as jour_semaine,  -- 1 = lundi
    ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche'][isodow(date_jour)]
                                                          as nom_jour,
    isodow(date_jour) in (6, 7)                           as est_fin_de_semaine,
    weekofyear(date_jour)                                 as semaine_iso
from jours