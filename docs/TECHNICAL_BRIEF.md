# Brief technique V1

Ce document preserve le brief technique contenu dans la conversation ChatGPT « Optimisation des sorties culturelles ». Il distingue les propositions de la conversation des decisions effectivement retenues pour le projet.

## Objectif original

Construire une plateforme qui agrege les evenements culturels directement depuis les sources officielles et expose clairement les sources consultees. La V1 ne comprend ni moteur de recommandation ni apprentissage automatique.

## Architecture proposee dans la conversation

### Frontend

- React et Next.js;
- hebergement sur Vercel ou Cloudflare Pages;
- recherche d'evenements;
- catalogue des sources;
- gestion de collections de sources;
- filtres;
- etat de synchronisation des sources.

### Backend API

- FastAPI en Python ou NestJS en TypeScript;
- API REST;
- authentification;
- recherche;
- gestion des utilisateurs et des sources;
- exposition des evenements.

### Base de donnees

PostgreSQL avec les tables principales suivantes :

- `Users`;
- `Sources`;
- `Events`;
- `Venues`;
- `UserSourceCollections`;
- `CrawlHistory`.

### Collecte

Le brief propose Scrapy avec :

- scheduler;
- spiders;
- downloader;
- item pipeline.

Chaque source possede une URL, une frequence de collecte, un type, un parseur et un etat.

Ordre de priorite des connecteurs :

1. RSS ou Atom;
2. iCal;
3. API publiques;
4. HTML avec Scrapy.

Chaque connecteur produit un format commun d'evenement.

### Orchestration et pipeline

La conversation propose Cron, Kubernetes CronJobs ou GitHub Actions pour le prototype. Le scheduler declenche chaque collecte selon la frequence de la source.

```text
Scheduler
   -> Scrapy Spider
   -> Extraction
   -> Validation
   -> Normalisation
   -> PostgreSQL
```

### Deploiement V1

Un serveur unique, VPS ou VM cloud, heberge le backend, Scrapy, PostgreSQL et le scheduler. Le frontend est heberge separement sur Vercel ou Cloudflare. Le brief estime cette architecture suffisante pour plusieurs centaines de sources.

### Observabilite

Pour chaque source :

- derniere synchronisation;
- duree de collecte;
- succes ou echec;
- nombre d'evenements extraits;
- historique des erreurs.

## Fonctionnalites V1 originales

- catalogue transparent des sources surveillees;
- ajout et suppression de sources par l'utilisateur;
- collecte periodique;
- normalisation des evenements;
- recherche et filtres;
- collections de sources;
- lien vers la page officielle de chaque evenement;
- source et date de synchronisation visibles.

## Hors perimetre original

- apprentissage automatique;
- recommandations personnalisees;
- analyse de popularite;
- classement des evenements;
- notifications intelligentes;
- collecte d'Instagram et Facebook.

## Arbitrages du socle actuel

Le document de direction conserve la substance du brief : sources officielles, provenance, connecteurs, normalisation, PostgreSQL, recherche, observabilite et absence de recommandation en V1.

Il propose toutefois quatre ajustements :

1. Reporter les comptes et collections personnelles apres la preuve de fiabilite du catalogue.
2. Commencer par 10 a 20 sources representatives plutot que concevoir immediatement pour plusieurs centaines.
3. Separer explicitement evenement et occurrence pour representer correctement les series et evenements multi-dates.
4. Conserver la donnee brute et mettre les donnees invalides en quarantaine afin de rendre le pipeline diagnosticable.

Ces ajustements ne remplacent pas silencieusement le brief. Ils constituent des decisions proposees, a confirmer avant l'implementation.

Le socle ajoute egalement trois exigences absentes ou peu detaillees dans le brief original : un pipeline CI/CD valide de bout en bout, l'execution des collectes sur une infrastructure distante et la mesure du cout par source. Elles font partie des criteres d'acceptation du MVP, et non d'un chantier d'exploitation ulterieur.

## Decisions techniques retenues

- Next.js pour le frontend et FastAPI pour l'API REST;
- Scrapy comme socle des sources HTML, avec spiders isoles et reglages communs de politesse, retry et throttling;
- objets normalises entre l'extraction et la persistence, sans ecriture directe en base depuis les spiders;
- PostgreSQL Supabase comme base active;
- Render pour les deux services web et GitHub Actions pour la collecte quotidienne;
- contenu evenement bilingue FR/EN avec repli explicite;
- tarification structuree (`free`, `paid`, `donation`, `unknown`) et montants optionnels;
- cycle de vie structure (`scheduled`, `cancelled`, `postponed`, `unavailable`) sans suppression silencieuse;
- comptes, collections et recommandations reportes apres validation de la couverture.
