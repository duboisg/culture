# Culture

Culture aide les Montrealais a ne plus rater les sorties qui meritent leur temps.

Le projet commence par un registre transparent et fiable des sources culturelles officielles de Montreal. Il collecte leurs evenements, les normalise, montre leur provenance et rend visible la sante de chaque source. Cette couche de donnees servira ensuite a construire un agent culturel personnel capable de filtrer, anticiper et recommander avec parcimonie.

La direction produit et le perimetre du MVP sont decrits dans [docs/PROJECT_DIRECTION.md](docs/PROJECT_DIRECTION.md). Le [brief technique issu de la conversation](docs/TECHNICAL_BRIEF.md) est conserve separement, avec les arbitrages qui restent a confirmer.

## Etat

Le projet est en phase de fondation. La premiere etape est un prototype vertical sur 10 a 20 sources representatives, sans compte utilisateur ni recommandation.

La premiere tranche est executable : elle ingere le jeu de donnees officiel des evenements publics de la Ville de Montreal, conserve la source brute, normalise les evenements et les sert dans une interface Next.js transparente.

## Demarrage local

Voir [docs/OPERATIONS.md](docs/OPERATIONS.md). Le projet utilise directement les runtimes Python et Node; Docker est explicitement exclu.
