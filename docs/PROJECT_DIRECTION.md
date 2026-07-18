# Direction du projet

Statut : socle initial, a reviser apres le premier prototype vertical.

## 1. Probleme

Montreal offre beaucoup d'evenements culturels, mais leur decouverte demande trop de travail. Les agendas generalistes maximisent le volume et la consultation. L'utilisateur, lui, cherche une reponse beaucoup plus rare : « y a-t-il une sortie qui merite vraiment mon temps ? »

Le probleme comporte deux couches distinctes :

1. Les donnees sont fragmentees entre des centaines de sites, calendriers, infolettres et plateformes.
2. Meme avec de bonnes donnees, il faut filtrer selon les gouts, les contraintes, le moment et le contexte de chaque personne.

Le projet doit resoudre ces couches dans cet ordre. Une recommandation brillante fondee sur un catalogue incomplet ou perime ne cree pas de confiance.

## 2. Vision

Construire un agent culturel personnel qui surveille la ville, connait progressivement les preferences et contraintes de son utilisateur, et recommande peu de sorties, mais avec une forte pertinence et une explication claire.

La promesse finale n'est pas « tous les evenements a Montreal ». C'est :

> Ne plus rater les occasions culturelles qui comptent pour soi.

## 3. These de depart

L'actif initial n'est ni une interface de recherche ni un modele de recommandation. C'est un registre transparent de sources culturelles et un pipeline capable d'en produire des evenements fiables, normalises, frais et attribues.

Cette base se distingue par quatre proprietes :

- chaque evenement conserve sa provenance et un lien vers la page officielle;
- le catalogue des sources surveillees est visible;
- la fraicheur, les erreurs et la couverture de chaque source sont observables;
- l'architecture permet d'ajouter des sources sans modifier le coeur du produit.

La transparence n'est pas une fonctionnalite secondaire. Elle est le mecanisme de confiance du produit et un outil operationnel pour ameliorer la couverture.

## 4. Public initial

Le premier utilisateur est un Montrealais curieux qui sort seul, en couple ou en famille, mais qui n'a ni le temps ni l'envie de consulter de nombreux agendas.

Le produit doit aussi etre exploitable par son equipe : au debut, la qualite du catalogue et la maintenance des connecteurs demanderont une intervention humaine. Cette console operationnelle fait partie du produit, meme si elle n'est pas publique.

## 5. Principes produit

1. **Qualite avant volume.** Une source fiable vaut mieux que dix sources cassees.
2. **Provenance partout.** Aucun evenement sans source officielle identifiable.
3. **Peu, mais pertinent.** A terme, le succes se mesure aux bonnes decisions, pas au nombre de fiches affichees.
4. **Progression observable.** Couverture, fraicheur, doublons et erreurs doivent etre mesurables.
5. **Humain dans la boucle.** L'automatisation assiste la curation; elle ne masque pas les cas ambigus.
6. **Connecteurs simples d'abord.** API, iCal et RSS precedent le HTML fragile.
7. **Montreal d'abord.** Une ville dense est le terrain d'apprentissage; l'architecture reste portable sans construire prematurement pour plusieurs villes.

## 6. MVP : prouver la couche de donnees

Le MVP est un prototype vertical, utilisable sans compte, couvrant 10 a 20 sources representatives : une maison de la culture, une bibliotheque, un musee, une salle de spectacle, une universite, un festival et quelques petits lieux.

### Inclus

- registre public des sources avec type, statut et derniere synchronisation;
- connecteurs API, iCal, RSS/Atom et HTML;
- execution planifiee et relance manuelle;
- conservation de la donnee brute extraite pour diagnostic;
- normalisation vers un schema commun;
- validation et mise en quarantaine des donnees invalides;
- deduplication prudente avec trace des rapprochements;
- catalogue d'evenements avec recherche et filtres essentiels;
- fiche evenement avec provenance, date de synchronisation et lien officiel;
- console operationnelle montrant succes, erreurs, duree et nombre d'evenements par collecte.
- pipeline CI/CD executant les controles et deployant automatiquement;
- application et base de donnees hebergees dans un environnement reel;
- collectes executees sur un service distant, sans dependance au poste de developpement;
- mesure du cout par execution, source et evenement publie.

### Hors perimetre

- recommandations personnalisees ou apprentissage automatique;
- comptes, profils et collections personnelles de sources;
- notifications et integration au calendrier;
- collecte de reseaux sociaux;
- application mobile native;
- paiement ou billetterie;
- promesse d'exhaustivite sur Montreal.

Les collections de sources envisagees dans la conversation sont reportees : elles ajoutent authentification et gestion d'etat avant que la valeur fondamentale, soit la fiabilite des donnees, soit demontree.

## 7. Parcours MVP

Un visiteur peut :

1. voir les evenements a venir et appliquer quelques filtres;
2. ouvrir un evenement et verifier immediatement sa source;
3. consulter les sources couvertes et leur fraicheur;
4. signaler un evenement incorrect ou une source manquante.

Un operateur peut :

1. ajouter ou desactiver une source;
2. lancer une synchronisation;
3. comprendre pourquoi un connecteur a echoue;
4. corriger sa configuration ou son parseur;
5. verifier les donnees mises en quarantaine avant publication.

## 8. Modele de domaine minimal

- **Source** : organisme ou calendrier surveille, avec URL canonique et politique de collecte.
- **Connector** : configuration et logique permettant de lire une source.
- **CrawlRun** : execution horodatee avec statut, compteurs et erreurs.
- **RawItem** : representation immuable d'un element tel qu'extrait.
- **Event** : evenement canonique normalise.
- **EventOccurrence** : date, heure et lieu d'une occurrence; un evenement peut en avoir plusieurs.
- **Venue** : lieu normalise, distinct de l'organisateur.
- **SourceRecord** : lien entre l'evenement canonique et chaque version trouvee a la source.
- **Issue** : anomalie de validation, rapprochement incertain ou signalement utilisateur.

Separer `Event` et `EventOccurrence` des le depart evite de mal representer les expositions longues, spectacles recurrents et evenements multi-dates.

## 9. Architecture logique

```text
Sources officielles
       |
       v
Jobs distants -> connecteurs -> donnees brutes -> validation -> normalisation
                                                              |
                                                       rapprochement
                                                             |
                                                             v
                                                        PostgreSQL
                                                        /          \
                                               API publique     Console ops
                                                    |
                                                    v
                                              Interface web
```

Choix conseilles pour le prototype :

- application web et API dans un seul depot;
- PostgreSQL comme source de verite;
- processus de collecte separe du serveur web, mais partageant le meme modele de domaine;
- stockage des donnees brutes avant transformation;
- taches planifiees simples avant toute orchestration Kubernetes;
- observabilite structuree des le premier connecteur.

Le choix Python/FastAPI/Scrapy ou TypeScript/NestJS doit suivre l'expertise de l'equipe. Il est moins structurant que les frontieres entre collecte, donnees brutes, normalisation et publication. Pour un projet principalement centre sur le crawling, Python constitue le choix par defaut le plus direct.

## 10. CI/CD, hebergement et execution distante

Le MVP doit fonctionner hors du poste local des la premiere tranche verticale. L'environnement de production minimal comprend :

- une application web et son API;
- une base PostgreSQL geree ou sauvegardee automatiquement;
- un ordonnanceur;
- un service de jobs capable d'executer les collectes;
- un stockage borne pour les donnees brutes et les journaux;
- une collecte des metriques techniques et economiques.

Le service de parsing distant execute un contrat simple :

```text
Source + configuration + version du connecteur
                      |
                      v
       donnees brutes + diagnostics + metriques
```

Le rendu par navigateur distant est reserve aux sources qui l'exigent. RSS, iCal, API et HTML statique doivent utiliser une collecte HTTP moins couteuse. Chaque execution enregistre au minimum sa duree, son statut, le volume telecharge, le nombre d'elements extraits et la methode utilisee.

### Pipeline CI/CD minimal

Sur chaque proposition de changement :

1. verifier formatage et analyse statique;
2. executer les tests unitaires des parseurs;
3. executer un test d'integration sur des fixtures locales figees;
4. construire les images ou artefacts deployables;
5. appliquer les migrations sur un environnement ephemere ou de test;
6. deployer une preview et effectuer un controle de sante.

Sur la branche principale :

1. deployer automatiquement en production;
2. appliquer les migrations de facon compatible avec la version precedente;
3. verifier l'API, l'interface et le lancement d'un job distant;
4. conserver un artefact permettant un retour rapide a la version precedente.

Un deploiement n'est reussi que si une collecte distante peut etre lancee et si son resultat apparait dans l'interface.

### Validation des couts

Le tableau de bord operationnel doit montrer :

- cout fixe mensuel de l'application, de la base et de l'observabilite;
- cout variable par collecte;
- cout moyen par source active et par jour;
- cout par evenement valide publie;
- cout specifique des collectes necessitant un navigateur;
- volume de stockage et retention des donnees brutes;
- temps humain consacre a maintenir chaque source.

Le budget est une contrainte du produit. Pour le prototype, une cible de travail raisonnable est un cout d'infrastructure inferieur a 50 CAD par mois pour 10 a 20 sources, hors temps humain. Ce seuil est une hypothese a tester, pas une estimation fournisseur. Une alerte doit prevenir a 70 % et 90 % du budget mensuel.

Une projection doit ensuite simuler 100, 500 et 1 000 sources a partir des mesures reelles. Elle doit distinguer les sources HTTP simples des sources necessitant un navigateur distant; une moyenne globale masquerait le principal facteur de cout.

## 11. Critere de succes du MVP

Le MVP est valide lorsqu'il maintient pendant quatre semaines un petit catalogue suffisamment fiable pour etre consulte reellement.

Mesures initiales :

- au moins 95 % des collectes planifiees reussissent;
- au moins 95 % des evenements publies possedent titre, date exploitable, source et URL officielle;
- la fraicheur cible de chaque source est respectee dans 95 % des cas;
- les doublons visibles restent sous 5 % sur un echantillon hebdomadaire;
- un connecteur casse est detecte sans attendre un signalement externe;
- le temps median pour ajouter une source simple diminue au fil du prototype;
- cinq utilisateurs cibles consultent le catalogue chaque semaine et peuvent citer au moins une sortie qu'ils auraient autrement ratee.
- chaque changement de la branche principale est teste et deploye sans intervention manuelle;
- une collecte complete s'execute sur l'infrastructure distante apres deploiement;
- un deploiement defectueux peut etre diagnostique et retourne a la version precedente;
- le cout reel de chaque source est visible et la projection a 100 sources est documentee;
- le prototype respecte son plafond mensuel ou explique precisement son depassement.

Ces seuils sont des hypotheses de travail. Ils devront etre ajustes avec des donnees reelles.

## 12. Feuille de route initiale

### Etape 0 - Cartographier

- maintenir la checklist priorisee dans `docs/SOURCE_ROADMAP.md`;
- executer d'abord sa vague A de 15 sources representatives;
- definir le schema canonique et les regles de publication;
- noter manuellement les cas difficiles avant de coder la deduplication.

### Etape 1 - Tranche verticale

- ingerer une source simple de bout en bout;
- conserver le brut, normaliser et publier;
- afficher l'evenement et l'etat de la source;
- rendre les erreurs comprehensibles.
- deployer cette tranche avec le pipeline CI/CD;
- lancer la collecte sur le service distant;
- enregistrer son cout reel.

### Etape 2 - Diversifier

- couvrir les quatre familles de connecteurs;
- ajouter occurrences, lieux et rapprochement;
- mettre en place le tableau de sante des sources;
- faire tourner le systeme en continu pendant quatre semaines.

### Etape 3 - Tester la valeur

- observer cinq a dix utilisateurs cibles;
- mesurer les evenements decouverts et les sorties reellement envisagees;
- identifier les filtres utiles et les donnees manquantes;
- decider si le prochain investissement porte sur la couverture, les collections personnelles ou une premiere recommandation explicable.

## 13. Decisions a prendre bientot

- nom de travail et identite du projet;
- licence et niveau d'ouverture du code et du registre de sources;
- definition geographique de Montreal pour le prototype;
- politique de respect des robots, conditions d'utilisation et frequences de collecte;
- regles de publication pour les donnees incompletes;
- mecanisme de deduplication et seuil de revue humaine;
- langue des donnees et de l'interface;
- hebergement cible et budget mensuel maximal.
- fournisseur d'execution des jobs distants et limites de consommation;
- recours eventuel a un navigateur distant et criteres qui l'autorisent;
- strategie de preview, migrations et retour a la version precedente;
- retention des donnees brutes et des journaux de cout.

## 14. Risques

- **Maintenance du HTML** : reduire la dependance au scraping et mesurer le cout par source.
- **Fausse exhaustivite** : publier clairement la couverture reelle.
- **Doublons et series** : conserver la provenance et eviter les fusions irreversibles.
- **Dates ambigues** : mettre en quarantaine plutot qu'inventer.
- **Derive vers un agenda generique** : juger chaque fonctionnalite selon la promesse de ne pas rater ce qui compte.
- **Personnalisation precoce** : ne pas optimiser un moteur de recommandation avant d'avoir des donnees et des retours d'usage.
- **Cout operationnel** : suivre le temps humain consacre a chaque source, pas seulement la disponibilite technique.
- **Cout cache du rendu navigateur** : mesurer et limiter les sources dynamiques avant qu'elles dominent la facture.
- **Deploiement non reproductible** : interdire les corrections manuelles en production qui ne sont pas representees dans le depot.

## 15. Evolution apres validation

Si la couche de donnees tient sa promesse, le produit peut progresser par paliers :

1. collections personnelles de sources et filtres sauvegardes;
2. profils distincts pour soi, le couple et la famille;
3. anticipation et notifications sobres;
4. compatibilite avec les fenetres libres du calendrier;
5. recommandations explicables fondees sur les retours reels;
6. mode opportunite selon le lieu et le moment, avec consentement explicite.

L'agent culturel est donc la direction. Le registre transparent de sources est le socle. La fiabilite operationnelle est la premiere preuve a obtenir.

## 16. Hypotheses a verifier

La conversation mentionne plusieurs solutions proches, notamment Seeker, EventSignal, Evently et blr.today, ainsi que l'absence apparente d'un equivalent open source centre sur Montreal. Ces observations donnent de bonnes pistes de recherche, mais ne constituent pas encore une etude de marche verifiee. Avant de positionner publiquement le projet, il faudra confirmer l'etat actuel de ces produits, leurs modeles et les projets locaux existants.
