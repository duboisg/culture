# Feuille de route des sources montréalaises

Statut : registre initial à valider et enrichir en continu.

## 1. Objectif et règles

Cette feuille de route est la liste de travail des connecteurs nécessaires pour couvrir le plus largement possible les événements culturels et sportifs accessibles au public sur l'île de Montréal. Elle ne prétend pas être définitivement exhaustive : les petits organismes, événements éphémères et nouvelles éditions doivent être découverts en continu.

Règles de collecte :

1. Une source officielle d'organisateur ou de lieu est canonique.
2. Un agrégateur sert à mesurer les trous de couverture et à enrichir, jamais à écraser une source officielle.
3. Une billetterie sert à confirmer le prix, la disponibilité ou l'annulation; elle n'est canonique que lorsque l'organisateur ne publie aucune fiche exploitable.
4. Chaque connecteur conserve le document brut, l'URL officielle, la langue, la date de collecte et la version du parseur.
5. Une disparition ne supprime pas un événement déjà publié. Elle crée un signal à confirmer; les statuts `cancelled`, `postponed`, `sold_out` et `rescheduled` sont de premier ordre.
6. Les pages françaises et anglaises d'un même événement alimentent une seule entité bilingue.

Légende prix : `D` prix directement exposé, `B` prix surtout visible dans la billetterie, `M` gratuit/payant ou détail variable selon l'événement, `N` prix généralement non pertinent, `?` à auditer. Ces valeurs sont des hypothèses de repérage, pas encore des résultats de connecteur.

Priorités : `P0` infrastructure de couverture et sources à fort volume, `P1` grands producteurs récurrents, `P2` festivals et lieux spécialisés, `P3` longue traîne et contrôle de couverture.

## 2. Socle et agrégateurs de contrôle

| État | ID | P | Source | Rôle | Prix |
|---|---|---:|---|---|---:|
| [x] | PUB-001 | P0 | [Ville de Montréal - événements](https://montreal.ca/evenements) | Culture, bibliothèques, arrondissements, parcs et loisirs | M |
| [x] | FES-001 | P0 | [Piknic Électronik](https://piknicelectronik.com/) | Festival et programmation musicale | D |
| [ ] | DISC-001 | P0 | [Tourisme Montréal](https://www.mtl.org/fr/quoi-faire/festivals-et-evenements) | Contrôle transversal et découverte des manques | M |
| [x] | DISC-002 | P0 | [Quartier des spectacles](https://www.quartierdesspectacles.com/fr/calendrier) | Calendrier bilingue QDS via ses index Algolia alimentés par La Vitrine | D |
| [ ] | DISC-003 | P0 | [La Vitrine](https://www.lavitrine.com/) | Contrôle culture et billetterie | B |
| [ ] | DISC-004 | P1 | [Conseil des arts de Montréal - CAM en tournée](https://www.artsmontreal.org/fr/programmes/cam-en-tournee) | Diffusion dans les quartiers | M |
| [ ] | DISC-005 | P2 | [Cult MTL - événements](https://cultmtl.com/events/) | Découverte éditoriale anglophone | M |
| [ ] | DISC-006 | P3 | [Eventbrite Montréal](https://www.eventbrite.ca/d/canada--montreal/events/) | Détection de longue traîne, non canonique | D |
| [ ] | DISC-007 | P3 | [Meetup Montréal](https://www.meetup.com/find/ca--montreal/) | Détection communautaire, non canonique | M |

## 3. Institutions, musées et grands espaces publics

Avant de construire un connecteur de cette section, la source passe par une porte de qualification : `DIRECTE` si elle fait autorite sur son propre programme, `COMPLEMENTAIRE` si elle apporte une couverture nette mesurable, `CONTROLE` si elle sert surtout a detecter des manques, ou `DISQUALIFIEE` si elle n'expose pas un calendrier evenementiel suffisamment stable. Le connecteur n'est priorise que si son apport incremental, sa fraicheur ou sa qualite de donnees justifie son overlap avec les sources actives. L'overlap exact est mesure par `/api/quality/overlaps`; aucun rapprochement approximatif n'est publie automatiquement.

| État | ID | P | Source | Couverture | Prix |
|---|---|---:|---|---|---:|
| [ ] | INS-001 | P0 | [Place des Arts](https://www.placedesarts.com/programmation) | Salles, festivals et producteurs résidents | B |
| [ ] | INS-002 | P0 | [Espace pour la vie](https://espacepourlavie.ca/calendrier) | Biodôme, Biosphère, Jardin botanique, Insectarium, Planétarium | M |
| [ ] | INS-003 | P0 | [Parc Jean-Drapeau](https://www.parcjeandrapeau.com/fr/evenements/) | Festivals, sports, activités publiques | M |
| [ ] | INS-004 | P0 | [Vieux-Port de Montréal](https://www.vieuxportdemontreal.com/evenements) | Activités et grands événements | M |
| [ ] | INS-005 | P0 | [Musée des beaux-arts de Montréal](https://www.mbam.qc.ca/fr/calendrier/) | Expositions, cinéma, ateliers, Salle Bourgie | M |
| [ ] | INS-006 | P1 | [Musée McCord Stewart](https://www.musee-mccord-stewart.ca/fr/activites/) | Expositions et activités | M |
| [ ] | INS-007 | P1 | [Pointe-à-Callière](https://pacmusee.qc.ca/fr/calendrier/) | Expositions et activités | M |
| [ ] | INS-008 | P1 | [Centre des sciences de Montréal](https://www.centredessciencesdemontreal.com/) | Expositions, IMAX et activités | D |
| [ ] | INS-009 | P1 | [Musée d'art contemporain](https://macm.org/activites/) | Expositions et activités | M |
| [ ] | INS-010 | P1 | [PHI](https://phi.ca/fr/evenements/) | Art contemporain, cinéma, musique | M |
| [ ] | INS-011 | P1 | [Société des arts technologiques](https://sat.qc.ca/fr/evenements/) | Arts numériques, musique, dôme | D |
| [ ] | INS-012 | P1 | [Centre Canadien d'Architecture](https://www.cca.qc.ca/fr/evenements) | Expositions, conférences et visites | M |
| [ ] | INS-013 | P1 | [MEM](https://memmtl.ca/programmation/) | Mémoire montréalaise et activités | M |
| [ ] | INS-014 | P1 | [BAnQ](https://www.banq.qc.ca/calendrier/) | Bibliothèque, archives, conférences, familles | M |
| [ ] | INS-015 | P1 | [Cinémathèque québécoise](https://www.cinematheque.qc.ca/fr/cinema/) | Projections, expositions et discussions | D |
| [ ] | INS-016 | P2 | [Musée de l'Holocauste Montréal](https://museeholocauste.ca/fr/actualites-et-evenements/) | Expositions et conférences | M |
| [ ] | INS-017 | P2 | [Musée des Hospitalières](https://museedeshospitalieres.qc.ca/activites/) | Histoire et activités | M |
| [ ] | INS-018 | P2 | [Musée des maîtres et artisans du Québec](https://www.mumaq.com/programmation) | Expositions et ateliers | M |
| [ ] | INS-019 | P2 | [Château Ramezay](https://www.chateauramezay.qc.ca/fr/activites/) | Histoire et activités | M |
| [ ] | INS-020 | P2 | [Musée Marguerite-Bourgeoys](https://margueritebourgeoys.org/activites/) | Patrimoine et activités | M |
| [ ] | INS-021 | P2 | [Musée Redpath](https://www.mcgill.ca/redpath/fr/evenements) | Sciences naturelles et conférences | M |
| [ ] | INS-022 | P2 | [Centre d'histoire et d'exposition de la Prison-des-Patriotes](https://museedespatriotes.ca/) | Patrimoine | M |
| [ ] | INS-023 | P2 | [Palais des congrès de Montréal](https://congresmtl.com/evenements/) | Salons, congrès publics, spectacles | M |
| [ ] | INS-024 | P2 | [Stade olympique / Parc olympique](https://parcolympique.qc.ca/evenements/) | Sports, salons et activités | M |
| [ ] | INS-025 | P3 | [Marchés publics de Montréal](https://www.marchespublics-mtl.com/evenements/) | Activités gourmandes et communautaires | M |

## 4. Arts de la scène, salles et diffuseurs

| État | ID | P | Source | Couverture | Prix |
|---|---|---:|---|---|---:|
| [ ] | SCN-001 | P0 | [evenko](https://www.evenko.ca/fr/evenements) | Centre Bell, MTELUS, Beanfield, concerts majeurs | B |
| [ ] | SCN-002 | P0 | [OSM](https://www.osm.ca/fr/calendrier/) | Musique classique et Maison symphonique | D |
| [ ] | SCN-003 | P0 | [Opéra de Montréal](https://www.operademontreal.com/programmation) | Opéra et activités | D |
| [ ] | SCN-004 | P0 | [Les Grands Ballets](https://grandsballets.com/fr/programmation/) | Danse et activités | D |
| [ ] | SCN-005 | P1 | [Orchestre Métropolitain](https://orchestremetropolitain.com/fr/concerts/) | Concerts à Montréal | D |
| [ ] | SCN-006 | P1 | [Salle Bourgie](https://www.mbam.qc.ca/fr/calendrier/?filters=5) | Musique de chambre et récitals | D |
| [ ] | SCN-007 | P1 | [Théâtre du Nouveau Monde](https://tnm.qc.ca/programmation/) | Théâtre | D |
| [ ] | SCN-008 | P1 | [Duceppe](https://duceppe.com/programmation/) | Théâtre | D |
| [ ] | SCN-009 | P1 | [Centaur Theatre](https://centaurtheatre.com/whats-on/) | Théâtre anglophone | D |
| [ ] | SCN-010 | P1 | [Segal Centre](https://www.segalcentre.org/en/whats-on) | Théâtre et musique anglophones | D |
| [ ] | SCN-011 | P1 | [Théâtre Denise-Pelletier](https://www.denise-pelletier.qc.ca/programmation/) | Théâtre | D |
| [ ] | SCN-012 | P1 | [Théâtre d'Aujourd'hui](https://theatredaujourdhui.qc.ca/programmation) | Théâtre | D |
| [ ] | SCN-013 | P1 | [Espace GO](https://espacego.com/saison/) | Théâtre | D |
| [ ] | SCN-014 | P1 | [Usine C](https://usine-c.com/programmation/) | Théâtre, danse et performance | D |
| [ ] | SCN-015 | P1 | [Agora de la danse](https://agoradanse.com/programmation/) | Danse contemporaine | D |
| [ ] | SCN-016 | P1 | [Tangente](https://tangentedanse.ca/programmation/) | Danse émergente | D |
| [ ] | SCN-017 | P2 | [Théâtre Prospero](https://theatreprospero.com/programmation/) | Théâtre | D |
| [ ] | SCN-018 | P2 | [La Chapelle Scènes Contemporaines](https://lachapelle.org/fr/programmation) | Création contemporaine | D |
| [ ] | SCN-019 | P2 | [Théâtre du Rideau Vert](https://rideauvert.qc.ca/programmation/) | Théâtre | D |
| [ ] | SCN-020 | P2 | [Maison Théâtre](https://www.maisontheatre.com/programmation/) | Jeune public | D |
| [ ] | SCN-021 | P2 | [Théâtre Aux Écuries](https://auxecuries.com/programmation/) | Théâtre émergent | D |
| [ ] | SCN-022 | P2 | [Théâtre La Licorne](https://www.theatrelalicorne.com/programmation/) | Théâtre | D |
| [ ] | SCN-023 | P2 | [MainLine Theatre](https://www.mainlinetheatre.ca/en/spectacles/) | Théâtre indépendant anglophone | D |
| [ ] | SCN-024 | P2 | [Geordie Theatre](https://geordie.ca/whats-on/) | Jeune public anglophone | D |
| [ ] | SCN-025 | P2 | [Black Theatre Workshop](https://blacktheatreworkshop.ca/) | Théâtre anglophone | D |
| [ ] | SCN-026 | P2 | [Théâtre Outremont](https://theatreoutremont.ca/programmation/) | Spectacles pluridisciplinaires | D |
| [ ] | SCN-027 | P2 | [L'Olympia](https://www.olympiamontreal.com/evenements/) | Concerts et humour | B |
| [ ] | SCN-028 | P2 | [Club Soda](https://clubsoda.ca/fr/calendrier) | Concerts et humour | B |
| [ ] | SCN-029 | P2 | [Le Gesù](https://legesu.com/programmation/) | Musique, théâtre et humour | B |
| [ ] | SCN-030 | P2 | [Théâtre Plaza](https://theatreplaza.ca/programmation/) | Concerts et événements | B |
| [ ] | SCN-031 | P2 | [Fairmount Theatre](https://www.fairmounttheatre.ca/) | Concerts | B |
| [ ] | SCN-032 | P2 | [Sala Rossa / Casa del Popolo](https://www.casadelpopolo.com/) | Musique indépendante | B |
| [ ] | SCN-033 | P2 | [Bar Le Ritz PDB](https://barleritzpdb.com/) | Musique indépendante | B |
| [ ] | SCN-034 | P2 | [Ausgang Plaza](https://ausgangplaza.com/programmation/) | Musique et arts | M |
| [ ] | SCN-035 | P2 | [Le Belmont](https://www.lebelmont.com/) | Musique et soirées | B |
| [ ] | SCN-036 | P3 | [Turbo Haüs](https://www.turbohaus.ca/) | Musique indépendante | B |
| [ ] | SCN-037 | P3 | [Quai des Brumes](https://quaisdesbrumes.ca/) | Musique locale | B |
| [ ] | SCN-038 | P3 | [Dièse Onze](https://www.dieseonze.com/) | Jazz | D |
| [ ] | SCN-039 | P3 | [Upstairs Jazz Bar](https://upstairsjazz.com/) | Jazz | D |
| [ ] | SCN-040 | P3 | [Blue Skies Turn Black](https://blueskiesturnblack.com/) | Promoteur indépendant | B |

## 5. Festivals et événements récurrents

| État | ID | P | Source | Domaine | Prix |
|---|---|---:|---|---|---:|
| [ ] | FES-002 | P0 | [Festival International de Jazz de Montréal](https://montrealjazzfest.com/) | Musique | M |
| [ ] | FES-003 | P0 | [Les Francos de Montréal](https://francosmontreal.com/) | Musique | M |
| [ ] | FES-004 | P0 | [Montréal en lumière](https://www.montrealenlumiere.com/) | Musique, gastronomie, activités | M |
| [ ] | FES-005 | P0 | [Osheaga](https://osheaga.com/) | Musique | D |
| [ ] | FES-006 | P0 | [Igloofest](https://igloofest.ca/) | Musique | D |
| [ ] | FES-007 | P1 | [îLESONIQ](https://www.ilesoniq.com/) | Musique | D |
| [ ] | FES-008 | P1 | [LASSO Montréal](https://lassomontreal.com/) | Musique | D |
| [ ] | FES-009 | P1 | [Festival International Nuits d'Afrique](https://www.festivalnuitsdafrique.com/) | Musique | M |
| [ ] | FES-010 | P1 | [MUTEK Montréal](https://montreal.mutek.org/) | Musique et arts numériques | M |
| [ ] | FES-011 | P1 | [POP Montréal](https://popmontreal.com/) | Musique et arts | M |
| [ ] | FES-012 | P1 | [M pour Montréal](https://mpourmontreal.com/) | Musique | D |
| [ ] | FES-013 | P2 | [Suoni Per Il Popolo](https://suoniperilpopolo.org/) | Musique expérimentale | M |
| [ ] | FES-014 | P2 | [Festival Bach Montréal](https://festivalbachmontreal.com/) | Musique classique | D |
| [ ] | FES-015 | P2 | [Festival Montréal Baroque](https://montrealbaroque.com/) | Musique ancienne | D |
| [ ] | FES-016 | P2 | [Festival de musique de chambre de Montréal](https://festivalmontreal.org/) | Musique classique | D |
| [ ] | FES-017 | P1 | [Fantasia](https://fantasiafestival.com/) | Cinéma | D |
| [ ] | FES-018 | P1 | [Festival du nouveau cinéma](https://nouveaucinema.ca/) | Cinéma | D |
| [ ] | FES-019 | P1 | [RIDM](https://ridm.ca/) | Documentaire | D |
| [ ] | FES-020 | P1 | [Festival International du Film sur l'Art](https://lefifa.com/) | Cinéma et art | D |
| [ ] | FES-021 | P2 | [CINEMANIA](https://festivalcinemania.com/) | Cinéma francophone | D |
| [ ] | FES-022 | P2 | [Vues d'Afrique](https://vuesdafrique.org/) | Cinéma | D |
| [ ] | FES-023 | P2 | [Festival International du Film Black de Montréal](https://montrealblackfilm.com/) | Cinéma | D |
| [ ] | FES-024 | P2 | [image+nation](https://www.image-nation.org/) | Cinéma LGBTQ+ | D |
| [ ] | FES-025 | P1 | [Montréal complètement cirque](https://montrealcompletementcirque.com/) | Cirque | M |
| [ ] | FES-026 | P1 | [Festival TransAmériques](https://fta.ca/) | Théâtre et danse | D |
| [ ] | FES-027 | P1 | [Festival St-Ambroise Fringe de Montréal](https://montrealfringe.ca/) | Théâtre et arts | M |
| [ ] | FES-028 | P1 | [Juste pour rire Montréal](https://montreal.hahaha.com/) | Humour | M |
| [ ] | FES-029 | P2 | [Festival Quartiers Danses](https://quartiersdanses.com/) | Danse | M |
| [ ] | FES-030 | P2 | [Festival Accès Asie](https://accesasie.com/) | Arts asiatiques | M |
| [ ] | FES-031 | P2 | [Festival du monde arabe de Montréal](https://festivalarabe.com/) | Arts multidisciplinaires | M |
| [ ] | FES-032 | P1 | [MURAL Festival](https://muralfestival.com/) | Art public et musique | M |
| [ ] | FES-033 | P1 | [Présence autochtone](https://presenceautochtone.ca/) | Arts autochtones | M |
| [ ] | FES-034 | P1 | [Fierté Montréal](https://fiertemontreal.com/fr/evenements) | Communauté et arts | M |
| [ ] | FES-035 | P2 | [Festival international de littérature](https://www.festival-fil.qc.ca/) | Littérature et scène | D |
| [ ] | FES-036 | P2 | [Metropolis bleu](https://metropolisbleu.org/) | Littérature | M |
| [ ] | FES-037 | P2 | [Salon du livre de Montréal](https://www.salondulivredemontreal.com/) | Littérature | M |
| [ ] | FES-038 | P2 | [Festival BD de Montréal](https://www.fbdm-mcaf.ca/) | Bande dessinée | M |
| [ ] | FES-039 | P2 | [Semaine italienne de Montréal](https://www.italfestmtl.ca/) | Communauté et arts | M |
| [ ] | FES-040 | P2 | [Festival grec de Montréal](https://montrealgreekfest.com/) | Communauté et arts | M |
| [ ] | FES-041 | P2 | [Festival international de steelpan de Montréal / Carifiesta](https://carifiesta.com/) | Communauté et musique | M |
| [ ] | FES-042 | P3 | [First Fridays Montréal](https://www.lespremiersvendredis.ca/) | Gastronomie et musique | M |
| [ ] | FES-043 | P3 | [YATAI MTL](https://www.yataimtl.com/) | Culture japonaise et gastronomie | M |
| [ ] | FES-044 | P3 | [Montréal en Fêtes](https://montrealenfetes.com/) | Hiver et Vieux-Montréal | M |

## 6. Sports et grands rendez-vous actifs

| État | ID | P | Source | Sport | Prix |
|---|---|---:|---|---|---:|
| [ ] | SPO-001 | P0 | [Canadiens de Montréal](https://www.nhl.com/fr/canadiens/schedule) | Hockey LNH | B |
| [ ] | SPO-002 | P0 | [CF Montréal](https://www.cfmontreal.com/calendrier/) | Soccer MLS | B |
| [ ] | SPO-003 | P0 | [Alouettes de Montréal](https://www.montrealalouettes.com/calendrier/) | Football LCF | B |
| [ ] | SPO-004 | P0 | [Victoire de Montréal](https://www.thepwhl.com/fr/teams/montreal-victoire/schedule) | Hockey LPHF | B |
| [ ] | SPO-005 | P1 | [Alliance de Montréal](https://www.alliancemontreal.ca/calendrier) | Basketball LECB | B |
| [ ] | SPO-006 | P1 | [Roses de Montréal](https://rosesmtl.ca/) | Soccer S Northern | B |
| [ ] | SPO-007 | P1 | [Omnium Banque Nationale](https://nationalbankopen.com/fr/) | Tennis | D |
| [ ] | SPO-008 | P1 | [Grand Prix du Canada](https://gpcanada.ca/) | Formule 1 | D |
| [ ] | SPO-009 | P1 | [Marathon Beneva de Montréal](https://mtlmarathon.com/) | Course | D |
| [ ] | SPO-010 | P1 | [Vélo Québec - événements](https://www.velo.qc.ca/evenements/) | Tour de l'Île et cyclisme | M |
| [ ] | SPO-011 | P1 | [Championnats du Monde Route UCI Montréal 2026](https://montreal2026.com/) | Cyclisme | M |
| [ ] | SPO-012 | P2 | [Carabins de l'Université de Montréal](https://carabins.umontreal.ca/calendrier/) | Sports universitaires | M |
| [ ] | SPO-013 | P2 | [McGill Athletics](https://mcgillathletics.ca/calendar) | Sports universitaires | M |
| [ ] | SPO-014 | P2 | [Concordia Stingers](https://stingers.ca/calendar.php) | Sports universitaires | M |
| [ ] | SPO-015 | P2 | [Citadins de l'UQAM](https://citadins.uqam.ca/calendrier/) | Sports universitaires | M |
| [ ] | SPO-016 | P2 | [Triathlon Esprit de Montréal](https://www.espritmontreal.com/) | Triathlon | D |
| [ ] | SPO-017 | P2 | [Défi sportif AlterGo](https://www.defisportif.com/) | Parasport | M |
| [ ] | SPO-018 | P2 | [Jackalope Montréal](https://jackalope.tribu.co/fr/) | Sports d'action | M |
| [ ] | SPO-019 | P3 | [Circuit Gilles-Villeneuve / Parc Jean-Drapeau](https://www.parcjeandrapeau.com/fr/circuit-gilles-villeneuve-montreal/) | Événements sportifs ponctuels | M |

## 7. Universités, création et longue traîne locale

| État | ID | P | Source | Couverture | Prix |
|---|---|---:|---|---|---:|
| [ ] | EDU-001 | P1 | [Université de Montréal - calendrier](https://www.umontreal.ca/calendrier/) | Conférences, arts et vie de campus | M |
| [ ] | EDU-002 | P1 | [McGill - events](https://www.mcgill.ca/channels/events) | Conférences, arts et vie de campus | M |
| [ ] | EDU-003 | P1 | [Concordia - events](https://www.concordia.ca/events.html) | Conférences, galeries et arts | M |
| [ ] | EDU-004 | P1 | [UQAM - calendrier](https://evenements.uqam.ca/) | Conférences, design, arts et cinéma | M |
| [ ] | EDU-005 | P2 | [Université de Montréal - Faculté de musique](https://musique.umontreal.ca/communaute/vie-facultaire/calendrier/) | Concerts | M |
| [ ] | EDU-006 | P2 | [Schulich School of Music](https://www.mcgill.ca/music/channels/event) | Concerts | M |
| [ ] | EDU-007 | P2 | [Concordia University Art Galleries](https://www.concordia.ca/finearts/galleries.html) | Expositions et rencontres | M |
| [ ] | EDU-008 | P2 | [Centre de design de l'UQAM](https://centrededesign.com/programmation/) | Expositions et conférences | M |
| [ ] | EDU-009 | P2 | [HEC Montréal - événements](https://www.hec.ca/evenements/) | Conférences publiques | M |
| [ ] | EDU-010 | P2 | [Polytechnique Montréal - calendrier](https://www.polymtl.ca/calendrier/) | Conférences publiques | M |
| [ ] | EDU-011 | P2 | [ÉTS - événements](https://www.etsmtl.ca/actualites/evenements) | Conférences publiques | M |
| [ ] | ART-001 | P2 | [Centre Clark](https://centreclark.com/fr/programmation/) | Arts visuels | M |
| [ ] | ART-002 | P2 | [Centre SKOL](https://skol.ca/programmation/) | Arts visuels | M |
| [ ] | ART-003 | P2 | [Dazibao](https://www.dazibao.art/fr/programmation/) | Image contemporaine | M |
| [ ] | ART-004 | P2 | [VOX](https://centrevox.ca/) | Image contemporaine | M |
| [ ] | ART-005 | P2 | [Oboro](https://www.oboro.net/fr/activites) | Arts médiatiques | M |
| [ ] | ART-006 | P2 | [Eastern Bloc](https://easternbloc.ca/) | Arts numériques | M |
| [ ] | ART-007 | P2 | [Arsenal art contemporain](https://www.arsenalcontemporary.com/mtl/fr/exhibitions) | Expositions | M |
| [ ] | ART-008 | P3 | [Ateliers Belleville](https://www.ateliersbelleville.com/) | Portes ouvertes et arts visuels | M |
| [ ] | ART-009 | P3 | [Regroupement des centres d'artistes autogérés du Québec](https://reseauartactuel.org/evenements/) | Découverte de centres montréalais | M |

## 8. Billetteries d'enrichissement

Ces connecteurs ne créent pas normalement l'identité canonique d'un événement. Ils complètent `price`, `price_min`, `price_max`, `currency`, `ticket_status`, `ticket_url` et les changements de statut.

| État | ID | P | Source | Usage |
|---|---|---:|---|---|
| [ ] | TIX-001 | P0 | [Ticketmaster Canada](https://www.ticketmaster.ca/) | Prix, disponibilité, annulation, événements evenko et sports |
| [ ] | TIX-002 | P1 | [Le point de vente](https://lepointdevente.com/) | Festivals, salles et indépendants québécois |
| [ ] | TIX-003 | P1 | [Admission](https://www.admission.com/) | Institutions et spectacles québécois |
| [ ] | TIX-004 | P1 | [Tuxedo](https://tuxedobillet.com/) | Théâtres et diffuseurs |
| [ ] | TIX-005 | P2 | [Zeffy](https://www.zeffy.com/fr-CA) | Organismes sans but lucratif et communautaires |
| [ ] | TIX-006 | P2 | [Universe](https://www.universe.com/) | Festivals et événements ponctuels |

## 9. Lots de connecteurs à construire

La liste compte beaucoup de sources, mais ne doit pas produire un spider unique par site lorsque les formats sont partagés.

| Lot | Priorité | Capacité réutilisable | Sources visées en premier | Critère de sortie |
|---|---:|---|---|---|
| C01 | P0 | CSV/API Montréal | PUB-001 | Annulations, bilinguisme et occurrences fiables |
| C02 | P0 | Scrapy + données hydratées | FES-001, festivals apparentés | Programmation complète, scènes, artistes et prix |
| C03 | P0 | JSON-LD `Event` générique | Sources détectées automatiquement | 90 % des fixtures JSON-LD sans code spécifique |
| C04 | P0 | Ticketmaster/enrichissement | TIX-001, SCN-001, SPO-001 à 004 | Prix et statuts fusionnés sans écraser la provenance |
| C05 | P0 | Calendriers municipaux et institutionnels | INS-001 à 015 | Pagination, séries, FR/EN et gratuité |
| C06 | P1 | Sports par ligue | SPO-001 à 006 | Calendrier, domicile/extérieur, statut et billetterie |
| C07 | P1 | WordPress REST/HTML | Festivals, théâtres, centres d'artistes | Adaptateur configurable avant code spécifique |
| C08 | P1 | iCal/RSS/Atom générique | Universités et petits organismes | Fuseaux horaires et mises à jour idempotentes |
| C09 | P1 | Billetteries québécoises | TIX-002 à 004 | Prix exact, frais explicités et disponibilité |
| C10 | P2 | Scrapy HTML statique | Longue traîne | Fixture obligatoire et sélecteurs versionnés |
| C11 | P2 | Rendu navigateur distant | Sources réellement inaccessibles autrement | Budget et justification enregistrés par exécution |
| C12 | P3 | PDF/semi-manuel en quarantaine | Programmes non structurés | Aucune publication sans validation humaine |

## 10. Ordre d'exécution

### Vague A - Instrumenter la diversité, 15 sources

Compléter PUB-001 et FES-001, puis livrer DISC-001 à 004, INS-001 à 005, SCN-001 à 004 et SPO-001 à 004. Cette vague doit couvrir API/CSV, HTML, JSON embarqué, billetterie, pages bilingues, événements gratuits, séries et sports.

### Vague B - Densifier les grands calendriers, environ 35 sources

Ajouter les institutions `P1`, les grands diffuseurs, les universités, les équipes et les festivals majeurs. Objectif : obtenir une couverture quotidienne suffisamment large pour mesurer sérieusement doublons, prix manquants et fraîcheur.

### Vague C - Festivals et écosystèmes spécialisés, environ 50 sources

Ajouter les sources `P2` par lots techniques, jamais seulement selon leur notoriété. Chaque nouveau lot doit réduire le coût médian d'ajout d'une source de même famille.

### Vague D - Longue traîne pilotée par les écarts

Comparer chaque semaine le catalogue aux agrégateurs de contrôle. Tout événement montréalais absent est classé : source déjà couverte mais parseur incomplet, organisateur non couvert, doublon non reconnu, hors périmètre, ou donnée introuvable. Les nouvelles sources `P3` sont priorisées par volume manquant et intérêt utilisateur, pas par intuition.

## 11. Contrat de conformité pour la future observabilité

Chaque ligne du registre devra ultimement exposer, sur les 30 derniers jours :

- disponibilité du connecteur, dernière réussite, fraîcheur et durée;
- éléments vus, nouveaux, modifiés, publiés, mis en quarantaine et disparus;
- taux de présence natif de `title`, `description`, `start`, `end`, `venue`, `address`, `coordinates`, `language`, `image`, `organizer`, `status` et `official_url`;
- distinction entre champ absent à la source, présent mais non compris, enrichi par une autre source et déduit par le système;
- couverture du prix : gratuité explicite, prix exact, fourchette, devise, lien de billet seulement ou aucune information;
- couverture bilingue : FR seul, EN seul, deux versions reliées ou contenu réellement bilingue;
- anomalies de volume, pagination, dates, doublons, annulations et changements de structure;
- version du connecteur, méthode de collecte, octets, requêtes, rendu navigateur, coût estimé et temps humain de maintenance;
- échantillons bruts et normalisés comparables côte à côte avec l'URL officielle.

La prochaine étape est de matérialiser ce contrat dans la base, l'API et une console interne. Les hypothèses `Prix` de cette feuille seront alors remplacées par des mesures calculées; elles ne doivent jamais être présentées comme des faits.

## 12. Définition de terminé pour une source

Une case ne passe à `[x]` que si :

1. la source est collectée à distance selon une fréquence déclarée;
2. des fixtures couvrent liste, détail, pagination, FR/EN, prix et statut lorsque disponibles;
3. les données brutes et normalisées sont inspectables;
4. les disparitions et annulations ne provoquent aucune suppression silencieuse;
5. les métriques de conformité sont visibles et les seuils d'alerte sont configurés;
6. au moins un contrôle manuel source-vers-catalogue a été consigné;
7. le coût par exécution et le mode de collecte sont connus.
8. une fixture de conformité déclare langues, prix, pagination, fréquence et volume minimal.

## 13. Hors périmètre initial

- événements privés, sur invitation ou sans page publique vérifiable;
- collecte directe de Facebook, Instagram, TikTok ou infolettres fermées;
- activités commerciales permanentes sans date ou occurrence;
- événements hors de l'île, conservés plus tard dans une extension Grand Montréal;
- ligues amateurs sans calendrier public stable, jusqu'à ce qu'un besoin utilisateur les justifie.
