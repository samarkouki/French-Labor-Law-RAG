# Choix de conception — French Labor Law RAG

## 1. Granularité du chunking

**Indexer par article** (avec chunking supplémentaire uniquement si l'article dépasse la taille max, ex. 1024 tokens).

**Avantages du chunking par article :**
- Chaque article est une unité juridique autonome et citable (`L1234-5`) — correspond exactement à la manière dont un juriste ou un utilisateur va formuler/vérifier une référence.
- Granularité fine → retrieval précis, moins de bruit non pertinent dans le contexte envoyé au LLM.
- Traçabilité directe : un chunk = une source citable sans ambiguïté.

**Inconvénients :**
- Un article seul peut manquer de contexte (ex. une exception définie dans l'article précédent, une définition posée en tête de section).
- Risque de perdre la logique de section/chapitre qui organise thématiquement le Code.

**Regroupement par section** — avantages/inconvénients inverses : meilleur contexte global, mais chunks plus gros, retrieval moins précis, et citation plus floue (quel article exact dans la section répond à la question ?).

**Approche retenue : hybride.**
- Unité d'indexation = l'article (`chunk_index` respecte les limites d'article, jamais de fusion inter-articles).
- Le contexte de section/chapitre est conservé en **métadonnée** (`subtitles`, `full_title`) et injecté dans le `chunk_text` au moment de l'embedding, plutôt que fusionné dans le contenu brut. Cela permet au retrieval de bénéficier du contexte thématique sans perdre la granularité de citation.
- Au moment du prompt final, on peut envisager de récupérer aussi les articles adjacents du même `doc_id`/section (fenêtre de contexte) si le budget de tokens le permet.

## 2. Traçabilité

Le numéro d'article est stocké **aux deux endroits, avec des rôles différents** :

- **Dans les métadonnées** (`number`, `doc_id`) : source de vérité structurée, utilisée pour la citation exacte affichée à l'utilisateur et pour tout filtrage/tri programmatique. C'est cette valeur, et uniquement celle-ci, qui doit apparaître dans la réponse finale — jamais une valeur générée librement par le LLM.
- **Dans le texte embeddé** (`chunk_text`, via le format `"{full_title} - Article {number} ..."`) : sert le retrieval sémantique. Le numéro fait partie du contexte thématique — les articles d'un même chapitre sont numérotés de manière contiguë, donc leur proximité numérique est corrélée (faiblement, pas garantie) à une proximité thématique, grâce à l'organisation du Code en chapitres/sections plutôt qu'au numéro en tant que tel.

**Garantie contre l'hallucination du numéro** — le pipeline doit :
1. Récupérer les chunks pertinents avec leurs métadonnées.
2. Injecter le numéro d'article dans le prompt comme donnée structurée (ex. `[Source: Article L1234-5]` avant chaque extrait).
3. Instruire le prompt système : *« cite uniquement les numéros d'article fournis dans le contexte ci-dessus, n'en invente jamais »*.
4. Idéalement, valider en post-traitement que chaque numéro cité dans la réponse apparaît bien dans les métadonnées des chunks récupérés (regex + vérification contre la liste des `number` retournés) — sinon on flag ou on supprime la citation.

## 3. Fraîcheur

Chaque article porte `start_date` et `end_date` dans ses métadonnées. Le système :

- Compare `end_date` (ou la date de dernière modification pertinente) à la date du jour.
- Si l'écart dépasse un seuil défini (ex. 5 ans sans modification, ou statut ≠ `VIGUEUR`), un avertissement est déclenché.
- Cet avertissement est intégré **au prompt système**, pas seulement affiché en dur côté UI : le LLM est instruit d'ajouter une réserve explicite dans sa réponse quand un article cité dépasse le seuil (*« ⚠️ cet article n'a pas été modifié depuis [date], vérifiez sa validité actuelle »*).
- La date de constitution du corpus (date d'extraction LEGI) est affichée systématiquement à l'utilisateur, indépendamment de la fraîcheur par article, pour transparence globale.

## 4. Réponses conditionnelles (taille d'entreprise, convention collective)

Le système détecte, à partir des métadonnées des articles récupérés (conditions d'application mentionnées dans le texte : seuils d'effectif, champ d'application), si la réponse dépend d'une variable non fournie par l'utilisateur.

- Si l'information manque : le système pose une **question de clarification ciblée** plutôt que de répondre de façon générique (*« Votre entreprise compte-t-elle plus ou moins de 50 salariés ? »*).
- Le système maintient l'historique de conversation (mémoire de session) pour intégrer la réponse de l'utilisateur à la question initiale et reformuler une réponse complète, sans que l'utilisateur ait à répéter sa question d'origine.
- Si aucune clarification n'est obtenue ou que la question reste ambiguë, le système répond de façon générale mais assortie de réserves explicites (*« si votre entreprise compte moins de 50 salariés, X s'applique ; sinon, Y »*).

## 5. Frontière du conseil juridique

Distinction entre question factuelle (réponse directement contenue dans le Code) et question d'interprétation (nécessite d'appliquer le droit à une situation individuelle, ex. caractériser un licenciement).

- Détection via un **filtre en amont du RAG** : présence de formulations d'interprétation/jugement de valeur sur une situation personnelle (*« est-ce abusif »*, *« ai-je droit à »*, *« puis-je attaquer »*) plutôt que des formulations factuelles directes (*« combien »*, *« quel délai »*, *« quelle est la procédure »*). Ce filtre peut s'appuyer sur la similarité sémantique (embedding de la question) avec un jeu d'exemples représentatifs de chaque catégorie, plus fiable qu'une simple détection de mots-clés isolés.
- **Dans le cas d'une question d'interprétation**, le système :
  - Ne tranche jamais la question à la place d'un juriste.
  - Fournit le cadre légal pertinent (articles applicables, critères posés par la loi/la jurisprudence si présents dans le corpus).
  - Indique explicitement que l'application de ces critères à un cas concret relève d'une appréciation individuelle et recommande de consulter un professionnel (avocat, inspection du travail, syndicat) pour une réponse engageante.
